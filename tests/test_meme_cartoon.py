import json
import os
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import enums as E
import meme_cartoon as MC


class PoolTests(unittest.TestCase):
    def test_pool_loads_and_validates(self):
        pool = MC.load_pool()
        self.assertGreaterEqual(len(pool), 10)
        for s in pool:
            self.assertIn(s["set"], MC.SETS)
            self.assertTrue(2 <= len(s["beats"]) <= 5)
            for b in s["beats"]:
                self.assertIn(b["who"], MC.CAST)
                self.assertIn(b["expr"], MC.EXPRS)
                self.assertIn(b["action"], MC.ACTIONS)
                self.assertIn(b["sfx"], MC.SFX)
                self.assertTrue(any("\u0900" <= c <= "\u097f"
                                    for c in b["line"]),
                                "dialogue must be Devanagari Hindi")

    def test_bad_entries_dropped_never_crash(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "pool.json"
            p.write_text(json.dumps({"scenarios": [
                {"banner": "ok", "set": "invented_set", "beats": [
                    {"who": "alien", "line": "हैलो", "expr": "weird",
                     "action": "fly", "sfx": "nuclear"},
                    {"who": "hero", "line": "हाय"}]},
                {"no_banner": True, "beats": []},
                {"banner": "one beat", "beats": [{"line": "अकेला"}]},
                "garbage",
            ]}))
            pool = MC.load_pool(p)
            self.assertEqual(len(pool), 1)
            self.assertEqual(pool[0]["set"], "living_room")
            self.assertEqual(pool[0]["beats"][0]["who"], "hero")
            self.assertEqual(pool[0]["beats"][0]["expr"], "normal")
            self.assertEqual(pool[0]["beats"][0]["sfx"], "none")

    def test_missing_pool_is_empty(self):
        self.assertEqual(MC.load_pool("/nonexistent/pool.json"), [])
        self.assertIsNone(MC.pick_scenario(pool=[]))

    def test_topic_override_matches(self):
        pool = MC.load_pool()
        s = MC.pick_scenario("exam", random.Random(1), pool)
        self.assertEqual(s["id"], "exam_tutorial")
        s = MC.pick_scenario("totally unknown topic xyz",
                             random.Random(1), pool)
        self.assertIn(s, pool)

    def test_topic_caption_hashtags(self):
        topic = MC.topic_for(MC.load_pool()[0])
        self.assertEqual(topic["style"], "hindi_meme_cartoon")
        self.assertIn("#hindimemes", topic["description"])
        self.assertIn("#animation", topic["description"])
        self.assertTrue(topic["caption"])


class StyleResolutionTests(unittest.TestCase):
    def test_aliases(self):
        for alias in ("hindi_meme_cartoon", "meme", "wag_guy", "wagguy",
                      "hindi-meme", "cartoon meme"):
            self.assertEqual(E.norm_edit_style(alias),
                             "hindi_meme_cartoon", alias)

    def test_unknown_falls_back_random(self):
        self.assertEqual(E.norm_edit_style("invented_style_xyz"), "random")

    def test_in_rotation(self):
        import edit_styles as ES
        self.assertIn("hindi_meme_cartoon", ES.STYLES)
        topic = ES.pick_topic("hindi_meme_cartoon", "cricket",
                              random.Random(2))
        self.assertEqual(topic["style"], "hindi_meme_cartoon")
        self.assertEqual(topic["scenario"]["id"], "cricket_2am")


class RenderTests(unittest.TestCase):
    def test_banner_wrap_fit(self):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (MC.W, MC.H)))
        font, lines = MC.wrap_fit(
            d, "Mummy ne WiFi band kar diya aur main padhai ka bahana "
               "banata reh gaya 💀💀💀", MC.W - 110, start=52)
        for ln in lines:
            self.assertLessEqual(d.textlength(ln, font=font), MC.W - 110)

    def test_frame_size_and_cast(self):
        scenario = MC.load_pool()[0]
        img = MC.render_frame(scenario, 0, 0.5, 0.5)
        self.assertEqual(img.size, (MC.W, MC.H))
        last = MC.render_frame(scenario, len(scenario["beats"]) - 1,
                               0.5, 9.0)
        self.assertEqual(last.size, (MC.W, MC.H))

    def test_sfx_synth(self):
        with tempfile.TemporaryDirectory() as td:
            for kind in ("boom", "scratch", "trombone", "pop", "bell",
                         "slap", "drum", "invented"):
                p = MC.synth_sfx(kind, Path(td) / f"{kind}.wav")
                self.assertGreater(MC._wav_seconds(p), 0.05, kind)

    def test_beat_estimate_bounds(self):
        self.assertGreaterEqual(MC.estimate_beat_seconds("हाय"), 1.7)
        self.assertLessEqual(MC.estimate_beat_seconds("अ" * 500), 4.2)


class MusicPoolTests(unittest.TestCase):
    def test_meme_tracks_in_pool(self):
        pool = json.loads((Path(__file__).resolve().parents[1]
                           / "pipeline" / "music_pool.json").read_text())
        tracks = pool.get("hindi_meme_cartoon", [])
        self.assertGreaterEqual(len(tracks), 3)
        for t in tracks:
            self.assertTrue(t["title"] and t["search"])


if __name__ == "__main__":
    unittest.main()
