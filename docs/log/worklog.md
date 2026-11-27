# 작업 내역

진행한 작업을 날짜 순서로 기록합니다.

## 2026-10-21 — 가능 여부 검토

**질문**: Claude가 프리미어나 CapCut을 직접 조작해서 영상을 편집하고 업로드까지 할 수 있는가?

**결론**:
- 데스크톱 편집 프로그램의 화면을 보고 마우스로 조작하는 것은 이 환경에서 불가능합니다.
- 대신 **FFmpeg 명령과 스크립트**로 컷 편집, 9:16 변환, 자막, BGM을 처리할 수 있습니다.
- 업로드는 사용자가 로그인한 브라우저에서 도울 수 있지만, 로그인과 최종 게시는 사람이 확인해야 합니다.

**후속 질문**: "GPT로 기획부터 업로드까지 자동화한 틱톡 계정"은 어떻게 만든 것인가?

**정리한 일반 구조**:

```
[스케줄러] → ①기획 → ②대본 → ③음성 → ④소스 수집 → ⑤편집·자막 → ⑥업로드 → ⑦성과 수집
```

- LLM은 기획과 대본(장면별 JSON)만 맡고, 나머지는 TTS API, 스톡 영상 API, FFmpeg, 업로드 API가 처리합니다.
- 연결 방식은 노코드(n8n, Make)이거나 Python 스크립트 + 스케줄러입니다.
- 주의할 점은 틱톡 AI 라벨 정책, 비공식 자동 업로드의 계정 제재 위험, 수집 영상의 저작권입니다.

## 2026-10-26 — v0.1 파이프라인 구현

`D:\workspace\shorts-auto`에 "업로드 직전까지" 동작하는 최소 버전을 만들었습니다.
(기존 `D:\workspace\shortsMakers` Electron 편집기 프로젝트와는 별개입니다.)

| 파일 | 내용 |
|---|---|
| `shorts/planner.py` | OpenAI·Anthropic REST 호출, 장면별 JSON 대본, 데모 대본 |
| `shorts/tts.py` | edge-tts 장면별 음성, 실패 시 무음 대체 |
| `shorts/footage.py` | Pexels 세로 영상 검색·다운로드, 키 없으면 단색 배경 |
| `shorts/editor.py` | FFmpeg 장면 클립 → concat → ASS 자막 → BGM 믹스 |
| `shorts/main.py` | CLI 진입점, `output/<시각>_<주제>/`에 결과 저장, `upload.txt` 생성 |

**확인한 환경**: Windows 11, Python 3.13.3, FFmpeg 8.0.1 (gyan.dev full build, libass 포함), edge-tts 7.3.1

**검증 (데모 모드)**: 1080x1920 H.264/AAC 21.9초 영상 생성, 한국어 음성과 자막 정상, 처리 시간 약 16초. 자세한 결과는 [⑤ 편집](/pipeline/editor#검증-결과-2026-10-26-데모-모드)에 있습니다.

**결정한 것**:
- 편집은 MoviePy 대신 FFmpeg를 직접 호출합니다. 의존성이 적고, 프리미어 작업과의 대응이 명령에 그대로 보입니다.
- Windows 경로의 콜론 문제를 피하려고 자막 필터는 작업 폴더 기준 상대 경로로 씁니다.
- 업로드는 자동화하지 않고 `upload.txt`만 만듭니다.

## 2026-11-27 — 스톡 영상 대체 검색, 위키, GitHub

**질문**: 필요한 영상을 프로그램이 자동으로 내려받아 넣는 방식이 가능한가?

**답**: v0.1에 이미 Pexels 자동 다운로드가 들어 있고, 데모에서 단색 배경이 나온 것은 키가 없었기 때문입니다.
다만 Pexels만으로는 구체적인 장면(한국 관련 소재 등)의 결과가 부족할 수 있어 대체 검색을 추가했습니다.

**변경 사항**:
- `footage.py`: 검색 순서를 **Pexels → Pixabay → 넓힌 검색어로 재검색 → 단색 배경**으로 바꿨습니다. 한쪽 API 오류가 전체를 멈추지 않게 했고, Pexels·Pixabay 영상 ID로 중복 사용을 막습니다.
- `planner.py`: `broaden_keyword` 추가. LLM에게 더 일반적인 검색어를 받고, LLM이 없으면 첫 단어만 남깁니다. 제공자 선택 로직을 `_provider()`로 정리했습니다.
- `.env.example`: `PIXABAY_API_KEY` 추가
- `tests/test_footage.py`: 검색 순서를 검증하는 단위 테스트 6개 (가짜 응답 사용, 전부 통과)
- `docs/`: 이 위키 (VitePress), GitHub Actions로 Pages 배포
- GitHub 공개 저장소 [Hong-coding/shorts-auto](https://github.com/Hong-coding/shorts-auto) 생성

**아직 검증하지 못한 것**: 실제 API 키로 하는 LLM 대본 생성과 Pexels·Pixabay 검색. [테스트](/guide/testing#아직-실제로-확인하지-못한-것) 참고.
