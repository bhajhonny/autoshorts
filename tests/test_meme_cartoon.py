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
        self.assertGreaterEqual(len(pool), 24)
        for s in pool:
            self.assertIn(s["set"], MC.SETS)
            self.assertTrue(4 <= len(s["beats"]) <= 6)
            # Shipped pool must pass the strict comedy quality gate.
            self.assertEqual(MC.validate_scenario(s), [], s["id"])
            self.assertTrue(
                12.0 <= MC.estimate_total_seconds(s) <= 20.0, s["id"])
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
                # Declares structure but has no twist/callback: the
                # quality gate drops it instead of rendering boring.
                {"banner": "boring hook", "callback": "nope",
                 "twist": "nothing happens at all", "beats": [
                     {"role": "hook", "who": "hero", "line": "हैलो भाई"},
                     {"role": "punchline", "who": "dost",
                      "line": "ठीक है भाई", "sfx": "boom"}]},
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
                             random.Random(1), pool,
                             env={"MEME_LLM_SCENARIO": "off"})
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

    def test_mixed_script_subtitle_no_tofu(self):
        # Callback tokens (OTP/₹500) inside Devanagari dialogue must
        # be measured/drawn with a Latin-capable font run, not tofu.
        runs = MC._script_runs("OTP गया, ₹500 बचे!")
        self.assertEqual("".join(r for _, r in runs), "OTP गया, ₹500 बचे!")
        self.assertTrue(any(not d and "OTP" in r for d, r in runs))
        self.assertTrue(any(d and "गया" in r for d, r in runs))
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (MC.W, MC.H)))
        font, lines = MC.wrap_fit(d, "OTP गया, बैंक भी डर गया!",
                                  MC.W - 130, start=42, min_size=28,
                                  deva=True)
        for ln in lines:
            self.assertLessEqual(
                MC._text_width(d, ln, font.size, deva=True), MC.W - 130)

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
        self.assertGreaterEqual(MC.estimate_beat_seconds("हाय"), 1.65)
        self.assertLessEqual(MC.estimate_beat_seconds("अ" * 500), 3.2)
        # Reaction beat snaps: always faster than a normal beat.
        self.assertLessEqual(
            MC.estimate_beat_seconds("क्या?!", "reaction"), 1.05)


def _good_scenario(**overrides):
    s = json.loads(json.dumps(MC.load_pool()[0]))
    s.update(overrides)
    return s


class QualityGateTests(unittest.TestCase):
    def test_shipped_pool_all_pass(self):
        for s in MC.load_pool():
            self.assertEqual(MC.validate_scenario(s), [], s["id"])

    def test_missing_twist_rejected(self):
        s = _good_scenario()
        s["beats"] = [b for b in s["beats"] if b["role"] != "twist"]
        self.assertTrue(any("twist" in p
                            for p in MC.validate_scenario(s)))

    def test_missing_reaction_rejected(self):
        s = _good_scenario()
        s["beats"][-2]["role"] = "escalation"
        self.assertTrue(any("reaction" in p
                            for p in MC.validate_scenario(s)))

    def test_no_callback_rejected(self):
        s = _good_scenario(callback="token-not-in-banner")
        self.assertTrue(any("callback" in p
                            for p in MC.validate_scenario(s)))
        s = _good_scenario()
        s["beats"][-1]["line"] = "बस खत्म हो गया सब!"
        self.assertTrue(any("callback" in p
                            for p in MC.validate_scenario(s)))

    def test_too_long_dialogue_rejected(self):
        s = _good_scenario()
        s["beats"][1]["line"] = " ".join(["बहुत"] * 12)
        self.assertTrue(any("too long" in p
                            for p in MC.validate_scenario(s)))

    def test_moral_ending_rejected(self):
        s = _good_scenario()
        s["beats"][-1]["line"] = "WiFi से सीखो, मेहनत करो!"
        self.assertTrue(any("moral" in p
                            for p in MC.validate_scenario(s)))

    def test_garbage_never_raises(self):
        for bad in (None, {}, {"beats": "nope"}, {"banner": 3}):
            self.assertTrue(MC.validate_scenario(bad))


class LlmScenarioTests(unittest.TestCase):
    ENV = {"GEMINI_API_KEY": "test-key", "MEME_LLM_SCENARIO": "auto"}

    def _opener(self, payload):
        def opener(url, body, timeout):
            self.assertIn("generateContent", url)
            self.assertGreater(timeout, 0)
            return {"candidates": [{"content": {"parts": [
                {"text": payload}]}}]}
        return opener

    def _valid_payload(self):
        s = _good_scenario(id="fresh_llm_joke")
        return json.dumps(s, ensure_ascii=False)

    def test_valid_llm_scenario_accepted(self):
        pool = MC.load_pool()
        s = MC.llm_scenario("", pool, env=self.ENV,
                            opener=self._opener(self._valid_payload()))
        self.assertIsNotNone(s)
        self.assertEqual(s["id"], "fresh_llm_joke")
        self.assertEqual(MC.validate_scenario(s), [])

    def test_no_key_falls_back_to_pool(self):
        pool = MC.load_pool()
        self.assertIsNone(MC.llm_scenario("", pool, env={}))
        picked = MC.pick_scenario("", random.Random(3), pool, env={})
        self.assertIn(picked, pool)

    def test_flag_off_never_calls_llm(self):
        def boom(url, body, timeout):
            raise AssertionError("must not be called")
        env = dict(self.ENV, MEME_LLM_SCENARIO="off")
        self.assertIsNone(MC.llm_scenario("", MC.load_pool(), env=env,
                                          opener=boom))

    def test_invalid_llm_output_falls_back(self):
        pool = MC.load_pool()
        for payload in ("not json", "{}", '{"banner": "x"}',
                        self._valid_payload().replace(
                            '"twist"', '"setup"', 1)):
            self.assertIsNone(
                MC.llm_scenario("", pool, env=self.ENV,
                                opener=self._opener(payload)), payload)
        picked = MC.pick_scenario("", random.Random(3), pool,
                                  env={"MEME_LLM_SCENARIO": "off"})
        self.assertIn(picked, pool)

    def test_llm_network_failure_falls_back(self):
        def down(url, body, timeout):
            raise OSError("network down")
        self.assertIsNone(MC.llm_scenario(
            "", MC.load_pool(), env=self.ENV, opener=down))

    def test_llm_invented_enum_rejected(self):
        payload = self._valid_payload().replace(
            '"who": "mummy"', '"who": "alien"', 1)
        self.assertIsNone(MC.llm_scenario(
            "", MC.load_pool(), env=self.ENV,
            opener=self._opener(payload)))


class PacingTests(unittest.TestCase):
    def test_structure_and_sfx_on_twist_and_punchline(self):
        for s in MC.load_pool():
            roles = [b["role"] for b in s["beats"]]
            self.assertEqual(roles[0], "hook", s["id"])
            self.assertEqual(roles[-1], "punchline", s["id"])
            self.assertEqual(roles[-2], "reaction", s["id"])
            self.assertIn("twist", roles, s["id"])
            twist = s["beats"][roles.index("twist")]
            self.assertNotEqual(twist["sfx"], "none", s["id"])
            self.assertIn(s["beats"][-1]["sfx"],
                          ("boom", "trombone", "slap"), s["id"])

    def test_legacy_scenario_still_renders_frame(self):
        legacy = {"id": "old", "set": "bedroom", "banner": "old hook",
                  "caption": "old", "beats": [
                      {"who": "hero", "line": "हैलो", "expr": "grin",
                       "action": "jump", "sfx": "pop"},
                      {"who": "mummy", "line": "सो जा", "expr": "angry",
                       "action": "point", "sfx": "boom"}]}
        img = MC.render_frame(legacy, 1, 0.5, 3.0)
        self.assertEqual(img.size, (MC.W, MC.H))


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
