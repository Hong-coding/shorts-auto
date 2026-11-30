"""④ 소스 수집: 장면 keyword로 스톡 영상을 찾아 내려받는다.

검색 순서 (앞에서 찾으면 멈춤):
  1) Pexels  — keyword 그대로
  2) Pixabay — keyword 그대로
  3) LLM에게 더 일반적인 검색어를 받아 Pexels → Pixabay 재검색
  4) 기본 배경

Pexels·Pixabay 모두 무료 API 키로 상업적 이용이 가능한 영상을 제공한다(라이선스 원문 확인 권장).
"""
import os
from pathlib import Path

import requests

from . import planner
from .util import log

# 키가 없거나 끝내 못 찾았을 때 장면마다 돌려 쓸 배경색
FALLBACK_COLORS = ["0x1e3a5f", "0x3d2c5e", "0x1f4d3a", "0x5e2c2c", "0x4a4a1f", "0x2c4a5e"]


def _search_pexels(query: str, used: set) -> dict | None:
    """세로 영상 중 아직 안 쓴 것을 찾아 {id, url, credit}을 돌려준다."""
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return None
    resp = requests.get(
        "https://api.pexels.com/videos/search",
        headers={"Authorization": key},
        params={"query": query, "orientation": "portrait", "per_page": 10},
        timeout=30,
    )
    resp.raise_for_status()
    for video in resp.json().get("videos", []):
        vid = f"pexels:{video['id']}"
        # 세로(높이>너비) mp4 중 1920에 가장 가까운 해상도. 너무 큰 4K는 피한다
        files = [f for f in video.get("video_files", [])
                 if f.get("height") and f.get("width") and f["height"] > f["width"]
                 and f.get("file_type") == "video/mp4"]
        if vid in used or not files:
            continue
        best = min(files, key=lambda f: abs(f["height"] - 1920))
        return {"id": vid, "url": best["link"],
                "credit": f"Pexels / {video['user']['name']} — {video['url']}"}
    return None


def _search_pixabay(query: str, used: set) -> dict | None:
    """Pixabay 영상 API는 방향 필터가 없어서 세로 영상을 우선하고, 없으면 가로 영상을 쓴다.
    가로 영상은 editor.py에서 가운데를 잘라 세로로 맞춘다."""
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        return None
    resp = requests.get(
        "https://pixabay.com/api/videos/",
        params={"key": key, "q": query, "per_page": 20, "safesearch": "true"},
        timeout=30,
    )
    resp.raise_for_status()
    candidates = []
    for hit in resp.json().get("hits", []):
        vid = f"pixabay:{hit['id']}"
        if vid in used:
            continue
        # large는 4K일 때가 있어 medium(보통 1080p)을 먼저 본다
        for size in ("medium", "large", "small"):
            f = hit.get("videos", {}).get(size) or {}
            if f.get("url") and f.get("width"):
                candidates.append((f["height"] > f["width"], vid, f["url"],
                                   f"Pixabay / {hit.get('user', '')} — {hit.get('pageURL', '')}"))
                break
    if not candidates:
        return None
    candidates.sort(key=lambda c: not c[0])  # 세로 영상(True)을 앞으로
    _, vid, url, credit = candidates[0]
    return {"id": vid, "url": url, "credit": credit}


def _find(query: str, used: set) -> dict | None:
    for search in (_search_pexels, _search_pixabay):
        try:
            found = search(query, used)
        except Exception as e:  # 한쪽 API 장애가 전체를 멈추지 않도록
            log("소스", f"{search.__name__[8:]} 검색 오류: {e}")
            found = None
        if found:
            return found
    return None


def _download(url: str, out: Path) -> None:
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(out, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)


def collect(scenes: list[dict], workdir: Path) -> list[dict]:
    """장면마다 {'path': Path} 또는 {'color': '0x..'} 를 돌려준다."""
    if not (os.environ.get("PEXELS_API_KEY") or os.environ.get("PIXABAY_API_KEY")):
        log("소스", "PEXELS_API_KEY·PIXABAY_API_KEY가 없어 모든 장면을 기본 배경(그라데이션)으로 만듭니다.")
        return [{"color": FALLBACK_COLORS[i % len(FALLBACK_COLORS)]} for i in range(len(scenes))]

    sources, used, credits = [], set(), []
    for i, scene in enumerate(scenes):
        keyword = scene["keyword"]
        found = _find(keyword, used)
        if not found:
            # 구체적인 검색어일수록 결과가 없기 쉬워서, 더 넓은 검색어로 한 번 더 찾는다
            broader = planner.broaden_keyword(scene["text"], keyword)
            if broader.lower() != keyword.lower():
                log("소스", f"장면 {i + 1} '{keyword}' 결과 없음 → '{broader}'로 재검색")
                found = _find(broader, used)

        if not found:
            log("소스", f"장면 {i + 1} 끝내 못 찾음 → 기본 배경")
            sources.append({"color": FALLBACK_COLORS[i % len(FALLBACK_COLORS)]})
            continue
        try:
            out = workdir / f"src_{i:02d}.mp4"
            _download(found["url"], out)
        except Exception as e:
            log("소스", f"장면 {i + 1} 다운로드 실패 → 기본 배경 ({e})")
            sources.append({"color": FALLBACK_COLORS[i % len(FALLBACK_COLORS)]})
            continue
        used.add(found["id"])
        credits.append(f"장면 {i + 1}: {found['credit']}")
        sources.append({"path": out})
        log("소스", f"장면 {i + 1} 다운로드 완료 ({found['id'].split(':')[0]})")

    if credits:
        # 두 사이트 모두 출처 표기가 의무는 아니지만 권장 사항이라 기록해 둔다
        (workdir / "credits.txt").write_text("\n".join(credits), encoding="utf-8")
    return sources
