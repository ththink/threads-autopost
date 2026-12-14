# threads-autopost

GitHub Actions가 매일 09:00(KST)에 `queue.json` 맨 앞 글을 Threads에 올린다.
올린 글은 `posted.json`으로 옮겨진다.

## 글 목록 (`queue.json`)

```json
[
  {"text": "글만"},
  {"text": "이미지와 함께", "image": "media/a.jpg"},
  {"text": "영상과 함께", "video": "https://공개주소/clip.mp4"}
]
```

1. `text`는 500자 이하로 쓴다.
2. `image`·`video`는 공개 URL이어야 한다.
3. `media/a.jpg` 같은 상대 경로는 이 저장소가 공개일 때만 쓸 수 있다.
4. 이미지: JPEG·PNG, 8MB 이하. 영상: MP4·MOV(H.264), 5분·1GB 이하, 9:16 권장.

## 처음 설정

1. developers.facebook.com에서 앱을 만든다. 사용 사례로 Threads API를 고른다.
2. 권한 `threads_basic`, `threads_content_publish`를 추가한다.
3. 앱 역할에 본인 Threads 계정을 테스터로 추가한다. Threads 앱에서 초대를 수락한다.
4. Graph API 탐색기에서 장기 토큰(60일)과 사용자 ID를 받는다.
5. 저장소 Settings → Secrets → Actions에 아래 3개를 등록한다.

| 이름 | 값 |
|---|---|
| `THREADS_TOKEN` | 장기 액세스 토큰 |
| `THREADS_USER_ID` | Threads 사용자 ID (숫자) |
| `GH_PAT` | 이 저장소 Secrets 쓰기 권한의 fine-grained 토큰 (토큰 자동 갱신용) |

6. Actions → post → Run workflow로 한 번 실행해 본다.

## 주기 바꾸기

`.github/workflows/post.yml`의 `cron`을 고친다. 시각은 UTC다(KST − 9시간).
예: 하루 두 번 09시·21시 → `"0 0,12 * * *"`.

## 테스트

```
python -m unittest test_post
```
