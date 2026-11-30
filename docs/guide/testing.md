# 테스트

## 단위 테스트

```bash
.venv\Scripts\python -m unittest discover tests
```

```
.....................
----------------------------------------------------------------------
Ran 21 tests in 0.069s

OK
```

[tests/test_footage.py](https://github.com/Hong-coding/shorts-auto/blob/main/tests/test_footage.py)는 ④ 소스 수집의 검색 순서를 검증합니다.
실제 API를 부르지 않고 `requests.get`과 다운로드 함수를 가짜로 바꿔 끼우므로, API 키와 인터넷 없이 돌아갑니다.

| 테스트 | 확인하는 것 |
|---|---|
| `test_pexels_first_and_prefers_1080` | Pexels를 먼저 찾고, 4K 대신 1080x1920 파일을 고른다 |
| `test_pixabay_fallback_prefers_portrait` | Pexels에 없으면 Pixabay에서 찾고, 세로 영상을 우선한다 |
| `test_broadened_keyword_retry_without_llm` | 둘 다 없으면 넓힌 검색어(첫 단어)로 다시 찾는다 |
| `test_color_when_nothing_found` | 끝내 못 찾으면 기본 배경으로 대체한다 |
| `test_no_keys_all_color` | 키가 하나도 없으면 검색 없이 전부 기본 배경이다 |
| `test_same_video_not_reused` | 같은 영상을 두 장면에 쓰지 않는다 |

[tests/test_align.py](https://github.com/Hong-coding/shorts-auto/blob/main/tests/test_align.py)는 Whisper 자막 정렬 로직을 검증합니다.
Whisper를 실제로 돌리지 않고 단어 타임스탬프를 직접 넣으므로 빠르고, Whisper 설치 없이도 돌아갑니다.

| 테스트 | 확인하는 것 |
|---|---|
| `test_follows_real_speech_not_char_ratio` | 말 사이 쉼을 반영하고, 앞쪽 무음은 건너뛰며, 쉼 동안 자막이 깜빡이지 않는다 |
| `test_ignores_hallucinated_tail` | Whisper가 지어낸 말 때문에 조각 시각이 밀리지 않는다 (실제 사례) |
| `test_tolerates_misrecognition` | "3초"를 "삼 초"로 들어도 나머지 글자로 맞춘다 |
| `test_chunk_without_any_match_is_interpolated` | 통째로 잘못 들은 조각은 앞뒤 사이에 끼워 넣는다 |
| `test_mostly_wrong_recognition_returns_none` | 대본과 거의 안 맞으면 글자 수 비율로 넘긴다 |
| `test_last_end_capped_by_audio` | 마지막 자막이 음성 길이를 넘지 않는다 |
| `test_no_words_returns_none` | 인식된 말이 없으면 글자 수 비율로 넘긴다 |

[tests/test_editor.py](https://github.com/Hong-coding/shorts-auto/blob/main/tests/test_editor.py)는 장면 전환과 움직임 계산을 검증합니다. FFmpeg를 실행하지 않고 만들어지는 필터 문자열과 시각만 확인합니다.

| 테스트 | 확인하는 것 |
|---|---|
| `test_scene_starts_overlap_by_transition` | 장면 시작 시각이 전환 길이만큼 당겨진다 |
| `test_scene_starts_without_transition` | 전환이 없으면 장면 길이를 그대로 더한다 |
| `test_transition_shorter_than_pad` | 전환이 장면 끝 무음(PAD)보다 짧다 |
| `test_join_graph_xfade_offsets_and_audio_trim` | xfade 오프셋과 오디오 자르기 길이가 맞다 |
| `test_join_graph_total_audio_matches_video` | 오디오 전체 길이가 영상 전체 길이와 같다 |
| `test_join_graph_none_uses_concat` | `--transition none`이면 xfade 없이 이어 붙인다 |
| `test_kenburns_motions` | 네 가지 움직임 식이 맞고, 식 안에 쉼표가 없다 |
| `test_frames_rounding` | 장면 길이를 프레임 단위로 반올림한다 |

## 전체 흐름 확인 (데모 모드)

```bash
.venv\Scripts\python -m shorts "테스트" --demo
```

결과 영상의 형식은 ffprobe로 확인합니다.

```bash
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,duration -of compact final.mp4
```

```
stream|codec_name=h264|codec_type=video|width=1080|height=1920|duration=21.900000
stream|codec_name=aac|codec_type=audio|duration=21.938005
```

## 아직 실제로 확인하지 못한 것

API 키가 없는 상태에서 만들었기 때문에, 아래 경로는 실제 호출로 검증하지 않았습니다. 키를 넣고 처음 실행할 때 로그를 확인하십시오.

- OpenAI·Anthropic 대본 생성과 검색어 넓히기
- Pexels·Pixabay 실제 검색과 다운로드 (응답 형식은 테스트에서 흉내만 냄)
