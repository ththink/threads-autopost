"""queue.json으로 Threads 글을 생성·발행한다.

python post.py generate  : 앞쪽 주제 N개의 본문을 Claude로 생성해 큐에 저장
python post.py publish   : 맨 앞 글 하나를 발행 (본문이 없으면 그 자리에서 생성)
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://graph.threads.com/v1.0"
ROOT = Path(__file__).parent
QUEUE = ROOT / "queue.json"
POSTED = ROOT / "posted.json"
STYLE = ROOT / "style.md"
STYLE_DIR = ROOT / "style"  # 목적별 지침 (scrap.py가 학습해 PR로 제안)
MODEL = "claude-haiku-5-5"
PER_DAY = int(os.environ.get("POSTS_PER_DAY", "5"))


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def system_prompt(goal):
    base = STYLE.read_text(encoding="utf-8")
    learned = STYLE_DIR / f"{goal}.md"
    if goal and learned.exists():
        base += "\n\n반응 데이터에서 배운 지침:\n" + learned.read_text(encoding="utf-8")
    return base


def write_post(topic, goal=None):
    import anthropic  # Actions에서만 설치한다

    r = anthropic.Anthropic().messages.create(
        model=MODEL,
        max_tokens=4000,
        system=system_prompt(goal),
        messages=[{"role": "user", "content": f"주제: {topic}"}],
    )
    if r.stop_reason != "end_turn":
        raise RuntimeError(f"글 생성 실패 ({r.stop_reason}): {topic}")
    text = "".join(b.text for b in r.content if b.type == "text").strip()
    if not text or len(text) > 500:
        raise RuntimeError(f"생성한 글 길이가 {len(text)}자다: {topic}")
    return text


def fill_texts(queue, limit, writer=write_post):
    """앞쪽 limit개 중 본문이 없는 항목에 본문을 채운다. 채운 개수를 돌려준다."""
    n = 0
    for post in queue[:limit]:
        if not post.get("text") and post.get("topic"):
            post["text"] = writer(post["topic"], post.get("goal"))
            n += 1
    return n


def call(method, path, **params):
    data = urllib.parse.urlencode(params)
    url = f"{API}/{path}"
    if method == "GET":
        req = urllib.request.Request(f"{url}?{data}")
    else:
        req = urllib.request.Request(url, data=data.encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Threads API 오류 {e.code}: {e.read().decode()}")


def container_params(post, repo):
    text = post.get("text", "")
    # Threads 제한 500자 (이모지는 바이트로 세므로 여유를 둔다)
    if len(text) > 500:
        raise ValueError(f"글이 500자를 넘는다: {text[:30]}…")
    media = post.get("video") or post.get("image")
    if media and not media.startswith("http"):
        # 상대 경로는 공개 저장소의 raw URL로 바꾼다
        media = f"https://raw.githubusercontent.com/{repo}/main/{media}"
    if post.get("video"):
        return {"media_type": "VIDEO", "video_url": media, "text": text}
    if post.get("image"):
        return {"media_type": "IMAGE", "image_url": media, "text": text}
    if not text:
        raise ValueError("text·image·video가 모두 비었다")
    return {"media_type": "TEXT", "text": text}


def wait_ready(container_id, token):
    time.sleep(30)  # 문서 권장: 게시 전 약 30초 대기
    for _ in range(5):  # 문서 권장: 1분 간격, 최대 5분
        s = call("GET", container_id, fields="status,error_message", access_token=token)
        if s.get("status") == "FINISHED":
            return
        if s.get("status") in ("ERROR", "EXPIRED"):
            sys.exit(f"미디어 처리 실패: {s}")
        time.sleep(60)
    sys.exit("미디어 처리가 5분 안에 끝나지 않았다")


def generate():
    queue = load(QUEUE)
    n = fill_texts(queue, PER_DAY)
    save(QUEUE, queue)
    print(f"본문 {n}개를 생성했다.")


def publish():
    token = os.environ["THREADS_TOKEN"]
    user = os.environ["THREADS_USER_ID"]
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    queue = load(QUEUE)
    if not queue:
        print("queue.json이 비었다. 올릴 글이 없다.")
        return
    fill_texts(queue, 1)  # 아침 생성 뒤에 추가한 주제
    post = queue[0]
    c = call("POST", f"{user}/threads", access_token=token, **container_params(post, repo))
    wait_ready(c["id"], token)
    p = call("POST", f"{user}/threads_publish", creation_id=c["id"], access_token=token)
    posted = load(POSTED)
    posted.append({**post, "id": p["id"], "posted_at": datetime.now(timezone.utc).isoformat()})
    save(QUEUE, queue[1:])
    save(POSTED, posted)
    print(f"게시 완료: {p['id']}")


if __name__ == "__main__":
    {"generate": generate, "publish": publish}[sys.argv[1]]()
