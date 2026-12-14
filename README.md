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

`style.md`가 Claude에게 주는 지시문이다. 이 파일을 고치면 다음 생성부터 반영된다.

## 즉시 발행

GitHub 앱에서 Actions → post → Run workflow를 누른다.
`topic`에 주제를 넣으면 바로 생성해 발행한다. 비우면 큐 맨 앞 글을 발행한다.

## 처음 설정

1. developers.facebook.com에서 앱을 만든다. 사용 사례로 Threads API를 고른다.
2. 권한 `threads_basic`, `threads_content_publish`를 추가한다.
3. 앱 역할에 본인 Threads 계정을 테스터로 추가한다. Threads 앱에서 초대를 수락한다.
4. Graph API 탐색기에서 장기 토큰(60일)과 사용자 ID를 받는다.
5. console.anthropic.com에서 API 키를 만든다.
6. 저장소 Settings → Secrets → Actions에 아래 4개를 등록한다.

| 이름 | 값 |
|---|---|
| `ANTHROPIC_API_KEY` | Claude API 키 |
| `THREADS_TOKEN` | Threads 장기 액세스 토큰 |
| `THREADS_USER_ID` | Threads 사용자 ID (숫자) |
| `GH_PAT` | 이 저장소 Secrets 쓰기 권한의 fine-grained 토큰 (토큰 자동 갱신용) |

7. Actions → post → Run workflow에 주제를 넣어 한 번 실행해 본다.

## 개수·시각 바꾸기

1. `.github/workflows/post.yml`의 `cron`을 고친다. 시각은 UTC다(KST − 9시간).
2. 하루 개수를 바꾸면 발행 cron 시각 수와 `POSTS_PER_DAY`(기본 5)를 함께 바꾼다.

## 테스트

```
python -m unittest test_post
```
