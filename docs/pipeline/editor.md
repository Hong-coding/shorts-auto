# ⑤ 편집·자막 (editor)

소스: [shorts/editor.py](https://github.com/Hong-coding/shorts-auto/blob/main/shorts/editor.py)

## 하는 일

프리미어 같은 편집 프로그램에서 손으로 하던 작업을 FFmpeg 명령으로 옮겼습니다. 네 단계로 나뉩니다.

| 사람이 하던 일 | FFmpeg 처리 |
|---|---|
| 클립을 세로 화면에 꽉 차게 맞추기 | `scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920` |
| 내레이션 길이에 맞춰 컷 자르기 | `-t <음성 길이 + 0.3초>`, 소스가 짧으면 `-stream_loop -1`로 반복 |
| 컷 이어 붙이기 | concat demuxer (`-c copy`, 재인코딩 없음) |
| 자막 넣기 | ASS 자막 파일 생성 → `ass` 필터로 화면에 굽기 |
| 배경음악 깔기 | `volume=0.12` + `amix`로 내레이션과 섞기 |

## 1) 장면 클립 만들기

장면마다 영상 소스와 음성을 합쳐 `scene_00.mp4`를 만듭니다.

```bash
ffmpeg -stream_loop -1 -i src_00.mp4 -i audio_00.mp3 -t 4.12 \
  -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1" \
  -af apad -map 0:v -map 1:a \
  -c:v libx264 -preset veryfast -pix_fmt yuv420p -c:a aac -ar 44100 -ac 2 scene_00.mp4
```

- `force_original_aspect_ratio=increase` + `crop`: 화면보다 크게 키운 뒤 가운데를 잘라, 가로 영상도 빈 공간 없이 세로를 채웁니다.
- `apad`: 음성이 끝난 뒤 0.3초(`PAD`)를 무음으로 채워 장면 사이에 숨 고를 틈을 줍니다.
- 소스가 없는 장면은 `-f lavfi -i color=...`로 단색 배경을 만듭니다.

## 2) 이어 붙이기

모든 장면 클립의 코덱·해상도·프레임레이트를 똑같이 맞춰 두었기 때문에 재인코딩 없이 바로 이어 붙일 수 있습니다.

```bash
ffmpeg -f concat -safe 0 -i concat.txt -c copy joined.mp4
```

## 3) 자막

장면 문장을 화면에 한 번에 보일 길이(어절 기준 약 14자)로 쪼개고, **글자 수 비율로** 장면 안의 시간을 나눠 ASS 자막 파일을 만듭니다.

```
장면 음성 4.0초, 문장 "매일 아침 마시는 커피, 언제 마시는 게 가장 좋을까요?"
 → "매일 아침 마시는 커피,"  (11자) 0.00 ~ 1.69초
 → "언제 마시는 게 가장"     (10자) 1.69 ~ 3.23초
 → "좋을까요?"              ( 5자) 3.23 ~ 4.00초
```

이 방식은 대체로 맞지만 완벽하지는 않습니다. 단어 단위로 정확하게 맞추려면 Whisper로 음성의 타임스탬프를 뽑는 방식으로 바꾸면 됩니다.

자막 스타일은 `_write_ass`의 `Style:` 한 줄에서 정합니다.

| 항목 | 값 | 비고 |
|---|---|---|
| 폰트 | Malgun Gothic | Windows 기본 한글 폰트. 다른 OS는 설치된 한글 폰트로 바꿉니다 |
| 크기 | 86 | 1080x1920 기준 |
| 외곽선 | 6 | 밝은 배경에서도 읽히도록 |
| 아래 여백(`MarginV`) | 520 | 틱톡 하단의 설명·버튼 UI에 가리지 않도록 크게 잡았습니다 |

::: tip Windows 경로 문제
`ass=C:/...` 처럼 절대 경로를 넣으면 드라이브의 콜론(`:`)이 FFmpeg 필터 문법과 충돌합니다.
그래서 FFmpeg를 작업 폴더에서 실행하고 `ass=subs.ass` 처럼 상대 경로를 씁니다.
:::

## 4) BGM과 최종 인코딩

`assets/bgm.mp3`가 있으면 무한 반복으로 깔고 볼륨을 12%로 줄인 뒤, `amix`로 내레이션과 섞습니다. `duration=first`로 영상 길이에 맞춰 끝납니다.

최종 파일은 H.264(CRF 20) + AAC 192kbps이며, `-movflags +faststart`로 웹에서 내려받는 중에도 바로 재생되게 합니다.

## 검증 결과 (2026-10-26, 데모 모드)

| 항목 | 결과 |
|---|---|
| 해상도 | 1080x1920 |
| 코덱 | H.264 / AAC |
| 길이 | 21.9초 (장면 5개) |
| 음량 | 평균 -21.7dB, 최대 -6.8dB |
| 자막 | 한국어가 깨지지 않고 하단에 표시됨 |
| 처리 시간 | 약 16초 |
