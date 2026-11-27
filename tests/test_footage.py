"""footage.py 검색 순서 검증 — 실제 API를 부르지 않고 응답을 흉내 낸다.

실행: .venv\\Scripts\\python -m unittest discover tests
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from shorts import footage


class FakeResp:
    def __init__(self, data):
        self._data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self._data


PEXELS_HIT = {"videos": [{
    "id": 1, "url": "https://pexels.example/1", "user": {"name": "A"},
    "video_files": [
        {"width": 1080, "height": 1920, "file_type": "video/mp4", "link": "https://dl/pexels-1080.mp4"},
        {"width": 2160, "height": 3840, "file_type": "video/mp4", "link": "https://dl/pexels-4k.mp4"},
    ]}]}
PIXABAY_HIT = {"hits": [
    {"id": 7, "user": "B", "pageURL": "https://pixabay.example/7",
     "videos": {"medium": {"url": "https://dl/pixabay-landscape.mp4", "width": 1920, "height": 1080}}},
    {"id": 8, "user": "C", "pageURL": "https://pixabay.example/8",
     "videos": {"medium": {"url": "https://dl/pixabay-portrait.mp4", "width": 1080, "height": 1920}}},
]}
EMPTY_PEXELS = {"videos": []}
EMPTY_PIXABAY = {"hits": []}


class FootageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.downloads = []
        patcher = mock.patch.object(footage, "_download",
                                    side_effect=lambda url, out: self.downloads.append(url))
        patcher.start()
        self.addCleanup(patcher.stop)

    def _run(self, responses, env, scenes=None):
        """responses: (url에 포함될 문자열, query) → 응답 데이터"""
        def fake_get(url, headers=None, params=None, timeout=None):
            q = (params or {}).get("query") or (params or {}).get("q")
            site = "pexels" if "pexels" in url else "pixabay"
            return FakeResp(responses.get((site, q), EMPTY_PEXELS if site == "pexels" else EMPTY_PIXABAY))

        scenes = scenes or [{"text": "커피 한 잔", "keyword": "coffee morning"}]
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(footage.requests, "get", side_effect=fake_get):
            return footage.collect(scenes, self.tmp)

    def test_pexels_first_and_prefers_1080(self):
        src = self._run({("pexels", "coffee morning"): PEXELS_HIT},
                        {"PEXELS_API_KEY": "x", "PIXABAY_API_KEY": "y"})
        self.assertIn("path", src[0])
        self.assertEqual(self.downloads, ["https://dl/pexels-1080.mp4"])

    def test_pixabay_fallback_prefers_portrait(self):
        src = self._run({("pixabay", "coffee morning"): PIXABAY_HIT},
                        {"PEXELS_API_KEY": "x", "PIXABAY_API_KEY": "y"})
        self.assertIn("path", src[0])
        self.assertEqual(self.downloads, ["https://dl/pixabay-portrait.mp4"])

    def test_broadened_keyword_retry_without_llm(self):
        # LLM 키가 없으면 첫 단어('coffee')로 넓혀 재검색한다
        src = self._run({("pexels", "coffee"): PEXELS_HIT}, {"PEXELS_API_KEY": "x"})
        self.assertIn("path", src[0])

    def test_color_when_nothing_found(self):
        src = self._run({}, {"PEXELS_API_KEY": "x"})
        self.assertIn("color", src[0])

    def test_no_keys_all_color(self):
        src = self._run({}, {}, scenes=[{"text": "a", "keyword": "b"}] * 3)
        self.assertTrue(all("color" in s for s in src))
        self.assertEqual(self.downloads, [])

    def test_same_video_not_reused(self):
        scenes = [{"text": "a", "keyword": "coffee"}, {"text": "b", "keyword": "coffee"}]
        src = self._run({("pexels", "coffee"): PEXELS_HIT}, {"PEXELS_API_KEY": "x"}, scenes)
        self.assertIn("path", src[0])
        self.assertIn("color", src[1])  # 같은 Pexels 영상 하나뿐이라 두 번째는 단색


if __name__ == "__main__":
    unittest.main()
