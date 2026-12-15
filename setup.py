"""비밀값을 화면에 보이지 않게 입력받아 GitHub Secrets에 등록한다.

사용: python setup.py   (gh CLI 로그인 필요. 빈 입력은 그 항목을 건너뛴다)
"""
import json
import subprocess
import urllib.parse
import urllib.error
import urllib.request
from getpass import getpass

REPO = "ththink/threads-autopost"
THREADS = "https://graph.threads.com"


def get(url, **params):
    try:
        with urllib.request.urlopen(f"{url}?{urllib.parse.urlencode(params)}") as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        # 오류 본문에는 토큰이 없고 원인 메시지가 있다.
        raise SystemExit(f"  요청 실패 {e.code}: {e.read().decode(errors='replace')}")


def put_secret(name, value):
    # 값은 표준 입력으로 넘겨 명령줄·로그에 남기지 않는다.
    subprocess.run(["gh", "secret", "set", name, "-R", REPO], input=value.encode(), check=True)
    print(f"  {name} 등록")


def long_lived(token, secret):
    # 이미 장기 토큰이면 교환이 실패하므로 그대로 쓴다.
    try:
        return get(f"{THREADS}/access_token", grant_type="th_exchange_token",
                   client_secret=secret, access_token=token)["access_token"]
    except Exception:
        return token


def threads():
    token = getpass("Threads 액세스 토큰 (앱 대시보드에서 생성): ").strip()
    if not token:
        return
    # 붙여넣기가 잘렸는지 보려고 길이만 출력한다(보통 100자 이상).
    print(f"  입력 길이 {len(token)}자")
    secret = getpass("Threads 앱 시크릿 (단기 토큰 교환용, 없으면 Enter): ").strip()
    if secret:
        token = long_lived(token, secret)
    me = get(f"{THREADS}/v1.0/me", fields="id,username", access_token=token)
    print(f"  계정 @{me['username']} 확인")
    put_secret("THREADS_TOKEN", token)
    put_secret("THREADS_USER_ID", str(me["id"]))


def chat_id(updates):
    chats = [u["message"]["chat"]["id"] for u in updates.get("result", []) if "message" in u]
    return chats[-1] if chats else None


def telegram():
    token = getpass("텔레그램 봇 토큰 (먼저 봇에게 아무 메시지나 보낸다): ").strip()
    if not token:
        return
    cid = chat_id(get(f"https://api.telegram.org/bot{token}/getUpdates"))
    if cid is None:
        print("  봇이 받은 메시지가 없다. 봇에게 메시지를 보낸 뒤 다시 실행한다.")
        return
    put_secret("TELEGRAM_BOT_TOKEN", token)
    put_secret("TELEGRAM_CHAT_ID", str(cid))
    print(f"  Chrome 확장 옵션에 넣을 채팅 ID: {cid}")


def plain(name, prompt):
    value = getpass(prompt).strip()
    if value:
        put_secret(name, value)


if __name__ == "__main__":
    threads()
    telegram()
    plain("CLAUDE_CODE_OAUTH_TOKEN", "Claude 구독 토큰 (claude setup-token 출력): ")
    plain("GH_PAT", "GitHub fine-grained 토큰 (GH_PAT): ")
    print("끝. 등록된 목록:")
    subprocess.run(["gh", "secret", "list", "-R", REPO])
