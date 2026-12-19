import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
import edit_styles as es
import enums as E
import stock_clips as sc
import taarak_mehta as TM


class TestTaarakPool(unittest.TestCase):
    def test_pool_valid_and_original(self):
        pool = TM.load_pool()
        self.assertGreaterEqual(len(pool), 6)
        ids = [e["id"] for e in pool]
        self.assertIn("bapuji_don", ids)      # vRKx1DmdePw don reveal
        self.assertIn("jetha_dimag", ids)     # U6N8k-femwM jugaad
        self.assertIn("society_meeting", ids)  # u9KOQzPyM1I society
        for e in pool:
            self.assertGreaterEqual(len(e["meme_captions"]), 3)
            # Stock queries never name the show/cast.
            for q in e["stock_queries"]:
                self.assertFalse(
                    TM._BANNED_QUERY_TOKENS & set(TM._tokens(q)), q)

    def test_validate_rejects_show_named_stock_query(self):
        bad = {"scenarios": [{
            "id": "x", "character_label": "X", "hook": "h",
            "dialogue_hook": "d", "meme_captions": ["a", "b", "c"],
            "punchline": "p", "stock_queries": ["jethalal scene"],
            "caption_lines": ["c"], "hashtags": ["tmkoc"]}]}
        scenarios, errors = TM.validate_pool(bad)
        self.assertEqual(scenarios, [])
        self.assertTrue(errors)

    def test_pick_override_and_unknown(self):
        e = TM.pick_entry("bapuji_don", random.Random(1))
        self.assertEqual(e["id"], "bapuji_don")
        e = TM.pick_entry("jetha dimag", random.Random(1))
        self.assertEqual(e["id"], "jetha_dimag")
        # Unknown override never invents a show search; random original.
        e = TM.pick_entry("some unknown film", random.Random(1))
        self.assertIn(e["id"], [x["id"] for x in TM.load_pool()])


class TestTaarakTopic(unittest.TestCase):
    def test_topic_shape_and_disclaimer(self):
        t = es.pick_topic("taarak_mehta", "bapuji_don", random.Random(7))
        self.assertEqual(t["style"], "taarak_mehta")
        self.assertEqual(t["character_label"], "Bapuji - Don Mode")
        self.assertTrue(t["dialogue_hook"] and t["punchline"])
        self.assertTrue(t["queries"])  # generic stock queries
        self.assertIn("no show clips or audio", t["caption"])
        self.assertIn("Pixabay", t["description"])
        self.assertLessEqual(len(t["title"]), 100)

    def test_aliases(self):
        for alias in ("taarak", "tmkoc", "Taarak-Mehta", "jethalal",
                      "gokuldham", "society comedy"):
            self.assertEqual(E.norm_edit_style(alias), "taarak_mehta",
                             alias)
        self.assertIn("taarak_mehta", es.STYLES)
        self.assertIn("taarak_mehta", es.STOCK_STYLES)

    def test_overlay_progression(self):
        t = es.pick_topic("taarak_mehta", "bapuji_don", random.Random(7))
        hook, label, cap, punch = TM.overlay_for(t, 0.0, TM.DURATION)
        self.assertEqual(hook, t["dialogue_hook"])
        self.assertEqual(label, t["character_label"])
        self.assertFalse(punch)
        _, _, cap_mid, _ = TM.overlay_for(t, TM.DURATION * 0.5,
                                          TM.DURATION)
        self.assertIn(cap_mid, t["meme_captions"])
        _, _, cap_end, punch = TM.overlay_for(t, TM.DURATION - 1,
                                              TM.DURATION)
        self.assertTrue(punch)
        self.assertEqual(cap_end, t["punchline"])

    def test_segment_filter_has_hook_label_caption(self):
        t = es.pick_topic("taarak_mehta", "jetha_dimag", random.Random(3))
        vf = es._segment_filter("taarak_mehta", t, 0, 0.0, 1.2,
                                TM.DURATION)
        self.assertIn("1080", vf)
        self.assertGreaterEqual(vf.count("drawtext="), 3)

    def test_stock_ladder_generic(self):
        ladder = sc.query_ladder("taarak_mehta")
        self.assertIn("apartment building india", ladder)
        for q in ladder:
            self.assertFalse(
                TM._BANNED_QUERY_TOKENS & set(TM._tokens(q)), q)

    def test_music_pool_entry(self):
        pool = es.load_music_pool()
        self.assertTrue(pool.get("taarak_mehta"))
        for track in pool["taarak_mehta"]:
            self.assertTrue(track["title"] and track["search"])

    def test_stock_note_wording(self):
        t = es.pick_topic("taarak_mehta", "bapuji_don", random.Random(7))
        noted = es.apply_stock_note(t, ["Pixabay user x"])
        self.assertIn("no show clips", noted["description"])
        self.assertNotIn("YouTube clips unavailable",
                         noted["description"])


if __name__ == "__main__":
    unittest.main()
