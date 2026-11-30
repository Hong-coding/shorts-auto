# ④ 소스 수집 (footage)

소스: [shorts/footage.py](https://github.com/Hong-coding/shorts-auto/blob/main/shorts/footage.py)

## 하는 일

장면마다 `keyword`로 스톡 영상을 검색해 `src_00.mp4` … 로 내려받습니다. "필요한 영상을 프로그램이 알아서 받아 넣는" 부분입니다.

## 검색 순서

앞에서 찾으면 거기서 멈춥니다.

```
1) Pexels   — keyword 그대로 (세로 영상만)
2) Pixabay  — keyword 그대로 (세로 우선, 없으면 가로)
3) 검색어 넓히기 → Pexels → Pixabay 재검색
4) 기본 배경 (그라데이션, `--no-motion`이면 단색)
```

검색어 넓히기는 [planner의 broaden_keyword](/pipeline/planner#검색어-넓히기-broaden-keyword)를 씁니다.
넓힌 검색어가 원래 검색어와 같으면 재검색은 건너뜁니다.

## 사이트별 처리

| 항목 | Pexels | Pixabay |
|---|---|---|
| API | `GET https://api.pexels.com/videos/search` | `GET https://pixabay.com/api/videos/` |
| 인증 | `Authorization` 헤더 | `key` 쿼리 파라미터 |
| 세로 영상 | `orientation=portrait` 필터 지원 | 필터가 없어 결과 중 세로를 우선 선택 |
| 해상도 선택 | 세로 mp4 중 높이가 1920에 가장 가까운 파일 (4K 회피) | `medium`(보통 1080p) → `large` → `small` 순서 |

Pixabay에서 가로 영상만 찾은 경우에도 ⑤ 편집에서 가운데를 잘라 세로로 맞추므로 그대로 쓸 수 있습니다.

## 같은 영상 반복 방지

이미 쓴 영상은 `pexels:123`, `pixabay:456` 같은 ID로 기억해 다음 장면에서 건너뜁니다.
비슷한 검색어가 이어지면 같은 영상이 반복되는 문제를 막기 위해서입니다.

## 출처 기록

사용한 영상의 작성자와 원본 주소를 `credits.txt`에 남깁니다.

```
장면 1: Pexels / 작성자 이름 — https://www.pexels.com/video/...
장면 2: Pixabay / 작성자 이름 — https://pixabay.com/videos/...
```

두 사이트 모두 출처 표기가 의무는 아니지만 권장하고 있습니다. 게시글 본문에 넣을지는 채널 운영 방침에 따라 정하면 됩니다.

## 실패에 강하게

- 한쪽 API에서 오류가 나도 로그만 남기고 다음 사이트로 넘어갑니다.
- 다운로드에 실패하면 그 장면만 기본 배경으로 바꿉니다.
- 키가 하나도 없으면 검색을 시도하지 않고 바로 기본 배경으로 만듭니다.

## 다른 소스로 바꾸려면

AI 생성 영상(Runway, Kling 등)이나 유료 스톡(Shutterstock 등)을 쓰려면 `_search_pexels`와 같은 모양의 함수를 하나 추가하고 `_find`의 목록에 넣으면 됩니다.
함수는 `{id, url, credit}`을 돌려주거나, 못 찾으면 `None`을 돌려주면 됩니다.

::: danger 남의 영상은 쓰지 않습니다
yt-dlp 같은 도구로 유튜브·틱톡 영상을 받는 것은 기술적으로 가능합니다.
하지만 저작권 침해와 플랫폼 약관 위반 소지가 크고, 재업로드로 감지되면 노출 제한이나 계정 제재를 받을 수 있어 이 프로젝트에서는 다루지 않습니다.
:::
