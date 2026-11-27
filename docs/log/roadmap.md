# 로드맵

우선순위 순서입니다. 끝난 항목은 [작업 내역](/log/worklog)으로 옮깁니다.

## 다음 할 일

| 순서 | 항목 | 내용 |
|---|---|---|
| 1 | 실제 API 검증 | OpenAI 또는 Anthropic, Pexels, Pixabay 키를 넣고 실제 영상을 만들어 결과 확인 |
| 2 | Whisper 자막 타이밍 | 글자 수 비율 대신 음성 인식 타임스탬프로 단어 단위 자막 (이 PC에 openai-whisper 설치됨) |
| 3 | 영상 움직임 | 단색·정지 장면에 느린 줌(Ken Burns) 효과, 장면 전환 효과 |
| 4 | 자막 강조 | 핵심 단어 색 바꾸기, 한 단어씩 나타나는 효과 |
| 5 | 유료 TTS 선택 | OpenAI TTS 또는 ElevenLabs를 옵션으로 추가 |
| 6 | 주제 자동 추천 | LLM으로 `topics.txt`를 채우는 보조 명령 |

## 검토만 하는 항목

- **TikTok Content Posting API 업로드**: 앱 심사와 정책 확인이 먼저입니다. [⑥ 업로드](/pipeline/upload) 참고.
- **성과 수집 → 기획 피드백**: 조회수 데이터를 모아 다음 주제 선정에 반영합니다. 업로드 API 연동 이후에 가능합니다.
