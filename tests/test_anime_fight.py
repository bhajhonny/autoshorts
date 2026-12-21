import os
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
import anime_fight as AF
import enums as E
import stock_clips as SC


class AnimeFightTest(unittest.TestCase):
    def test_style_enum_and_aliases(self):
        self.assertEqual(E.norm_edit_style("anime_fight_vs"),
                         "anime_fight_vs")
        self.assertEqual(E.norm_edit_style("versus"), "anime_fight_vs")
        self.assertEqual(E.norm_edit_style("sorcerer_vs_ninja"),
                         "anime_fight_vs")

    def test_topic_original_no_copyrighted_names(self):
        topic = AF.topic_for("", random.Random(3))
        self.assertEqual(topic["duration"], 45.0)
        self.assertIn("WHO WINS", topic["title"].upper())
        blob = (topic["title"] + topic["description"]).lower()
        for banned in ("gojo", "naruto", "jujutsu", "hokage", "rasengan"):
            self.assertNotIn(banned, blob)

    def test_beats_cover_45s_with_hook_and_verdict(self):
        self.assertEqual(AF.BEATS[0][0], 0.0)
        self.assertEqual(AF.BEATS[-1][1], 45.0)
        for (_, end, _, _), (start, _, _, _) in zip(AF.BEATS, AF.BEATS[1:]):
            self.assertEqual(end, start)
        self.assertEqual(AF.beat_at(1)[1], "faceoff")
        self.assertIn("WHO WINS", AF.beat_at(43)[0])

    def test_impacts_on_beat_grid(self):
        for hit in AF.impact_times():
            self.assertAlmostEqual(hit / AF.BEAT, round(hit / AF.BEAT),
                                   places=2)

    def test_stock_queries_generic(self):
        ladder = SC.query_ladder("anime_fight_vs")
        self.assertIn("anime city night", ladder)
        blob = " ".join(ladder).lower()
        for banned in ("gojo", "naruto", "jujutsu"):
            self.assertNotIn(banned, blob)

    def test_frame_renders(self):
        img = AF.render_frame(12.5, AF.topic_for())
        self.assertEqual(img.size, (AF.W, AF.H))


if __name__ == "__main__":
    unittest.main()
