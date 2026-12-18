"""bollywood_romance style: pool, topic/caption, matching, fit, fallback."""
import json
import os
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import bollywood_romance as BR
import edit_styles as ES
import enums as E


class PoolTests(unittest.TestCase):
    def test_pool_loads_and_validates(self):
        films = BR.load_pool()
        self.assertGreaterEqual(len(films), 10)
        for f in films:
            self.assertTrue(f["film"] and f["couple"])
            self.assertTrue(f["hook_lines"] and f["caption_lines"])

    def test_validate_drops_bad_entries(self):
        films, errors = BR.validate_pool({"films": [
            {"film": "X"},  # missing fields
            {"film": "Good Film", "couple": "A and B",
             "dialogue_search": "q", "dialogue_caption": "c",
             "hook_lines": ["h"], "caption_lines": ["c"],
             "hashtags": ["goodfilm"]},
            {"film": "Good Film", "couple": "dup",
             "dialogue_search": "q", "dialogue_caption": "c",
             "hook_lines": ["h"], "caption_lines": ["c"],
             "hashtags": ["dup"]},
        ]})
        self.assertEqual([f["film"] for f in films], ["Good Film"])
        self.assertEqual(len(errors), 2)
        self.assertEqual(BR.validate_pool({})[0], [])


class TopicCaptionTests(unittest.TestCase):
    def test_pick_topic_bollywood(self):
        topic = ES.pick_topic("bollywood_romance", "Jab We Met",
                              random.Random(7))
        self.assertEqual(topic["style"], "bollywood_romance")
        self.assertEqual(topic["film"], "Jab We Met")
        self.assertTrue(all("Jab We Met" in q for q in topic["queries"]))
        self.assertIn("Jab We Met", topic["dialogue_query"])
        self.assertEqual(topic["duration"], BR.DURATION)
        self.assertTrue(15 <= topic["duration"] <= 35)

    def test_topic_override_by_actor_and_unknown_film(self):
        entry = BR.pick_entry("Deepika Padukone", random.Random(1))
        self.assertIn("Deepika Padukone", entry["actors"])
        adhoc = BR.pick_entry("Some New Film", random.Random(1))
        self.assertEqual(adhoc["film"], "Some New Film")

    def test_caption_short_line_emoji_hashtags(self):
        entry = BR.pick_entry("Piku", random.Random(3))
        caption = BR.make_caption(entry, random.Random(3))
        lines = caption.splitlines()
        self.assertLessEqual(len(lines), 2)
        self.assertTrue(any(ord(c) > 0x2500 for c in lines[0]))  # emoji
        self.assertIn("#piku", caption.lower())
        self.assertLessEqual(caption.count("#"), 5)

    def test_overlay_lowercase_and_dialogue_window(self):
        topic = ES.pick_topic("bollywood_romance", "Vivah",
                              random.Random(2))
        dialogue, hook = BR.overlay_lines(topic)
        self.assertEqual(dialogue, dialogue.lower())
        self.assertEqual(hook, hook.lower())
        self.assertEqual(BR.dialogue_window(28), 5.0)
        self.assertEqual(BR.dialogue_window(28, has_dialogue_clip=False), 0.0)
        self.assertLessEqual(BR.dialogue_window(10), 3.5)


class MatchingTests(unittest.TestCase):
    def setUp(self):
        self.entry = BR.pick_entry("Jab We Met", random.Random(1))

    def test_title_must_name_film(self):
        self.assertTrue(BR.title_matches_film(
            self.entry, "Jab We Met Official Trailer | Kareena, Shahid"))
        self.assertTrue(BR.title_matches_film(
            self.entry, "Geet Aditya scene - Jab We Met (2007)"))
        self.assertFalse(BR.title_matches_film(
            self.entry, "Best romantic scenes compilation"))
        self.assertFalse(BR.title_matches_film(
            self.entry, "Yeh Jawaani Hai Deewani trailer"))
        self.assertFalse(BR.title_matches_film(
            self.entry, "Jab We Met remake trailer 2024"))


class StyleResolutionTests(unittest.TestCase):
    def test_style_and_aliases(self):
        self.assertIn("bollywood_romance", ES.STYLES)
        self.assertEqual(E.norm_edit_style("bollywood_romance"),
                         "bollywood_romance")
        self.assertEqual(E.norm_edit_style("bollywood"),
                         "bollywood_romance")
        self.assertEqual(E.norm_edit_style("whynotdeep"),
                         "bollywood_romance")
        self.assertEqual(ES.resolve_style("bollywood_romance"),
                         "bollywood_romance")

    def test_unknown_style_falls_back_never_crashes(self):
        self.assertIn(ES.resolve_style("invented_style_xyz"),
                      ES.STYLES + ("random",))
        topic = ES.pick_topic("invented_style_xyz", "", random.Random(5))
        self.assertIn(topic["style"], ES.STYLES)

    def test_random_rotation_includes_bollywood(self):
        seen = {ES.resolve_style("random", random.Random(s))
                for s in range(200)}
        self.assertIn("bollywood_romance", seen)


class RenderPlanTests(unittest.TestCase):
    def test_segment_filter_warm_small_text_watermark(self):
        topic = ES.pick_topic("bollywood_romance", "Piku",
                              random.Random(4))
        topic = dict(topic, _dialogue_seconds=5.0)
        vf_dialogue = ES._segment_filter(
            "bollywood_romance", topic, 0, 0.0, 1.6, 28)
        vf_montage = ES._segment_filter(
            "bollywood_romance", topic, 9, 14.4, 1.6, 28)
        for vf in (vf_dialogue, vf_montage):
            self.assertIn("colorbalance", vf)          # warm grade
            self.assertIn(BR.WATERMARK.replace("@", "\\@")
                          if False else "joshi____bharat", vf)
            self.assertIn("crop=1080:1920", vf)
        # dialogue caption first, hook line after the dialogue window
        self.assertIn("matha kharab", vf_dialogue)
        self.assertNotIn("matha kharab", vf_montage)

    def test_overlay_text_fits_frame(self):
        for entry in BR.load_pool():
            for line in entry["hook_lines"] + [entry["dialogue_caption"]]:
                size, wrapped = ES.fit_wrapped_text(
                    line.lower(), base=46, max_lines=2)
                for part in wrapped.split("\n"):
                    self.assertLessEqual(
                        ES.measure_text_width(part, size),
                        int(ES.W * 0.92), (entry["film"], line))

    def test_music_pool_has_romantic_tracks(self):
        pool = ES.load_music_pool()
        tracks = pool.get("bollywood_romance") or []
        titles = {t["title"] for t in tracks}
        self.assertTrue({"Janiye", "Khat", "Saawariya", "Arz Kiya Hai",
                         "Pal Pal Dil Ke Paas"} <= titles)
        track = ES.pick_track("bollywood_romance", "", random.Random(1))
        self.assertIn(track, tracks)


if __name__ == "__main__":
    unittest.main()
