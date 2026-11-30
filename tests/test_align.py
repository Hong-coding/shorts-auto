"""align.py 정렬 로직 검증 — Whisper 없이 단어 타임스탬프를 직접 넣어 확인한다.

실행: .venv\\Scripts\\python -m unittest discover tests
"""
import unittest

from shorts import align


def run(chunks, items, adur):
    """items: (단어, 시작, 끝) 목록을 Whisper 결과처럼 넣고 조각별 시각을 받는다."""
    words = [{"word": w, "start": s, "end": e} for w, s, e in items]
    recognized = "".join(align._norm(w["word"]) for w in words)
    return align._map_chunks(chunks, recognized, align._char_timeline(words), adur)


class AlignTest(unittest.TestCase):
    def test_follows_real_speech_not_char_ratio(self):
        # 첫 조각 뒤에 1초 쉼이 있으면, 둘째 조각은 쉼이 끝난 뒤(2.0초)에 시작해야 한다
        times = run(["매일 아침", "커피 한 잔"],
                    [(" 매일", 0.2, 0.6), (" 아침", 0.6, 1.0),
                     (" 커피", 2.0, 2.4), (" 한", 2.4, 2.6), (" 잔", 2.6, 2.8)], adur=3.5)
        self.assertAlmostEqual(times[0][0], 0.2)   # 앞쪽 무음은 건너뛴다
        self.assertAlmostEqual(times[1][0], 2.0)
        self.assertAlmostEqual(times[0][1], 2.0)   # 쉼 동안 첫 자막을 유지해 깜빡임 방지
        self.assertAlmostEqual(times[1][1], 3.1)   # 마지막은 말 끝 + TAIL

    def test_ignores_hallucinated_tail(self):
        # 실제 사례(2026-11-30): 말이 끝난 뒤 Whisper가 영어·중국어를 지어냈다.
        # 지어낸 글자는 대본과 짝이 없으므로 둘째 조각 시작이 밀리면 안 된다
        times = run(["오후 늦게", "어려울 수 있어요."],
                    [(" 오후", 0.1, 0.5), (" 늦게", 0.5, 1.0),
                     (" 어려울", 1.6, 2.1), (" 수", 2.1, 2.2), (" 있어요.", 2.2, 2.8),
                     (" comparable", 2.9, 3.2), (" to a front這麼", 3.2, 3.5)], adur=3.5)
        self.assertAlmostEqual(times[1][0], 1.6)
        self.assertAlmostEqual(times[1][1], 3.1)   # 마지막 실제 글자 끝(2.8) + TAIL

    def test_tolerates_misrecognition(self):
        # "3초"를 "삼 초"로 들어도 나머지 글자로 맞춘다
        times = run(["딱 3초만", "기다리세요"],
                    [(" 딱", 0.0, 0.3), (" 삼", 0.3, 0.6), (" 초만", 0.6, 1.2),
                     (" 기다리세요", 1.3, 2.3)], adur=2.5)
        self.assertAlmostEqual(times[0][0], 0.0)
        self.assertAlmostEqual(times[1][0], 1.3)

    def test_chunk_without_any_match_is_interpolated(self):
        # 가운데 조각을 통째로 잘못 들었으면 앞뒤 조각 사이에 끼워 넣는다
        times = run(["하나 둘", "셋넷", "다섯 여섯"],
                    [(" 하나", 0.0, 0.4), (" 둘", 0.4, 0.6), (" 쌤냇", 0.8, 1.2),
                     (" 다섯", 1.4, 1.8), (" 여섯", 1.8, 2.2)], adur=3.0)
        self.assertLessEqual(times[0][1], times[1][0] + 1e-9)
        self.assertLessEqual(times[1][1], times[2][0] + 1e-9)
        self.assertAlmostEqual(times[2][0], 1.4)

    def test_mostly_wrong_recognition_returns_none(self):
        self.assertIsNone(run(["오늘 날씨 맑음"], [(" hello world", 0.0, 1.0)], adur=2.0))

    def test_last_end_capped_by_audio(self):
        self.assertEqual(run(["안녕"], [(" 안녕", 0.0, 1.9)], adur=2.0)[-1][1], 2.0)

    def test_no_words_returns_none(self):
        self.assertIsNone(run(["무음 장면"], [], adur=3.0))


if __name__ == "__main__":
    unittest.main()
