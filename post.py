"""queue.json 맨 앞 글 하나를 Threads에 올리고 posted.json으로 옮긴다."""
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
        # 상대 경로는 공개 저장소의 raw URL로 바꾼다 (비공개면 Threads가 못 받는다)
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


def main():
    token = os.environ["THREADS_TOKEN"]
    user = os.environ["THREADS_USER_ID"]
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    queue = json.loads(QUEUE.read_text(encoding="utf-8"))
    if not queue:
        print("queue.json이 비었다. 올릴 글이 없다.")
        return
    post = queue[0]
    c = call("POST", f"{user}/threads", access_token=token, **container_params(post, repo))
    wait_ready(c["id"], token)
    p = call("POST", f"{user}/threads_publish", creation_id=c["id"], access_token=token)
    posted = json.loads(POSTED.read_text(encoding="utf-8")) if POSTED.exists() else []
    posted.append({**post, "id": p["id"], "posted_at": datetime.now(timezone.utc).isoformat()})
    QUEUE.write_text(json.dumps(queue[1:], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    POSTED.write_text(json.dumps(posted, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"게시 완료: {p['id']}")


if __name__ == "__main__":
    main()
