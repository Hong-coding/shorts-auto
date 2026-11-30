# shorts-auto — 주제 하나로 쇼츠 영상 자동 생성

주제를 한 줄 넣으면 **기획 → 대본 → 음성 → 스톡 영상 수집 → 편집·자막**까지 자동으로 처리해
업로드 직전의 9:16 mp4와 게시 문구를 만들어 줍니다. 업로드는 사람이 확인한 뒤 직접 합니다.

📖 **위키**: https://hong-coding.github.io/shorts-auto/ — 단계별 원리, 설정, 문제 해결, 작업 내역

```
python -m shorts "아침 커피 마시기 좋은 시간"
        │
        ▼
 ①② planner.py   LLM에게 장면별 JSON 대본 요청 ─────▶ script.json
 ③  tts.py       장면마다 내레이션 mp3 생성 ────────▶ audio_00.mp3 …
 ④  footage.py   keyword로 스톡 영상 검색·다운로드 ───▶ src_00.mp4 …
 ⑤  editor.py    클립·움직임 → 장면 전환 → 자막 → BGM ─▶ final.mp4
 ⑥  main.py      제목·본문·해시태그 정리 ─────────────▶ upload.txt
```

## 1. 빠른 시작

필요한 것: Python 3.10 이상, FFmpeg(PATH 등록), 인터넷 연결

```bash
cd D:\workspace\shorts-auto
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

**API 키 없이 흐름만 확인** (고정 데모 대본 + 그라데이션 배경):

```bash
.venv\Scripts\python -m shorts "아무 주제" --demo
```

**실제로 쓰기**: `.env.example`을 `.env`로 복사하고 키를 채웁니다.

| 키 | 용도 | 없으면 |
|---|---|---|
| `OPENAI_API_KEY` 또는 `ANTHROPIC_API_KEY` | 대본 생성 | 데모 대본 |
| `PEXELS_API_KEY` | 스톡 영상 1순위 ([무료 발급](https://www.pexels.com/api/)) | Pixabay만 사용 |
| `PIXABAY_API_KEY` | 스톡 영상 2순위 ([무료 발급](https://pixabay.com/api/docs/)) | Pexels만 사용 (둘 다 없으면 그라데이션 배경) |

```bash
.venv\Scripts\python -m shorts "직장인 점심시간 5분 스트레칭" --scenes 6 --seconds 40
```

결과는 `output/<날짜시각>_<주제>/` 폴더에 쌓입니다.

| 파일 | 내용 |
|---|---|
| `final.mp4` | 완성 영상 (1080x1920, H.264/AAC) |
| `upload.txt` | 틱톡에 붙여넣을 제목·본문·해시태그 |
| `script.json` | LLM이 만든 대본 (장면별 text, keyword) |
| `credits.txt` | 사용한 Pexels 영상 출처 |
| `subs.ass`, `scene_*.mp4` 등 | 중간 산출물 (문제 생길 때 확인용) |

옵션: `--voice ko-KR-InJoonNeural`(남성 음성), `--rate +15%`(말 빠르게), `--transition slideup`(장면 전환 효과), `--no-motion`(움직임 끄기).
배경음악은 `assets/bgm.mp3`에 넣으면 자동으로 작게 섞입니다(라이선스 확인된 음원만 사용).

## 2. 단계별 설명

### ①② 기획·대본 — `planner.py`
자동화의 핵심은 **LLM에게 자유 글이 아니라 정해진 JSON 형식을 받는 것**입니다.

```json
{
  "title": "...", "caption": "...", "hashtags": ["#..."],
  "scenes": [ {"text": "내레이션 문장", "keyword": "coffee morning"} ]
}
```

- `text`는 음성과 자막에, `keyword`(영어)는 스톡 영상 검색에 바로 쓰입니다.
  이렇게 받아야 다음 단계가 사람 손 없이 이어집니다.
- 프롬프트(`PROMPT`)에 "첫 3초 후킹", "마지막 팔로우 유도", "불확실한 수치 금지" 같은 규칙을 넣어 품질을 맞춥니다.
  **채널 성격에 맞게 이 프롬프트를 다듬는 것이 품질에 가장 큰 영향을 줍니다.**
- OpenAI·Anthropic 둘 다 지원하고, `.env`에 있는 키를 보고 자동으로 고릅니다.
  모델명은 `OPENAI_MODEL`, `ANTHROPIC_MODEL`로 바꿀 수 있습니다(기본값은 바뀔 수 있으니 각 사 문서에서 확인).

### ③ 음성 — `tts.py`
- 장면마다 mp3를 따로 만듭니다. 장면별 길이를 정확히 알아야 영상 컷과 자막 타이밍을 맞출 수 있기 때문입니다.
- **edge-tts**(Microsoft Edge 낭독 음성)를 써서 키 없이 동작합니다. 다만 비공식 경로라 막힐 수 있습니다.
  실패하면 무음으로 대체해 파이프라인은 끝까지 돕니다.
- 상업 채널이라면 OpenAI TTS, ElevenLabs, 클로바 보이스 같은 유료 API로 바꾸는 것을 권합니다.
  `_edge_tts` 함수만 교체하면 됩니다.

### ④ 소스 수집 — `footage.py`
- 검색 순서: **Pexels → Pixabay → LLM으로 넓힌 검색어 재검색 → 그라데이션 배경**.
- Pexels 영상 검색 API에 `keyword`와 `orientation=portrait`를 넣어 세로 영상을 찾습니다.
- 해상도는 1920에 가장 가까운 파일을 고르고(4K는 너무 무거워서 제외), 이미 쓴 영상은 건너뛰어 반복을 막습니다.
- AI 생성 영상(Runway, Sora 계열)이나 이미지(DALL·E)로 바꾸려면 이 파일만 교체하면 됩니다.

### ⑤ 편집 — `editor.py`
프리미어에서 손으로 하던 작업을 FFmpeg 명령으로 옮겼습니다.

| 사람이 하던 일 | FFmpeg 처리 |
|---|---|
| 클립을 세로 화면에 꽉 차게 맞추기 | `scale=...:force_original_aspect_ratio=increase,crop=1080:1920` |
| 내레이션 길이에 맞춰 컷 자르기 | `-t <음성 길이 + 0.3초>`, 짧으면 `-stream_loop -1`로 반복 |
| 천천히 확대·이동 (Ken Burns) | `zoompan` (장면마다 확대·축소·위아래 훑기를 번갈아) |
| 장면 전환 | `xfade` (기본 `fade` 0.25초, `--transition`으로 변경) |
| 자막 넣기 | 문장을 14자 안팎으로 쪼개고 Whisper로 말하는 시각을 찾아 ASS 파일 생성 → `ass` 필터로 굽기 |
| 배경음악 깔기 | `volume=0.12` + `amix`로 내레이션과 섞기 |

- 자막 타이밍은 **Whisper 단어 타임스탬프**로 맞춥니다(`align.py`). 자막 글자는 대본 원문을 쓰고 시각만 가져오며,
  Whisper가 지어낸 말은 대본과 글자 서열 정렬로 걸러 냅니다. 평균 오차 0.06초(글자 수 비율 방식은 0.35초).
  Whisper는 선택 설치입니다: `pip install -r requirements-whisper.txt`. 없으면 글자 수 비율로 대체합니다.
- 자막 스타일(폰트·크기·위치)은 `_write_ass`의 `Style:` 한 줄에서 바꿉니다.
  `MarginV`가 아래쪽 여백이며, 틱톡 하단 UI에 가리지 않도록 크게 잡아 두었습니다.

### ⑥ 업로드 — 일부러 자동화하지 않음
`upload.txt`만 만들고, 업로드는 사람이 영상을 확인한 뒤 직접 합니다. 이유는 다음과 같습니다.

- **공식 경로**는 TikTok **Content Posting API**입니다. 개발자 앱 등록, OAuth 로그인, 앱 심사가 필요하고,
  심사 전에는 비공개 게시만 되는 등 제한이 있는 것으로 알려져 있습니다(최신 조건은 TikTok 개발자 문서 확인).
- Playwright 같은 **브라우저 자동화**로 올리는 방법도 쓰이지만, 약관 위반이나 스팸 판정으로 계정이 제재될 위험이 있습니다.
- AI로 만든 콘텐츠는 틱톡에서 **AI 생성 라벨** 표시가 요구됩니다.

나중에 업로드까지 자동화하려면 `main.py` 마지막에 Content Posting API 호출 단계를 추가하면 됩니다.

## 3. 매일 자동 실행하기 (선택)

주제 목록 파일을 만들고 Windows 작업 스케줄러에 등록하면 "매일 아침 영상 1개 생성"이 됩니다.

```bat
:: run_daily.bat — topics.txt의 첫 줄을 주제로 사용
cd /d D:\workspace\shorts-auto
set /p TOPIC=<topics.txt
.venv\Scripts\python -m shorts "%TOPIC%"
```

주제 자체도 LLM에게 "오늘 올릴 주제 추천"으로 받게 하면 기획까지 자동이 됩니다.
다만 완전 자동은 영상이 비슷해지기 쉽습니다. **주제 선정과 최종 확인에 사람이 한 번 개입하는 구성**을 권합니다.

## 4. 주의 사항

- **API 키**는 `.env`에만 두고 git에 올리지 않습니다(`.gitignore`에 포함).
- **저작권**: Pexels 라이선스는 상업 이용을 허용하지만, 인물·상표가 나오는 영상은 따로 제한이 있을 수 있습니다.
  BGM과 폰트도 라이선스를 확인하십시오. 상업 이용 여부는 담당 부서에 확인을 권합니다.
- **사실 검증**: LLM 대본에는 틀린 정보가 섞일 수 있습니다. 건강·금융 같은 주제는 게시 전에 꼭 확인하십시오.

## 5. 파일 구조

```
shorts-auto/
├─ shorts/
│  ├─ main.py      # 진입점, 단계 연결
│  ├─ planner.py   # ①② LLM 대본
│  ├─ tts.py       # ③ 음성
│  ├─ footage.py   # ④ 스톡 영상
│  ├─ editor.py    # ⑤ FFmpeg 편집·자막
│  ├─ align.py     # ⑤ Whisper 자막 타이밍 정렬
│  └─ util.py      # .env 로딩, ffmpeg 실행
├─ tests/          # 단위 테스트 (python -m unittest discover tests)
├─ docs/           # 위키 (VitePress, npm run docs:dev)
├─ assets/         # bgm.mp3 (선택)
├─ output/         # 실행 결과
├─ .env.example
└─ requirements.txt
```
