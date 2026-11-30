# ③ 음성 (tts)

소스: [shorts/tts.py](https://github.com/Hong-coding/shorts-auto/blob/main/shorts/tts.py)

## 하는 일

장면마다 `text`를 읽어 `audio_00.mp3`, `audio_01.mp3` … 를 만들고, ffprobe로 **각 파일의 길이(초)**를 재서 돌려줍니다.
이 길이가 ⑤ 편집에서 장면 클립 길이와 자막 타이밍의 기준이 됩니다.

## 왜 장면별로 따로 만드나

대본 전체를 한 파일로 읽히면 어느 문장이 몇 초에 시작하는지 알 수 없습니다.
장면마다 파일을 나누면 길이를 정확히 알 수 있어서 장면 컷을 정확히 맞출 수 있습니다.
장면 안의 자막 조각 시각은 이 파일을 Whisper로 분석해 정합니다([⑤ 편집·자막](/pipeline/editor#3-자막)).

## edge-tts

Microsoft Edge 브라우저의 "소리 내어 읽기" 음성을 쓰는 오픈소스 라이브러리입니다. API 키가 필요 없어 시작용으로 적합합니다.

```python
await edge_tts.Communicate(text, "ko-KR-SunHiNeural", rate="+10%").save("audio_00.mp3")
```

::: warning 비공식 경로
edge-tts는 공식 API가 아닌 경로를 쓰므로 언제든 막힐 수 있습니다.
상업 채널이라면 OpenAI TTS, ElevenLabs, 네이버 클로바 보이스 같은 유료 API로 바꾸는 것을 권합니다.
`_edge_tts` 함수만 바꾸면 되고, 나머지 단계는 mp3 파일만 있으면 그대로 동작합니다.
:::

## 실패 시 무음 대체

네트워크 차단이나 모듈 미설치로 TTS가 실패하면, 글자 수 × 0.15초(최소 2초) 길이의 무음 mp3를 만듭니다.
음성은 없지만 자막과 영상은 끝까지 만들어져서 다른 단계를 점검할 수 있습니다.

```
[음성] 장면 3 TTS 실패 → 무음 4.2초로 대체 (ClientConnectorError)
```
