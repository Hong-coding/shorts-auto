"""editor.py 장면 전환·움직임 계산 검증 — FFmpeg를 실행하지 않고 만들어지는 값만 확인한다.

실행: .venv\\Scripts\\python -m unittest discover tests
"""
import unittest

from shorts import editor


class EditorTest(unittest.TestCase):
    def test_scene_starts_overlap_by_transition(self):
        # 장면 길이 3초·4초·2초, 전환 0.25초 → 두 번째 장면은 2.75초에, 세 번째는 6.5초에 시작
        self.assertEqual(editor.scene_starts([3.0, 4.0, 2.0], 0.25), [0.0, 2.75, 6.5])

    def test_scene_starts_without_transition(self):
        self.assertEqual(editor.scene_starts([3.0, 4.0], 0.0), [0.0, 3.0])

    def test_transition_shorter_than_pad(self):
        # 전환이 PAD(장면 끝 무음)보다 길면 다음 장면의 말이 전환 도중에 시작된다
        self.assertLess(editor.TRANSITION_SEC, editor.PAD)

    def test_join_graph_xfade_offsets_and_audio_trim(self):
        graph = ";".join(editor._join_graph(3, [3.0, 4.0, 2.0], "fade", 0.25))
        self.assertIn("[0:v][1:v]xfade=transition=fade:duration=0.25:offset=2.750[x1]", graph)
        self.assertIn("[x1][2:v]xfade=transition=fade:duration=0.25:offset=6.500[vj]", graph)
        # 앞 두 장면의 오디오는 겹치는 0.25초(무음)를 잘라 내고, 마지막 장면은 그대로 둔다
        self.assertIn("[0:a]atrim=0:2.750", graph)
        self.assertIn("[1:a]atrim=0:3.750", graph)
        self.assertIn("[2:a]atrim=0:2.000", graph)
        self.assertIn("[a0][a1][a2]concat=n=3:v=0:a=1[aj]", graph)

    def test_join_graph_total_audio_matches_video(self):
        # 영상 길이 = 장면 합 - 전환 수 × 전환 길이. 오디오도 같은 길이가 되어야 싱크가 맞는다
        durs, t = [3.0, 4.0, 2.0], 0.25
        audio = sum(d - (t if i < len(durs) - 1 else 0) for i, d in enumerate(durs))
        video = editor.scene_starts(durs, t)[-1] + durs[-1]
        self.assertAlmostEqual(audio, video)

    def test_join_graph_none_uses_concat(self):
        graph = ";".join(editor._join_graph(2, [3.0, 4.0], "none", 0.0))
        self.assertIn("[0:v][1:v]concat=n=2:v=1:a=0[vj]", graph)
        self.assertNotIn("xfade", graph)
        self.assertIn("[0:a]atrim=0:3.000", graph)

    def test_kenburns_motions(self):
        zin = editor._kenburns("zoom_in", 91)
        self.assertIn("z='1+0.1*on/90'", zin)
        self.assertIn("d=1", zin)                  # 영상 소스에 쓰려면 d=1이어야 한다
        self.assertIn("z='1+0.1*(1-on/90)'", editor._kenburns("zoom_out", 91))
        self.assertIn("y='(ih-ih/zoom)*(1-on/90)'", editor._kenburns("pan_up", 91))
        self.assertIn("y='(ih-ih/zoom)*on/90'", editor._kenburns("pan_down", 91))
        # 필터 사슬 구분자인 쉼표가 식 안에 있으면 FFmpeg가 잘못 해석한다
        for m in editor.MOTIONS:
            self.assertNotIn(",", editor._kenburns(m, 91))

    def test_frames_rounding(self):
        self.assertEqual(editor._frames(4.84), 145)
        self.assertEqual(editor._frames(0.0), 1)


if __name__ == "__main__":
    unittest.main()
