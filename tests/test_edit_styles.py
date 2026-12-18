import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
import edit_styles as es


class TestTopics(unittest.TestCase):
    def test_each_style_topic(self):
        for style in es.STYLES:
            t = es.pick_topic(style, rng=random.Random(7))
            self.assertEqual(t["style"], style)
            self.assertTrue(t["title"] and len(t["title"]) <= 100)
            self.assertTrue(t["queries"])
            self.assertTrue(t["description"] and t["tags"])

    def test_topic_override(self):
        t = es.pick_topic("positive_villain", "Thanos")
        self.assertIn("Thanos", t["title"])
        t = es.pick_topic("marvel_beatsync", "Iron Man")
        self.assertEqual(t["name"], "Iron Man")
        t = es.pick_topic("anime_ranking", "My Hook")
        self.assertEqual(t["hook"], "My Hook")

    def test_resolve_style(self):
        self.assertIn(es.resolve_style("random", random.Random(1)), es.STYLES)
        self.assertEqual(es.resolve_style("anime_ranking"), "anime_ranking")
        with self.assertRaises(ValueError):
            es.resolve_style("nope")


class TestTiming(unittest.TestCase):
    def test_segment_plan_covers_total(self):
        plan = es.segment_plan(22, 0.75)
        self.assertAlmostEqual(sum(l for _, l in plan), 22, places=2)
        self.assertEqual(plan[0][0], 0.0)
        for (s1, l1), (s2, _) in zip(plan, plan[1:]):
            self.assertAlmostEqual(s1 + l1, s2, places=2)

    def test_spread_offsets(self):
        offs = es.spread_offsets(120, 5, 2.0)
        self.assertEqual(len(offs), 5)
        self.assertTrue(all(0 <= o <= 118 for o in offs))
        self.assertEqual(offs, sorted(offs))
        self.assertEqual(es.spread_offsets(1.0, 3, 2.0), [0.0, 0.0, 0.0])


class TestText(unittest.TestCase):
    def test_escape_drawtext(self):
        self.assertEqual(es.escape_drawtext("a:b'c%d\\e"), r"a\:b\'c\%d\\e")
        self.assertNotIn("\n", es.escape_drawtext("a\nb"))

    def test_wrap(self):
        out = es.wrap_text("one two three four five six", width=10)
        self.assertTrue(all(len(l) <= 12 for l in out.splitlines()))

    def test_segment_filters(self):
        for style in es.STYLES:
            topic = es.pick_topic(style, rng=random.Random(3))
            vf = es._segment_filter(style, topic, 0, 0.0, 2.0, 30)
            self.assertIn("1080", vf)
            self.assertIn("drawtext", vf)


if __name__ == "__main__":
    unittest.main()
