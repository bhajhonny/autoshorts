"""LLM-invented enum values must fall back, never crash (run #84 regression).

Run #84 died with KeyError: 'storm_h' at amb_level[b["amb"]] in
engine/story.py because validate() never checked amb/music/sfx and the
LLM invented a value.  Every enum site audited gets an invented-value
case here, in Python and in the JS mirror (engine/enums.js).
"""
import json
import os
import random
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
sys.path.insert(0, ROOT)
import enums as E  # noqa: E402


class TestAmbMusicSfxVoice(unittest.TestCase):
    def test_amb_storm_h_regression(self):
        # The exact run #84 crash value, plus case/whitespace variants.
        self.assertEqual(E.norm_amb("storm_h"), "storm")
        self.assertEqual(E.norm_amb(" Storm-H "), "storm")
        self.assertEqual(E.norm_amb("heavy rain"), "rain_h")
        self.assertEqual(E.norm_amb("drizzle"), "rain_l")
        self.assertEqual(E.norm_amb("monsoon_deluxe"), "none")
        self.assertEqual(E.norm_amb(None), "none")
        self.assertEqual(E.norm_amb(42), "none")
        amb_level = {"none": 0.0, "rain_l": 0.10, "rain_h": 0.22,
                     "storm": 0.30}
        for invented in ("storm_h", "RAIN_XL", "", None, ["storm"]):
            self.assertIn(E.norm_amb(invented), amb_level)

    def test_music(self):
        self.assertEqual(E.norm_music("HEROIC"), "epic")
        self.assertEqual(E.norm_music(" sad piano "), "sunny")  # unknown
        self.assertEqual(E.norm_music("sad"), "lull")
        self.assertEqual(E.norm_music("horror"), "tense")
        self.assertEqual(E.norm_music("silence"), "none")
        self.assertEqual(E.norm_music(None), "sunny")
        self.assertEqual(E.norm_music({"mood": "epic"}), "sunny")

    def test_sfx(self):
        self.assertEqual(E.norm_sfx("explosion"), "boom")
        self.assertEqual(E.norm_sfx("Umbrella Open"), "umb_open")
        self.assertEqual(E.norm_sfx("laser_zap"), None)
        self.assertEqual(
            E.norm_sfx_list([[0, "explosion"], [1.5, "laser"], "bell",
                             ["soon", "thunder"], [2], None, {"kind": "pop"}]),
            [[0.0, "boom"], [0.0, "chime"], [0.0, "thunder"],
             [0.0, "cloudpop"]])
        self.assertEqual(E.norm_sfx_list("boom"), [])
        self.assertEqual(E.norm_sfx_list(None), [])

    def test_voice(self):
        self.assertEqual(E.norm_voice("Narrator"), "n")
        self.assertEqual(E.norm_voice(" mom "), "m")
        self.assertEqual(E.norm_voice("teacher"), "t")
        self.assertEqual(E.norm_voice("robot"), "n")
        self.assertEqual(E.norm_voice(None), "n")


class TestVisualEnums(unittest.TestCase):
    def test_mood(self):
        self.assertEqual(E.norm_mood("Stormy"), "storm")
        self.assertEqual(E.norm_mood("rain-night"), "rainnight")
        self.assertEqual(E.norm_mood("sunset"), "dusk")
        self.assertEqual(E.norm_mood("golden"), None)
        self.assertEqual(E.norm_mood(None), None)

    def test_set(self):
        self.assertEqual(E.norm_set("Classroom", "3d"), "class")
        self.assertEqual(E.norm_set("bedroom", "3d"), "bed")
        self.assertEqual(E.norm_set("volcano", "3d"), "square")
        self.assertEqual(E.norm_set("dukaan", "2d"), "shop")
        self.assertEqual(E.norm_set("square", "2d"), "market")
        self.assertEqual(E.norm_set("moon", "2d"), "park")
        self.assertEqual(E.norm_set(None, "3d"), "square")

    def test_cam(self):
        self.assertEqual(E.norm_cam("close_up_a"), "cuA")
        self.assertEqual(E.norm_cam(" CUA "), "cuA")
        self.assertEqual(E.norm_cam("two-shot"), "two")
        self.assertEqual(E.norm_cam("drone_orbit"), "wide")
        self.assertEqual(E.norm_cam("medium_b", "2d"), "medB")
        self.assertEqual(E.norm_cam(None, "2d"), "wide")

    def test_pose_expr(self):
        self.assertEqual(E.norm_pose("arms up", "3d"), "up")
        self.assertEqual(E.norm_pose("backflip", "3d"), None)
        self.assertEqual(E.norm_pose("hands-on-hips", "2d"), "hips")
        self.assertEqual(E.norm_pose("lie", "2d"), None)
        self.assertEqual(E.norm_expr("Surprised"), "shock")
        self.assertEqual(E.norm_expr("in love"), "love")
        self.assertEqual(E.norm_expr("meh"), None)
        self.assertEqual(E.norm_expr(None, "neutral"), "neutral")

    def test_tell_prop_ambient_who(self):
        self.assertEqual(E.norm_tell_kind("heart"), "hearts")
        self.assertEqual(E.norm_tell_kind("fireworks"), None)
        self.assertEqual(E.norm_tell_kind("fireworks", "rain"), "rain")
        self.assertEqual(E.norm_prop_kind("mobile"), "phone")
        self.assertEqual(E.norm_prop_kind("spaceship"), None)
        self.assertEqual(E.norm_ambient("glitter"), "sparkles")
        self.assertEqual(E.norm_ambient("lava"), None)
        self.assertEqual(E.norm_who("mom"), "B")
        self.assertEqual(E.norm_who("crowd"), "extras")
        self.assertEqual(E.norm_who("villain"), "A")
        self.assertEqual(E.norm_speak(" b "), "B")
        self.assertEqual(E.norm_speak("narrator"), "A")
        self.assertEqual(E.norm_speak("Z"), None)
        self.assertEqual(E.norm_where("floor"), "ground")
        self.assertEqual(E.norm_where("sky"), "hand")

    def test_character_style_lang(self):
        self.assertEqual(E.norm_hair("Mohawk", "3d"), "spiky")
        self.assertEqual(E.norm_hair("turban", "3d"), None)
        self.assertEqual(E.norm_hair("pagdi", "2d"), "turban")
        self.assertEqual(E.norm_outfit("sari"), "saree")
        self.assertEqual(E.norm_outfit("spacesuit"), None)
        self.assertEqual(E.norm_char_style("Golu Bhaiyaa"), "golu")
        self.assertEqual(E.norm_char_style("roblox"), None)
        self.assertEqual(E.norm_lang("Hindi"), "hi")
        self.assertEqual(E.norm_lang("klingon"), "en")
        self.assertEqual(E.norm_style("cartoon"), "2d")
        self.assertEqual(E.norm_style("4d"), "3d")
        self.assertEqual(E.norm_edit_style(" Anime "), "anime_ranking")
        self.assertEqual(E.norm_edit_style("cooking"), "random")
        self.assertEqual(E.norm_edit_music("synthesized"), "synth")
        self.assertEqual(E.norm_edit_music("loud"), "trending")
        self.assertEqual(E.norm_hanuman_beat("twist"), "turn")
        self.assertEqual(E.norm_hanuman_beat("dance_break"), "story")


INVENTED_BEAT = {
    "text": "The sky exploded over the whole town.",
    "voice": "Robot", "set": "Volcano", "cam": "drone_orbit",
    "mood": "apocalyptic", "amb": "storm_h", "music": "dubstep",
    "sfx": [[0, "explosion"], [1, "laser"]],
    "A": {"pose": "backflip", "e": "meh"},
    "B": {"pose": "arms up", "e": "Surprised"},
    "speak": "villain", "xe": "angry crowd", "ambient": "lava",
    "fx": "explosion_finale",
    "tell": {"kind": "fireworks", "who": "villain"},
    "prop": {"kind": "spaceship", "who": "villain", "where": "sky"},
}


class TestSanitizeBeat(unittest.TestCase):
    def test_invented_everything_3d(self):
        b = E.sanitize_beat(json.loads(json.dumps(INVENTED_BEAT)), "3d")
        self.assertEqual(b["voice"], "n")
        self.assertEqual(b["set"], "square")
        self.assertEqual(b["cam"], "wide")
        self.assertNotIn("mood", b)
        self.assertEqual(b["amb"], "storm")       # run #84 value
        self.assertEqual(b["music"], "sunny")
        self.assertEqual(b["sfx"], [[0.0, "boom"]])
        self.assertEqual(b["A"], {})              # unknown pose/e dropped
        self.assertEqual(b["B"], {"pose": "up", "e": "shock"})
        self.assertNotIn("speak", b)
        self.assertNotIn("xe", b)
        self.assertNotIn("ambient", b)
        self.assertNotIn("fx", b)
        self.assertEqual(b["tell"], [{"kind": "rain", "who": "A"}])
        self.assertNotIn("prop", b)

    def test_invented_everything_2d_and_aliases(self):
        b = E.sanitize_beat({
            "text": "x", "voice": "mom", "set": "dukaan",
            "cam": "close-up-b", "mood": "sunset", "amb": "heavy rain",
            "music": "comedy", "sfx": "boom",
            "A": {"pose": "hands on hips", "e": "in love"},
            "speak": "b", "ambient": "glitter", "fx": "FINALE",
            "tell": [{"kind": "heart", "who": "mom"}],
            "prop": {"kind": "mobile", "who": "hero", "where": "floor"},
        }, "2d")
        self.assertEqual(
            (b["voice"], b["set"], b["cam"], b["mood"], b["amb"],
             b["music"], b["sfx"], b["speak"], b["ambient"], b["fx"]),
            ("m", "shop", "cuB", "dusk", "rain_h", "quirky", [], "B",
             "sparkles", "finale"))
        self.assertEqual(b["A"], {"pose": "hips", "e": "love"})
        self.assertEqual(b["tell"], [{"kind": "hearts", "who": "B"}])
        self.assertEqual(b["prop"],
                         {"kind": "phone", "who": "A", "where": "ground"})

    def test_sanitize_characters(self):
        ch = E.sanitize_characters(
            {"A": {"hair": "mohawk", "style": "roblox"},
             "B": {"hair": "pagdi", "outfit": "sari"},
             "C": "not-a-dict"}, "2d")
        self.assertEqual(ch["A"], {})  # spiky is not a 2d hair; style dropped
        self.assertEqual(ch["B"], {"hair": "turban", "outfit": "saree"})


class TestWriteStoryValidate(unittest.TestCase):
    def test_validate_3d_invented(self):
        import write_story as w
        beats = [json.loads(json.dumps(INVENTED_BEAT)) for _ in range(16)]
        s = w.validate({"title": "t", "lang": "Hindi",
                        "characters": {"A": {"hair": "mohawk",
                                             "style": "golu"},
                                       "B": {"hair": "turban"}},
                        "beats": beats})
        self.assertEqual(s["lang"], "hi")
        self.assertEqual(s["characters"]["A"]["hair"], "spiky")
        self.assertNotIn("style", s["characters"]["A"])
        for b in s["beats"]:
            self.assertIn(b["amb"], E.AMB)
            self.assertIn(b["music"], E.MUSIC)
            self.assertIn(b["set"], E.SET3)
            self.assertIn(b["cam"], E.CAM3)
            for _off, kind in b["sfx"]:
                self.assertIn(kind, E.SFX)

    def test_validate_2d_invented(self):
        import write_story as w
        beats = [dict(json.loads(json.dumps(INVENTED_BEAT)),
                      set="dukaan", speak="c") for _ in range(12)]
        s = w.validate2d({"title": "t", "characters": {"B": {
            "hair": "pagdi", "outfit": "sari"}}, "beats": beats})
        self.assertEqual(s["characters"]["B"]["hair"], "turban")
        self.assertEqual(s["characters"]["B"]["outfit"], "saree")
        for b in s["beats"][:6]:  # later beats auto-repaired to a 2nd set
            self.assertEqual(b["set"], "shop")
        for b in s["beats"]:
            self.assertEqual(b["amb"], "storm")
            self.assertIn(b["music"], E.MUSIC)
            self.assertTrue(b.get("C"))


class TestEditStylesAndHanuman(unittest.TestCase):
    def test_edit_style_fallback(self):
        import edit_styles as es
        self.assertIn(es.resolve_style("cooking", random.Random(1)),
                      es.STYLES)
        self.assertEqual(es.resolve_style(" Anime "), "anime_ranking")
        self.assertIn(es.pick_topic("cooking", rng=random.Random(2))["style"],
                      es.STYLES)
        # compose()'s seg_len dict was a bare [style] lookup (KeyError site)
        src = open(os.path.join(ROOT, "pipeline", "edit_styles.py")).read()
        self.assertNotIn('}[style]', src)

    def test_hanuman_enums(self):
        from hanuman import character as C
        from hanuman import scripts, studio
        self.assertIn("temple courtyard", C.resolve_location(" Temple "))
        self.assertIn("river ghat", C.resolve_location("river"))
        self.assertEqual(C.resolve_location("moon base"), "moon base")
        self.assertEqual(C.resolve_location(None),
                         C.LOCATIONS["ancient temple courtyard"])

        class Cfg:
            scenes, duration, location = 2, 8, "temple"
            topic, aspect, lang = "t", "9:16", "hi"
        out = scripts.normalize({"scenes": [
            {"beat": "twist", "setting": "river"},
            {"beat": "dance_break"}]}, Cfg())
        self.assertEqual([s["beat"] for s in out["scenes"]],
                         ["turn", "story"])
        cfg = studio.Config(topic="t", aspect="vertical",
                            provider="both", fmt="chaptered",
                            lang="English", resolution="4K",
                            duration=99, scenes=99)
        studio.validate(cfg)  # must not raise
        self.assertEqual((cfg.aspect, cfg.provider, cfg.fmt, cfg.lang,
                          cfg.resolution, cfg.duration, cfg.scenes),
                         ("9:16", "hybrid", "long", "en", "4k", 15, 30))


@unittest.skipUnless(shutil.which("node"), "node not installed")
class TestJsMirror(unittest.TestCase):
    def test_js_enums_invented_values(self):
        script = """
import * as E from %s;
import {buildSpec} from %s;
const beat={text:'x',voice:'robot',set:'volcano',cam:'drone',mood:'apocalyptic',
 amb:'storm_h',music:'dubstep',A:{pose:'backflip',e:'meh'},
 B:{pose:'arms up',e:'Surprised'},speak:'villain',ambient:'lava',fx:'boom_finale',
 tell:{kind:'fireworks',who:'villain'},prop:{kind:'spaceship',who:'villain',where:'sky'}};
const spec=buildSpec({beats:[beat]})[0];
console.log(JSON.stringify({
 amb:E.normAmb(' Storm-H '),music:E.normMusic('heroic'),sfx:E.normSfx('laser'),
 voice:E.normVoice('mom'),mood:E.normMood('sunset'),set2:E.normSet('dukaan','2d'),
 cam:E.normCam('close_up_b'),pose:E.normPose('hands on hips','2d'),
 expr:E.normExpr('surprised'),tell:E.normTellKind('heart'),
 prop:E.normPropKind('mobile'),ambient:E.normAmbient('glitter'),
 who:E.normWho('mom'),speak:E.normSpeak('z'),where:E.normWhere('floor'),
 hair:E.normHair('pagdi','2d'),outfit:E.normOutfit('sari'),
 style:E.normCharStyle('golu bhaiyaa'),lang:E.normLang('hindi'),
 specSet:spec.set,specMood:spec.mood||null,specSpeak:spec.speak||null,
 specFx:spec.fx||null,specProp:spec.prop||null,
 kaiPose:spec.act.kai.pose,kaiExpr:spec.act.kai.e,
 momPose:spec.act.mom.pose,momExpr:spec.act.mom.e,
 camOk:!!spec.cams}));
""" % (json.dumps(os.path.join(ROOT, "engine", "enums.js")),
       json.dumps(os.path.join(ROOT, "engine", "gen.js")))
        r = subprocess.run(["node", "--input-type=module", "-e", script],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        got = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(got, {
            "amb": "storm", "music": "epic", "sfx": None, "voice": "m",
            "mood": "dusk", "set2": "shop", "cam": "cuB", "pose": "hips",
            "expr": "shock", "tell": "hearts", "prop": "phone",
            "ambient": "sparkles", "who": "B", "speak": None,
            "where": "ground", "hair": "turban", "outfit": "saree",
            "style": "golu", "lang": "hi",
            "specSet": "square", "specMood": None, "specSpeak": None,
            "specFx": None,  # invented tell -> rain cloud, ambient dropped
            "specProp": None, "kaiPose": "idle", "kaiExpr": "neutral",
            "momPose": "up", "momExpr": "shock", "camOk": True})


if __name__ == "__main__":
    unittest.main()
