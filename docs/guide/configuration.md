# 설정(.env)과 옵션

## .env 키

`.env`는 프로젝트 루트에 두며 git에 올라가지 않습니다(`.gitignore`에 포함). 모든 키는 선택이고, 없으면 대체 동작으로 넘어갑니다.

| 키 | 용도 | 없을 때 |
|---|---|---|
| `OPENAI_API_KEY` | 대본 생성 (OpenAI) | Anthropic 키를 찾고, 그것도 없으면 데모 대본 |
| `ANTHROPIC_API_KEY` | 대본 생성 (Claude) | 위와 같음 |
| `LLM_PROVIDER` | `openai` · `anthropic` · `demo` 강제 지정 | 키가 있는 쪽 자동 선택 (OpenAI 우선) |
| `OPENAI_MODEL` | OpenAI 모델명 | `gpt-4o-mini` |
| `ANTHROPIC_MODEL` | Claude 모델명 | `claude-sonnet-5-5` |
| `PEXELS_API_KEY` | 스톡 영상 1순위 ([발급](https://www.pexels.com/api/)) | Pixabay만 사용 |
| `PIXABAY_API_KEY` | 스톡 영상 2순위 ([발급](https://pixabay.com/api/docs/)) | Pexels만 사용 |

::: tip 모델명
기본 모델명은 작성 시점 기준입니다. 각 회사가 모델을 바꾸거나 없앨 수 있으니, 오류가 나면 각 사 문서에서 현재 모델명을 확인해 `.env`에 지정하십시오.
:::

Pexels와 Pixabay 키가 **둘 다 없으면** 모든 장면이 단색 배경으로 만들어집니다.

## 명령 옵션

```bash
python -m shorts "주제" [옵션]
```

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--scenes` | `6` | 장면 수 (LLM에게 요청하는 개수) |
| `--seconds` | `40` | 목표 낭독 시간(초) |
| `--voice` | `ko-KR-SunHiNeural` | edge-tts 음성. 남성은 `ko-KR-InJoonNeural` |
| `--rate` | `+10%` | 말하기 속도. 예: `+0%`, `+20%` |
| `--demo` | 꺼짐 | 키가 있어도 데모 대본 사용 |

edge-tts에서 쓸 수 있는 한국어 음성 목록은 아래 명령으로 볼 수 있습니다.

```bash
.venv\Scripts\edge-tts --list-voices | findstr ko-KR
```

## 배경음악

`assets/bgm.mp3` 파일을 두면 자동으로 볼륨 12%로 깔립니다. 파일이 없으면 BGM 없이 만듭니다.
이 파일은 `.gitignore`에 들어 있어 저장소에 올라가지 않습니다. 라이선스가 확인된 음원만 쓰십시오.
