# 문제 해결

## 증상별 확인

| 증상 | 원인 가설 | 확인 방법 | 조치 |
|---|---|---|---|
| `ffmpeg`를 찾을 수 없음 | FFmpeg 미설치 또는 PATH 미등록 | `ffmpeg -version` | `winget install Gyan.FFmpeg` 후 터미널 재시작 |
| 자막 단계에서 `No such filter: 'ass'` | libass 없는 FFmpeg 빌드 | `ffmpeg -filters` 결과에 `ass` 없음 | full 빌드로 재설치 |
| 자막 한글이 네모(□)로 나옴 | 시스템에 Malgun Gothic 없음 (macOS·Linux) | `editor.py`의 `Style:` 폰트 이름 | 설치된 한글 폰트(예: `NanumGothic`)로 변경 |
| 소리가 안 나옴, 로그에 `TTS 실패 → 무음` | edge-tts 차단·네트워크 오류 | 로그의 예외 이름 | 네트워크 확인, `pip install -U edge-tts`, 유료 TTS로 교체 |
| 콘솔 한글이 깨짐 | 콘솔 코드 페이지 문제 | | `set PYTHONIOENCODING=utf-8` 후 실행 |
| 모든 장면이 그라데이션 배경 | 스톡 영상 키 없음 | 로그에 `KEY가 없어` | `.env`에 `PEXELS_API_KEY` 또는 `PIXABAY_API_KEY` 입력 |
| 일부 장면만 그라데이션 배경 | 검색 결과 없음 | 로그에 `끝내 못 찾음` | `script.json`의 keyword를 더 일반적인 단어로 바꾸거나 프롬프트 규칙 보완 |
| `JSON을 찾을 수 없습니다` | LLM 응답 형식 오류 | 오류 메시지에 응답 앞부분 출력 | 다시 실행, 또는 다른 모델 지정 |
| 대본 생성 시 401·404 | 잘못된 키 또는 없어진 모델명 | HTTP 상태 코드 | 키 재발급, `OPENAI_MODEL`·`ANTHROPIC_MODEL`을 현재 모델명으로 지정 |
| 로그에 `openai-whisper가 없어` | Whisper 미설치 | `python -c "import whisper"` | `pip install -r requirements-whisper.txt` (설치 안 해도 동작은 함) |
| 자막이 일부 장면에서 어긋남 | Whisper 인식 실패, 대본과 불일치 | 실행 폴더의 `align.json`에서 `recognized`와 대본 비교 | `WHISPER_MODEL=small`로 올리기, BGM 없이 확인 |
| Whisper 단계가 너무 느림 | CPU에서 큰 모델 사용 | `WHISPER_MODEL` 값 | `base` 또는 `tiny`로 낮추기 |
| 전체 처리가 느림 | 어느 단계가 느린지 모름 | 로그의 `[음성] 7.6초`, `[자막] 36.1초` 같은 단계별 시간 | 가장 느린 단계부터: 자막이면 `WHISPER_MODEL=tiny`, 장면 클립이면 `--no-motion` |
| `--transition` 값을 바꾸니 `명령 실패` | 없는 xfade 효과 이름 | FFmpeg 오류 메시지 | `fade`, `slideup` 등 FFmpeg xfade 문서의 이름 사용 |
| 확대 화면이 미세하게 떨림 | zoompan의 정수 픽셀 반올림 | 느린 확대 장면을 재생해 확인 | `editor.py`의 `scale={W * 2}:{H * 2}` 배율을 3으로 올리기(더 느려짐) |
| 영상이 목표보다 너무 짧거나 김 | LLM이 글자 수 규칙을 안 지킴 | `script.json` 글자 수 | `--seconds` 조정, 프롬프트 보완 |

## 중간 산출물로 원인 찾기

실행 폴더의 중간 파일을 순서대로 열어 보면 어느 단계에서 문제가 생겼는지 알 수 있습니다.

| 파일 | 확인할 것 |
|---|---|
| `script.json` | 대본 내용, keyword가 적절한지 |
| `audio_00.mp3` … | 음성이 정상인지 |
| `src_00.mp4` … | 내려받은 영상이 장면과 맞는지 |
| `scene_00.mp4` … | 크롭·길이가 맞는지 |
| `align_input.wav` | Whisper에 넣은, 장면 음성을 이어 붙인 파일 |
| `align.json` | Whisper가 들은 문장과 조각별 시각 |
| `subs.ass` | 자막 문구와 시간 |

FFmpeg 명령이 실패하면 `명령 실패:` 뒤에 FFmpeg의 오류 메시지 끝부분이 함께 출력됩니다.
