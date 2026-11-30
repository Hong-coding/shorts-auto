# 빠른 시작

## 1. 준비물

| 항목 | 확인 명령 | 비고 |
|---|---|---|
| Python 3.10 이상 | `python --version` | |
| FFmpeg (PATH 등록) | `ffmpeg -version` | Windows는 `winget install Gyan.FFmpeg` |
| 인터넷 연결 | | 음성(edge-tts)과 스톡 영상 다운로드에 필요 |

FFmpeg는 자막을 굽는 `ass` 필터(libass)가 들어 있는 빌드여야 합니다. 아래 명령에 `ass`가 나오면 됩니다.

```bash
ffmpeg -hide_banner -filters | findstr " ass "
```

## 2. 설치

```bash
git clone https://github.com/Hong-coding/shorts-auto.git
cd shorts-auto
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

macOS·Linux에서는 `.venv\Scripts\python` 대신 `.venv/bin/python`을 씁니다.

## 3. 데모 실행 (API 키 없이)

```bash
.venv\Scripts\python -m shorts "아무 주제" --demo
```

미리 넣어 둔 데모 대본과 그라데이션 배경으로 전체 흐름이 끝까지 도는지 확인합니다.
PC 성능에 따라 1~2분 걸립니다. 단계마다 걸린 시간이 로그에 나오므로 느린 단계를 바로 알 수 있습니다.

```
[기획] API 키가 없어 데모 대본을 사용합니다 (주제는 제목에만 반영).
[기획] 제목: 아무 주제 — 30초 정리 / 장면 5개
[음성] 5개 장면, 총 20.4초
[음성] 7.6초
[소스] PEXELS_API_KEY·PIXABAY_API_KEY가 없어 모든 장면을 기본 배경(그라데이션)으로 만듭니다.
[편집] 장면 1/5 클립 생성
...
[편집] 장면 클립 11.6초
[자막] Whisper(base) 모델로 타이밍 정렬 중...
[자막] Whisper 정렬 5/5개 장면 (나머지는 글자 수 비율)
[자막] 36.1초
[편집] 장면 전환 'fade' 0.25초, 움직임 켬
[편집] 최종 인코딩 16.2초
[완료] D:\...\output\20261130_095037_아무_주제\final.mp4  (72초 소요)
```

## 4. 실제 실행

`.env.example`을 `.env`로 복사하고 키를 채웁니다. 어떤 키가 무엇에 쓰이는지는 [설정(.env)과 옵션](/guide/configuration)에 있습니다.

```bash
copy .env.example .env
```

```bash
.venv\Scripts\python -m shorts "직장인 점심시간 5분 스트레칭" --scenes 6 --seconds 40
```

결과는 `output/` 아래에 실행마다 새 폴더로 쌓입니다. `final.mp4`를 확인한 뒤 `upload.txt`의 문구를 붙여 틱톡에 올립니다.

## 5. 위키 로컬 실행 (선택)

이 위키를 로컬에서 보려면 Node.js 22가 필요합니다.

```bash
npm install
npm run docs:dev
```

브라우저에서 `http://localhost:5184`를 엽니다.
