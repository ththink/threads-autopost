# threads-autopost

주제를 `queue.json`에 적으면 Claude가 본문을 생성하고 Threads에 발행한다.

| 시각 (KST) | 동작 |
|---|---|
| 07:00 | 큐 앞쪽 5개 주제의 본문을 생성해 `queue.json`에 저장 |
| 09·12·15·18·21시 | 맨 앞 글 하나를 발행하고 `posted.json`으로 옮김 |

07시 이후 첫 발행 전까지 사용자가 `queue.json`의 본문을 고치거나 지울 수 있다.
고친 본문은 다시 생성하지 않는다.

## 글 목록 (`queue.json`)

```json
[
  {"topic": "주제만 적으면 07시에 본문을 생성한다"},
  {"text": "본문을 직접 쓰면 그대로 발행한다"},
  {"topic": "이미지와 함께", "image": "media/a.jpg"},
  {"text": "영상과 함께", "video": "https://공개주소/clip.mp4"}
]
```

1. 본문은 500자 이하여야 한다. 생성 글은 400자 이하로 요청한다.
2. 07시 이후에 추가한 주제는 발행 시각에 바로 생성해 발행한다.
3. `image`·`video`는 공개 URL이다. `media/a.jpg` 같은 상대 경로는 이 저장소 파일을 쓴다.
4. 이미지: JPEG·PNG, 8MB 이하. 영상: MP4·MOV(H.264), 5분·1GB 이하, 9:16 권장.

## 문체 바꾸기

`style.md`가 Claude에게 주는 기본 지시문이다. 이 파일을 고치면 다음 생성부터 반영된다.
글에 `"goal"`을 적으면 `style/<goal>.md`(학습한 목적별 지침)를 함께 쓴다.

| goal | 목적 | 판단 지표 |
|---|---|---|
| `share` | 공유형 | 리포스트·인용 |
| `engage` | 상호작용형 | 답글 |
| `like` | 공감형 | 좋아요 |
| `reach` | 도달형 | 조회수 ÷ 팔로워 |

## 반응 좋은 글 스크랩·학습

1. 사용자가 반응 좋은 글을 직접 골라 텔레그램 봇으로 보낸다.
   - 휴대폰: Threads 화면 캡처 → 공유 → 내 봇.
   - PC: Chrome 확장(`extension/`) 버튼 → 보이는 화면을 봇으로 보낸다.
2. 09·13·18시(KST)에 Actions가 캡처를 가져가 Claude로 분석한다(본문, 수치, 목적, 인기 요인).
3. 원문·캡처는 비공개 Vault `01_raw/threads/`에 저장한다. 이 공개 저장소의 `scraps.json`에는 수치·요인 요약만 남긴다.
4. 봇이 분석 결과를 답장한다.
5. 분석이 40개를 넘을 때마다 `style/<goal>.md` 수정안 PR이 열린다. 사용자가 merge하면 반영된다.

자동 수집(크롤링)은 하지 않는다. 텔레그램은 메시지를 24시간만 보관하므로 하루 3회 분석이 그 안에 가져간다.

### 텔레그램 봇 만들기

1. 텔레그램에서 @BotFather에게 `/newbot`을 보낸다. 받은 토큰이 `TELEGRAM_BOT_TOKEN`이다.
2. 만든 봇에게 아무 메시지나 보낸다.
3. 브라우저에서 `https://api.telegram.org/bot<토큰>/getUpdates`를 연다. `"chat":{"id":숫자}`가 `TELEGRAM_CHAT_ID`다.
4. 확인한 메시지는 다음 분석 때 무시된다(사진이 아님).

### Chrome 확장 설치

1. `chrome://extensions` → 개발자 모드 켜기 → 압축해제된 확장 프로그램 로드 → `extension/` 폴더.
2. 확장 옵션에 봇 토큰과 채팅 ID를 저장한다.
3. Threads 게시글을 열고 확장 버튼을 누른다. 배지가 OK면 전송 성공이다.

## 즉시 발행

GitHub 앱에서 Actions → post → Run workflow를 누른다.
`topic`에 주제를 넣으면 바로 생성해 발행한다. 비우면 큐 맨 앞 글을 발행한다.

## 처음 설정

1. developers.facebook.com에서 앱을 만든다. 사용 사례로 Threads API를 고른다.
2. 권한 `threads_basic`, `threads_content_publish`를 추가한다.
3. 앱 역할에 본인 Threads 계정을 테스터로 추가한다. Threads 앱에서 초대를 수락한다.
4. 앱 대시보드의 Threads 사용 사례 설정에서 액세스 토큰을 생성한다.
5. 터미널에서 `claude setup-token`을 실행한다. 나온 토큰(1년 유효)이 `CLAUDE_CODE_OAUTH_TOKEN`이다. Claude 구독(Pro·Max)으로 생성·분석하므로 API 결제가 없다.
6. 아래 6개를 Secrets에 등록한다. `python setup.py`를 실행하면 값을 가린 채 입력받아 등록한다.
   - Threads 토큰은 단기 토큰이면 앱 시크릿으로 장기 토큰(60일)으로 바꾼다. 사용자 ID는 자동으로 찾는다.
   - 텔레그램 채팅 ID는 봇 토큰으로 자동으로 찾는다.

| 이름 | 값 |
|---|---|
| `CLAUDE_CODE_OAUTH_TOKEN` | `claude setup-token` 토큰. 구독 사용 한도를 함께 쓴다 |
| `THREADS_TOKEN` | Threads 장기 액세스 토큰 |
| `THREADS_USER_ID` | Threads 사용자 ID (숫자) |
| `GH_PAT` | fine-grained 토큰. 이 저장소: Secrets 쓰기(토큰 갱신). `MyVinylRoom_Vault`: Contents 쓰기(원문 저장) |
| `TELEGRAM_BOT_TOKEN` | 텔레그램 봇 토큰 |
| `TELEGRAM_CHAT_ID` | 내 텔레그램 채팅 ID (이 채팅의 사진만 분석한다) |

7. Settings → Actions → General → Workflow permissions에서 "Allow GitHub Actions to create and approve pull requests"를 켠다(스타일 PR용, 켜 둠).
8. Actions → post → Run workflow에 주제를 넣어 한 번 실행해 본다.

## 개수·시각 바꾸기

1. `.github/workflows/post.yml`의 `cron`을 고친다. 시각은 UTC다(KST − 9시간).
2. 하루 개수를 바꾸면 발행 cron 시각 수와 `POSTS_PER_DAY`(기본 5)를 함께 바꾼다.

## 테스트

```
python -m unittest test_post test_scrap
```
