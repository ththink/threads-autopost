"""사용자가 텔레그램 봇으로 보낸 Threads 캡처를 분석하고 스타일을 학습한다.

python scrap.py collect : 새 캡처 분석 → 원문은 Vault 01_raw/threads/, 요약은 scraps.json
python scrap.py style   : 분석이 40개를 넘을 때마다 style/<목적>.md 수정안을 쓴다 (PR은 워크플로가 연다)
"""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).parent
SCRAPS = ROOT / "scraps.json"
STATE = ROOT / "scrap_state.json"
STYLE_DIR = ROOT / "style"
MODEL = "claude-haiku-5-5"
BATCH = 40
KST = timezone(timedelta(hours=9))

GOALS = {
    "share": "공유형: 리포스트·인용이 좋아요 대비 많다",
    "engage": "상호작용형: 답글이 좋아요 대비 많다",
    "like": "공감형: 좋아요가 대부분이다",
    "reach": "도달형: 조회수가 팔로워 대비 크다",
}

NUM = {"type": "integer"}  # 화면에 없으면 -1
SCHEMA = {
    "type": "object",
    "properties": {
        "is_threads_post": {"type": "boolean"},
        "author": {"type": "string"},
        "text": {"type": "string"},
        "likes": NUM, "replies": NUM, "reposts": NUM, "quotes": NUM, "views": NUM, "followers": NUM,
        "topic_tag": {"type": "string"},
        "goal": {"type": "string", "enum": list(GOALS)},
        "factors": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["is_threads_post", "author", "text", "likes", "replies", "reposts", "quotes",
                 "views", "followers", "topic_tag", "goal", "factors"],
    "additionalProperties": False,
}

ANALYZE = f"""Threads 게시글 캡처 한 장을 분석한다.
1. 본문(text)을 그대로 옮긴다. 수치는 화면에 보이는 숫자만 정수로 적는다(1.2천 → 1200, 3만 → 30000). 안 보이면 -1.
2. topic_tag는 게시글 머리의 주제 태그다. 없으면 빈 문자열.
3. goal은 수치 비율로 아래 중 하나를 고른다.
{chr(10).join(f"- {k}: {v}" for k, v in GOALS.items())}
4. factors에는 반응을 끌어낸 글쓰기 요인을 3~5개, 각 30자 이하 한국어로 적는다(첫 줄 형태, 길이, 질문 여부, 구체성, 감정 등).
5. Threads 게시글 화면이 아니면 is_threads_post를 false로 한다."""


def load(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def http(url, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def tg(method, **params):
    url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{method}"
    r = json.loads(http(url, json.dumps(params).encode(), {"Content-Type": "application/json"}))
    if not r.get("ok"):
        raise RuntimeError(f"텔레그램 오류: {r}")
    return r["result"]


def image_of(msg):
    """메시지의 이미지 file_id. 사진은 가장 큰 크기, 문서는 이미지일 때만."""
    if msg.get("photo"):
        return max(msg["photo"], key=lambda p: p["width"] * p["height"])["file_id"]
    doc = msg.get("document") or {}
    if doc.get("mime_type", "").startswith("image/"):
        return doc["file_id"]
    return None


def download(file_id):
    path = tg("getFile", file_id=file_id)["file_path"]
    return http(f"https://api.telegram.org/file/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{path}")


def media_type(data):
    return "image/png" if data[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"


def analyze(img):
    import anthropic  # Actions에서만 설치한다

    r = anthropic.Anthropic().messages.create(
        model=MODEL,
        max_tokens=4000,
        output_config={"format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": media_type(img),
                                         "data": base64.standard_b64encode(img).decode()}},
            {"type": "text", "text": ANALYZE},
        ]}],
    )
    if r.stop_reason != "end_turn":
        raise RuntimeError(f"분석 실패 ({r.stop_reason})")
    return json.loads(next(b.text for b in r.content if b.type == "text"))


def vault_put(path, content: bytes, message):
    """Vault 저장소에 파일을 추가한다. 이미 있으면(재실행) 그대로 둔다."""
    url = f"https://api.github.com/repos/{os.environ['VAULT_REPO']}/contents/{path}"
    body = json.dumps({"message": message, "content": base64.b64encode(content).decode()}).encode()
    headers = {"Authorization": f"Bearer {os.environ['GH_PAT']}", "Accept": "application/vnd.github+json"}
    try:
        http(url, body, headers, "PUT")
    except urllib.error.HTTPError as e:
        if e.code != 422:  # 422 = 같은 경로가 이미 있다
            raise


def note(a, when, link, image_name):
    m = lambda k: "" if a[k] < 0 else a[k]
    return f"""---
tags: [threads_scrap, {a['goal']}]
author: {json.dumps(a['author'], ensure_ascii=False)}
created: {when:%Y-%m-%d}
link: {json.dumps(link, ensure_ascii=False)}
goal: {a['goal']}
likes: {m('likes')}
replies: {m('replies')}
reposts: {m('reposts')}
quotes: {m('quotes')}
views: {m('views')}
followers: {m('followers')}
topic_tag: {json.dumps(a['topic_tag'], ensure_ascii=False)}
---

{a['text']}

## 인기 요인
{chr(10).join(f"- {f}" for f in a['factors'])}

![[{image_name}]]
"""


def safe(author):
    return re.sub(r"[^0-9A-Za-z._가-힣-]", "", author)[:30] or "unknown"


def summary(a, when):
    """공개 저장소에 남기는 요약. 남의 원문은 넣지 않는다."""
    keys = ("likes", "replies", "reposts", "quotes", "views", "followers")
    return {"date": f"{when:%Y-%m-%d}", "goal": a["goal"], "topic_tag": a["topic_tag"],
            "length": len(a["text"]), **{k: a[k] for k in keys}, "factors": a["factors"]}


def collect():
    state = load(STATE, {"offset": 0, "styled": 0})
    scraps = load(SCRAPS, [])
    owner = int(os.environ["TELEGRAM_CHAT_ID"])
    updates = tg("getUpdates", offset=state["offset"], allowed_updates=["message"])
    for u in updates:
        state["offset"] = u["update_id"] + 1
        msg = u.get("message") or {}
        if msg.get("chat", {}).get("id") != owner:
            continue  # 내 채팅이 아닌 메시지는 무시한다
        file_id = image_of(msg)
        if not file_id:
            continue
        img = download(file_id)
        a = analyze(img)
        if not a["is_threads_post"]:
            tg("sendMessage", chat_id=owner, text="Threads 게시글 캡처가 아니라서 건너뛰었다.")
            continue
        when = datetime.fromtimestamp(msg["date"], KST)
        name = f"{when:%Y-%m-%d}_{safe(a['author'])}_{u['update_id']}"
        ext = "png" if media_type(img) == "image/png" else "jpg"
        vault_put(f"01_raw/threads/img/{name}.{ext}", img, f"스크랩 이미지 {name}")
        vault_put(f"01_raw/threads/{name}.md", note(a, when, msg.get("caption", ""), f"{name}.{ext}").encode(),
                  f"스크랩 {name}")
        scraps.append(summary(a, when))
        tg("sendMessage", chat_id=owner,
           text=f"저장했다: {a['author']} · {a['goal']} · 좋아요 {a['likes']} 답글 {a['replies']} "
                f"리포스트 {a['reposts']} 인용 {a['quotes']}\n" + "\n".join(a["factors"]))
    save(SCRAPS, scraps)
    save(STATE, state)
    print(f"새 메시지 {len(updates)}개 확인, 누적 분석 {len(scraps)}개")


def due_batches(total, styled):
    """새로 넘은 40개 단위가 있으면 그 경계 값을 돌려준다."""
    edge = total // BATCH * BATCH
    return edge if edge > styled else None


def style():
    state = load(STATE, {"offset": 0, "styled": 0})
    scraps = load(SCRAPS, [])
    edge = due_batches(len(scraps), state["styled"])
    if edge is None:
        print("스타일 갱신 조건(40개 단위)에 아직 못 미친다.")
        return
    import anthropic

    client = anthropic.Anthropic()
    STYLE_DIR.mkdir(exist_ok=True)
    for goal, desc in GOALS.items():
        rows = [s for s in scraps if s["goal"] == goal]
        if not rows:
            continue
        path = STYLE_DIR / f"{goal}.md"
        current = path.read_text(encoding="utf-8") if path.exists() else "(아직 없음)"
        r = client.messages.create(
            model=MODEL,
            max_tokens=4000,
            messages=[{"role": "user", "content": f"""Threads 글쓰기 지침을 갱신한다.
목적: {desc}
현재 지침:
{current}

반응 좋은 게시글 {len(rows)}개의 분석 요약(JSON):
{json.dumps(rows, ensure_ascii=False)}

1. 여러 글에서 반복되는 요인만 지침으로 만든다. 한두 번 나온 요인은 넣지 않는다.
2. 번호 목록 10개 이하, 각 항목 한 문장.
3. 현재 지침에서 데이터와 맞지 않는 항목은 지운다.
4. 지침 본문만 출력한다."""}],
        )
        if r.stop_reason != "end_turn":
            raise RuntimeError(f"스타일 생성 실패 ({r.stop_reason})")
        text = "".join(b.text for b in r.content if b.type == "text").strip()
        path.write_text(f"# {desc}\n\n분석 {len(rows)}개 기준 ({datetime.now(KST):%Y-%m-%d})\n\n{text}\n",
                        encoding="utf-8")
    state["styled"] = edge
    save(STATE, state)
    print(f"스타일 수정안을 만들었다 (누적 {edge}개 기준)")


if __name__ == "__main__":
    {"collect": collect, "style": style}[sys.argv[1]]()
