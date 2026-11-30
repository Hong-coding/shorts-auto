# 전체 구조

## 흐름

```
python -m shorts "주제"
        │
        ▼
 ①② planner.py   LLM에게 장면별 JSON 대본 요청 ─────────▶ script.json
 ③  tts.py       장면마다 내레이션 mp3 생성 ────────────▶ audio_00.mp3 …
 ④  footage.py   keyword로 스톡 영상 검색·다운로드 ──────▶ src_00.mp4 …
 ⑤  editor.py    클립·움직임 → 장면 전환 → 자막 → BGM ──▶ final.mp4
 ⑥  main.py      제목·본문·해시태그 정리 ───────────────▶ upload.txt
```

[main.py](https://github.com/Hong-coding/shorts-auto/blob/main/shorts/main.py)는 위 단계를 순서대로 부르기만 합니다. 각 단계는 앞 단계의 결과 파일과 값만 받으므로 하나씩 따로 바꿀 수 있습니다.

## 단계 사이를 잇는 데이터

자동화의 핵심은 **단계 사이에 넘기는 데이터 형식을 정해 두는 것**입니다. 이 프로젝트에서는 대본 JSON 하나가 모든 단계를 잇습니다.

```json
{
  "title": "출근 전 5분, 커피 언제 마실까?",
  "caption": "아침 커피 타이밍을 30초로 정리했어요.",
  "hashtags": ["#커피", "#생활꿀팁", "#쇼츠"],
  "scenes": [
    { "text": "매일 아침 마시는 커피, 언제가 가장 좋을까요?", "keyword": "coffee morning" },
    { "text": "일어나자마자보다 한두 시간 뒤가 좋다는 의견이 많습니다.", "keyword": "alarm clock wake up" }
  ]
}
```

| 필드 | 쓰는 곳 |
|---|---|
| `scenes[].text` | ③ 음성 낭독, ⑤ 자막 |
| `scenes[].keyword` | ④ 스톡 영상 검색 |
| `title`, `caption`, `hashtags` | ⑥ 게시 문구 |

장면 단위로 나눈 이유는 **장면마다 음성 길이를 재야 영상 컷과 자막 타이밍을 맞출 수 있기** 때문입니다.

## 실패해도 끝까지 도는 설계

한 단계가 실패해도 영상은 끝까지 만들어지도록 단계마다 대체 동작을 두었습니다.

| 단계 | 실패 상황 | 대체 동작 |
|---|---|---|
| 대본 | LLM 키 없음 | 데모 대본 |
| 음성 | edge-tts 차단·네트워크 오류 | 글자 수로 길이를 추정한 무음 |
| 소스 | 키 없음, 검색 결과 없음, 다운로드 실패 | Pixabay → 넓힌 검색어 재검색 → 그라데이션 배경 |
| 자막 | Whisper 미설치, 인식 실패, 대본과 불일치 | 그 장면만 글자 수 비율 |
| 편집 | BGM 파일 없음 | BGM 없이 렌더링 |

대체 동작이 일어나면 `[음성]`, `[소스]` 같은 로그로 알려 줍니다.

## 파일 구조

```
shorts-auto/
├─ shorts/
│  ├─ main.py      # 진입점, 단계 연결
│  ├─ planner.py   # ①② LLM 대본, 검색어 넓히기
│  ├─ tts.py       # ③ 음성
│  ├─ footage.py   # ④ 스톡 영상 (Pexels → Pixabay → 재검색)
│  ├─ editor.py    # ⑤ FFmpeg 편집 (Ken Burns, 장면 전환, 자막, BGM)
│  ├─ align.py     # ⑤ Whisper 자막 타이밍 정렬
│  └─ util.py      # .env 로딩, ffmpeg 실행
├─ tests/          # 단위 테스트
├─ docs/           # 이 위키 (VitePress)
├─ assets/         # bgm.mp3 (선택, git 제외)
├─ output/         # 실행 결과 (git 제외)
├─ .env.example
└─ requirements.txt
```
