# 테스트

## 단위 테스트

```bash
.venv\Scripts\python -m unittest discover tests
```

```
......
----------------------------------------------------------------------
Ran 6 tests in 0.036s

OK
```

[tests/test_footage.py](https://github.com/Hong-coding/shorts-auto/blob/main/tests/test_footage.py)는 ④ 소스 수집의 검색 순서를 검증합니다.
실제 API를 부르지 않고 `requests.get`과 다운로드 함수를 가짜로 바꿔 끼우므로, API 키와 인터넷 없이 돌아갑니다.

| 테스트 | 확인하는 것 |
|---|---|
| `test_pexels_first_and_prefers_1080` | Pexels를 먼저 찾고, 4K 대신 1080x1920 파일을 고른다 |
| `test_pixabay_fallback_prefers_portrait` | Pexels에 없으면 Pixabay에서 찾고, 세로 영상을 우선한다 |
| `test_broadened_keyword_retry_without_llm` | 둘 다 없으면 넓힌 검색어(첫 단어)로 다시 찾는다 |
| `test_color_when_nothing_found` | 끝내 못 찾으면 단색 배경으로 대체한다 |
| `test_no_keys_all_color` | 키가 하나도 없으면 검색 없이 전부 단색 배경이다 |
| `test_same_video_not_reused` | 같은 영상을 두 장면에 쓰지 않는다 |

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
