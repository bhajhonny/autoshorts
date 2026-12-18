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
            if style != "hindi_meme_cartoon":  # drawn locally, no clips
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
        # Invented styles fall back instead of crashing the run.
        self.assertIn(es.resolve_style("nope", random.Random(1)), es.STYLES)
        self.assertEqual(es.resolve_style(" Anime "), "anime_ranking")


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


class TestBigWordFit(unittest.TestCase):
    def test_wakanda_fits(self):
        size, layout = es.big_word_layout("WAKANDA")
        self.assertLess(size, 260)
        self.assertGreaterEqual(layout[0][1], es.W * 0.04 - 1)
        last_ch, last_x = layout[-1]
        self.assertLessEqual(last_x + es.measure_text_width(last_ch, size),
                             es.W * 0.96 + 1)
        self.assertLessEqual(es.measure_text_width("WAKANDA", size),
                             es.W * 0.92 + 1)

    def test_short_word_keeps_base(self):
        size, layout = es.big_word_layout("LOVE")
        self.assertEqual(size, 260)
        self.assertEqual(len(layout), 4)

    def test_long_word_fits(self):
        for word in ("BLACKPANTHER", "SPIDERMAN", "WAKANDAFOREVER"):
            size, layout = es.big_word_layout(word)
            self.assertLessEqual(es.measure_text_width(word, size),
                                 es.W * 0.92 + 1, word)
            self.assertGreaterEqual(layout[0][1], 0)


class TestMusicPool(unittest.TestCase):
    def test_pool_loads_all_styles(self):
        pool = es.load_music_pool()
        for style in es.STYLES:
            self.assertTrue(pool.get(style), style)
            for t in pool[style]:
                self.assertTrue(t["title"] and t["search"])

    def test_pick_track_override(self):
        t = es.pick_track("marvel_beatsync", "Love Me")
        self.assertEqual(t["title"], "Love Me")
        self.assertIn("JMSN", es.track_credit(t))
        t2 = es.pick_track("anime_ranking", "PASSO BEM SOLTO")
        self.assertIn("ATLXS", t2["artist"])

    def test_loudest_window(self):
        sr = 1000
        quiet = [0.01] * (sr * 10)
        loud = [0.9] * (sr * 10)
        start = es.loudest_window(quiet + loud + quiet, sr, 8)
        self.assertGreaterEqual(start, 8)
        self.assertLessEqual(start, 12)


class TestBeatGrid(unittest.TestCase):
    def test_beat_plan_and_reveals(self):
        grid = {"bpm": 120.0, "interval": 0.5, "first_beat": 0.25,
                "beats": [0.25 + 0.5 * i for i in range(44)]}
        plan = es.beat_segment_plan(22, grid, 0.75)
        self.assertAlmostEqual(sum(l for _, l in plan), 22, places=2)
        cuts = [s for s, _ in plan[1:]]
        for c in cuts:  # every cut on a beat boundary (0.25 + k*0.5)
            self.assertAlmostEqual((c - 0.25) % 0.5, 0.0, places=2)
        reveals = es.letter_reveal_times("WAKANDA", grid, 22)
        self.assertEqual(reveals, grid["beats"][:7])

    def test_reveal_fallback(self):
        self.assertEqual(es.letter_reveal_times("LOVE", None, 22),
                         [0.0, 0.5, 1.0, 1.5])


class TestMusicMatching(unittest.TestCase):
    """edit-styles #3: 'Love Me' downloaded Eminem instead of JMSN."""

    def test_override_resolves_pool_artist_any_style(self):
        for style in es.STYLES:
            t = es.pick_track(style, "Love Me")
            self.assertEqual(t["artist"], "JMSN", style)
        t = es.pick_track("anime_ranking", "Love Me - JMSN")
        self.assertEqual((t["title"], t["artist"]), ("Love Me", "JMSN"))

    def test_free_text_title_artist_parsed(self):
        t = es.pick_track("marvel_beatsync", "Some Song - Some Artist")
        self.assertEqual((t["title"], t["artist"]),
                         ("Some Song", "Some Artist"))

    def test_queries_include_artist(self):
        t = es.pick_track("marvel_beatsync", "Love Me")
        qs = es.music_queries(t)
        self.assertEqual(qs[0], "Love Me JMSN")
        self.assertTrue(all("jmsn" in q.lower() for q in qs))

    def test_reject_wrong_artist_same_title(self):
        track = {"title": "Love Me", "artist": "JMSN"}
        self.assertFalse(es.track_matches(
            track, "Eminem - Love Me ft. Obie Trice", "EminemMusic"))
        self.assertFalse(es.track_matches(track, "Love Me", "SomeChannel"))
        self.assertTrue(es.track_matches(
            track, "JMSN - Love Me (Official Audio)", "JMSN"))
        self.assertTrue(es.track_matches(track, "Love Me", "JMSN - Topic"))

    def test_version_tags_and_multi_artist(self):
        track = {"title": "PASSO BEM SOLTO (Slowed)", "artist": "ATLXS"}
        self.assertTrue(es.track_matches(
            track, "ATLXS - PASSO BEM SOLTO (Slowed)", "ATLXS"))
        self.assertFalse(es.track_matches(
            track, "PASSO BEM SOLTO (Slowed)", "RandomPhonk"))
        track2 = {"title": "Go Down Deh", "artist": "Spice, Shaggy"}
        self.assertTrue(es.track_matches(
            track2, "Spice, Shaggy - Go Down Deh", "SpiceOfficial"))

    def test_download_skips_mismatch_candidate(self):
        import tempfile
        from unittest import mock
        track = {"title": "Love Me", "artist": "JMSN",
                 "search": "JMSN Love Me official audio"}
        cands = [
            {"id": "eminem1", "title": "Eminem - Love Me",
             "uploader": "EminemMusic", "url": "https://youtu.be/eminem1"},
            {"id": "jmsn1", "title": "JMSN - Love Me (Official Audio)",
             "uploader": "JMSN", "url": "https://youtu.be/jmsn1"},
        ]
        downloaded = []

        def fake_run(cmd, **kw):
            downloaded.append(cmd[-1])

            class P:
                stdout = stderr = ""
            # create the output file yt-dlp would have written
            out = cmd[cmd.index("-o") + 1].replace("%(id)s", "jmsn1") \
                .replace("%(ext)s", "m4a")
            with open(out, "wb") as f:
                f.write(b"x" * 30000)
            return P()

        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(es, "_music_candidates",
                                  return_value=cands), \
                mock.patch.object(es.subprocess, "run", fake_run):
            got = es.download_music(track, d)
        self.assertIsNotNone(got)
        self.assertEqual(downloaded, ["https://youtu.be/jmsn1"])

    def test_download_none_when_all_mismatch(self):
        import tempfile
        from unittest import mock
        track = {"title": "Love Me", "artist": "JMSN", "search": "x"}
        cands = [{"id": "e1", "title": "Eminem - Love Me",
                  "uploader": "EminemMusic", "url": "https://youtu.be/e1"}]
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(es, "_music_candidates",
                                  return_value=cands):
            self.assertIsNone(es.download_music(track, d))


class TestAnimeRankingFix(unittest.TestCase):
    """Bharat's real output: clipped hook, mismatched/cycling ranks,
    blown saturation, blurry upscale, burned subtitles."""

    def test_hook_autofit_inside_frame(self):
        for hook in es.ANIME_HOOKS:
            size, wrapped = es.fit_wrapped_text(hook, base=76)
            for line in wrapped.splitlines():
                self.assertLessEqual(es.measure_text_width(line, size),
                                     es.W * 0.92 + 1, (hook, line))
            self.assertLessEqual(len(wrapped.splitlines()), 3)

    def test_rank_plan_sequential_no_cycling(self):
        plan = es.anime_segment_plan(40, 5)
        self.assertAlmostEqual(sum(l for _, l, _ in plan), 40, places=2)
        ranks = [r for _, _, r in plan]
        self.assertEqual(ranks[0], -1)               # hook first
        self.assertAlmostEqual(plan[0][1], 2.0, places=2)
        body = ranks[1:]
        self.assertEqual(body, sorted(body))         # never cycles back
        self.assertEqual(sorted(set(body)), [0, 1, 2, 3, 4])
        # each rank block contiguous, roughly equal share
        for r in range(5):
            block = sum(l for _, l, x in plan if x == r)
            self.assertAlmostEqual(block, 38 / 5, delta=0.1)

    def test_rank_plan_beat_snapped_inside_blocks(self):
        grid = {"bpm": 120.0, "interval": 0.5, "first_beat": 0.0,
                "beats": [0.5 * i for i in range(80)]}
        plan = es.anime_segment_plan(40, 5, grid)
        self.assertEqual([r for _, _, r in plan][1:],
                         sorted(r for _, _, r in plan[1:]))
        self.assertAlmostEqual(sum(l for _, l, _ in plan), 40, places=2)

    def test_character_validation(self):
        self.assertTrue(es.title_matches_character(
            "Zoro", "Roronoa Zoro vs King | One Piece Edit 4K"))
        self.assertFalse(es.title_matches_character(
            "Shanks", "Zoro best moments edit"))
        self.assertEqual(es.character_in_title("Whitebeard edit AMV"),
                         "Whitebeard")
        self.assertEqual(es.character_in_title("Edward Newgate scene"),
                         "Whitebeard")
        self.assertIsNone(es.character_in_title("One Piece edit AMV"))

    def test_subtitle_heavy_rejected_and_scored_down(self):
        self.assertTrue(es.is_subtitle_heavy(
            "One Piece Zoro scene eng sub"))
        self.assertFalse(es.is_subtitle_heavy("Zoro Edit 4K AMV"))
        hd = {"title": "Zoro Edit 4K", "height": 1080, "duration": 60}
        sub = {"title": "Zoro scene eng sub", "height": 1080,
               "duration": 60}
        self.assertGreater(es.candidate_score(hd),
                           es.candidate_score(sub))

    def test_quality_settings(self):
        self.assertIn("height<=1080", es.CLIP_FORMAT)
        self.assertIn("height>=720", es.CLIP_FORMAT)
        topic = es.pick_topic("anime_ranking", rng=random.Random(3))
        vf = es._segment_filter("anime_ranking", topic, 0, 0.0, 2.0, 40,
                                rank_char="Zoro", rank_number=4)
        self.assertIn("saturation=1.15", vf)
        self.assertNotIn("1.45", vf)
        self.assertIn("unsharp", vf)
        self.assertIn("lanczos", vf)
        self.assertIn("#4 Zoro", vf)
        hook_vf = es._segment_filter("anime_ranking", topic, 0, 0.0, 2.0,
                                     40, show_hook=True)
        self.assertNotIn("#", hook_vf.split("drawtext=")[-1])

    def test_per_character_download_and_relabel(self):
        import tempfile
        from unittest import mock
        chars = ["Shanks", "Zoro"]
        searches = {
            # Shanks search only returns Zoro footage -> must reject,
            # then generic fallback relabels to the actual character.
            "Shanks One Piece edit": [
                {"id": "z1", "title": "Zoro Edit 4K", "uploader": "x",
                 "url": "https://youtu.be/z1", "height": 1080,
                 "duration": 60}],
            "One Piece edit AMV 4k": [
                {"id": "k1", "title": "Katakuri Edit AMV", "uploader": "x",
                 "url": "https://youtu.be/k1", "height": 1080,
                 "duration": 60}],
            "Zoro One Piece edit": [
                {"id": "z2", "title": "Zoro vs King Edit eng sub",
                 "uploader": "x", "url": "https://youtu.be/z2",
                 "height": 1080, "duration": 60},
                {"id": "z3", "title": "Roronoa Zoro Edit 4K",
                 "uploader": "x", "url": "https://youtu.be/z3",
                 "height": 1080, "duration": 60}],
        }
        downloaded = []

        def fake_search(query, per_query=8):
            return searches.get(query, [])

        def fake_download(cand, outdir, prefix):
            downloaded.append(cand["id"])
            path = os.path.join(str(outdir), f"{prefix}_{cand['id']}.mp4")
            with open(path, "wb") as f:
                f.write(b"x" * 20000)
            from pathlib import Path
            return Path(path)

        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(es, "_search_candidates", fake_search), \
                mock.patch.object(es, "_download_one", fake_download):
            blocks = es.download_character_clips(chars, d)
        self.assertEqual([c for c, _ in blocks], ["Katakuri", "Zoro"])
        self.assertNotIn("z1", downloaded)   # mismatched Shanks/Zoro
        self.assertNotIn("z2", downloaded)   # subtitle-heavy
        self.assertEqual(downloaded, ["k1", "z3"])

    def test_topic_char_queries(self):
        t = es.pick_topic("anime_ranking", rng=random.Random(5))
        self.assertEqual(len(t["chars"]), 5)
        for c in t["chars"]:
            self.assertTrue(all(c in q for q in t["char_queries"][c]))


class TestMultilineDrawtext(unittest.TestCase):
    def test_wrapped_hook_is_two_drawtexts(self):
        # Regression: escape_drawtext flattened \n to a space, so the
        # measured wrap rendered as one clipped line.
        size, wrapped = es.fit_wrapped_text(
            "Your Month = Your One Piece Character", base=76)
        self.assertIn("\n", wrapped)
        vf = es._drawtext(wrapped, size, "140")
        self.assertEqual(vf.count("drawtext="), len(wrapped.splitlines()))
        for line in wrapped.splitlines():
            self.assertIn(line, vf)


class TestVillainDuration(unittest.TestCase):
    """Live run: positive_villain collapsed to 5.3s / 8 segments."""

    def test_scripts_long_enough(self):
        for name, _, narration in es.VILLAINS:
            self.assertGreaterEqual(len(narration.split()), 85, name)
            total = es.villain_duration(None, narration)
            self.assertTrue(35 <= total <= 55, (name, total))

    def test_stub_or_failed_tts_still_full_length(self):
        narr = es.VILLAINS[0][2]
        self.assertGreaterEqual(es.villain_duration(3.3, narr), 35)
        self.assertGreaterEqual(es.villain_duration(None, narr), 35)
        self.assertGreaterEqual(es.villain_duration(0, narr), 35)

    def test_real_narration_drives_total(self):
        narr = es.VILLAINS[0][2]
        self.assertAlmostEqual(es.villain_duration(46.0, narr), 48.0)
        self.assertEqual(es.villain_duration(90.0, narr), 55.0)
        self.assertEqual(es.villain_duration(10, narr, override=48), 48.0)

    def test_build_tts_failure_keeps_duration(self):
        import tempfile
        from unittest import mock
        captured = {}

        def fake_compose(style, topic, clips, out, workdir, **kw):
            captured.update(kw)
            captured["style"] = style
            with open(out, "wb") as f:
                f.write(b"x" * 1000)

        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(es, "make_narration",
                                  side_effect=RuntimeError("tts down")), \
                mock.patch.object(es, "compose", fake_compose), \
                mock.patch.dict(os.environ, {"EDIT_MUSIC": "synth"}):
            es.build("positive_villain", "Thanos",
                     out_path=os.path.join(d, "out.mp4"),
                     script_path=os.path.join(d, "script.json"),
                     workdir=os.path.join(d, "work"), synthetic=True)
        self.assertTrue(35 <= captured["duration"] <= 55,
                        captured["duration"])
        self.assertIsNone(captured["narration_path"])
        # segment plan at 4s cuts gives a real video, not 8 stubs
        plan = es.segment_plan(captured["duration"], 4.0)
        self.assertGreaterEqual(len(plan), 9)


class TestYtdlpLadder(unittest.TestCase):
    """Cookie-free yt-dlp ladder: mweb+POT, android_vr, web_embedded,
    tv; cookies only as last fallback (edit-styles #7 bot-block)."""

    def _cookies(self, d):
        path = os.path.join(d, "cookies.txt")
        with open(path, "w") as f:
            f.write("# Netscape HTTP Cookie File\n")
        return path

    def test_default_order_cookie_free_no_cookies_file(self):
        attempts = es.ytdlp_attempts(env={})
        self.assertEqual([a["label"] for a in attempts],
                         ["mweb", "android_vr", "web_embedded", "tv"])
        self.assertTrue(all(not a["cookies"] for a in attempts))

    def test_cookies_last_by_default(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            env = {"YOUTUBE_COOKIES_FILE": self._cookies(d)}
            attempts = es.ytdlp_attempts(env=env)
        self.assertEqual([a["label"] for a in attempts],
                         ["mweb", "android_vr", "web_embedded", "tv",
                          "mweb+cookies"])
        self.assertTrue(attempts[-1]["cookies"])
        self.assertTrue(all(not a["cookies"] for a in attempts[:-1]))

    def test_cookies_never_and_first(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            base = {"YOUTUBE_COOKIES_FILE": self._cookies(d)}
            never = es.ytdlp_attempts(
                env={**base, "YTDLP_USE_COOKIES": "never"})
            first = es.ytdlp_attempts(
                env={**base, "YTDLP_USE_COOKIES": "first"})
            bogus = es.ytdlp_attempts(
                env={**base, "YTDLP_USE_COOKIES": "bogus"})
        self.assertNotIn("mweb+cookies", [a["label"] for a in never])
        self.assertEqual(first[0]["label"], "mweb+cookies")
        # Invalid mode falls back to auto (cookies last), never first.
        self.assertEqual(bogus[-1]["label"], "mweb+cookies")

    def test_missing_cookies_file_no_cookie_attempt(self):
        env = {"YOUTUBE_COOKIES_FILE": "/nonexistent/cookies.txt"}
        labels = [a["label"] for a in es.ytdlp_attempts(env=env)]
        self.assertNotIn("mweb+cookies", labels)

    def test_env_clients_override_and_visionos_dropped(self):
        env = {"YTDLP_CLIENTS": "tv, visionos, mweb, tv"}
        self.assertEqual(
            [a["label"] for a in es.ytdlp_attempts(env=env)],
            ["tv", "mweb"])
        # All-invalid override falls back to the default ladder.
        env = {"YTDLP_CLIENTS": "visionos"}
        self.assertEqual(
            [a["label"] for a in es.ytdlp_attempts(env=env)],
            ["mweb", "android_vr", "web_embedded", "tv"])

    def test_mweb_args_have_pot_and_no_cookies(self):
        args = es._ytdlp_args({"client": "mweb", "cookies": False,
                               "label": "mweb"}, env={})
        joined = " ".join(args)
        self.assertIn("youtube:player_client=mweb", joined)
        self.assertIn("youtubepot-bgutilhttp:base_url="
                      "http://127.0.0.1:4416", joined)
        self.assertNotIn("--cookies", args)
        self.assertNotIn("visionos", joined)

    def test_non_pot_client_args_and_custom_pot_url(self):
        args = es._ytdlp_args({"client": "android_vr",
                               "cookies": False, "label": "android_vr"},
                              env={})
        joined = " ".join(args)
        self.assertIn("youtube:player_client=android_vr", joined)
        self.assertNotIn("youtubepot-bgutilhttp", joined)
        args = es._ytdlp_args({"client": "mweb", "cookies": False,
                               "label": "mweb"},
                              env={"YTDLP_POT_BASE_URL":
                                   "http://127.0.0.1:9999"})
        self.assertIn("youtubepot-bgutilhttp:base_url="
                      "http://127.0.0.1:9999", " ".join(args))

    def test_cookie_attempt_args_include_cookies_and_pot(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = self._cookies(d)
            args = es._ytdlp_args(
                {"client": "mweb", "cookies": True,
                 "label": "mweb+cookies"},
                env={"YOUTUBE_COOKIES_FILE": path})
        self.assertIn("--cookies", args)
        self.assertEqual(args[args.index("--cookies") + 1], path)
        self.assertIn("youtubepot-bgutilhttp:base_url="
                      "http://127.0.0.1:4416", " ".join(args))

    def _fake_proc(self, rc, stdout="", stderr=""):
        class P:
            pass
        p = P()
        p.returncode, p.stdout, p.stderr = rc, stdout, stderr
        return p

    def test_run_moves_to_next_client_on_bot_check(self):
        from unittest import mock
        calls = []

        def fake_run(cmd, **kw):
            calls.append(cmd)
            if len(calls) == 1:
                return self._fake_proc(
                    1, stderr="ERROR: Sign in to confirm you're "
                              "not a bot")
            return self._fake_proc(0, stdout="ok")

        env = {"YTDLP_CLIENT_BACKOFF_SECONDS": "0"}
        with mock.patch.dict(os.environ, env, clear=False), \
                mock.patch.object(es.subprocess, "run", fake_run):
            # Ensure no cookies attempt sneaks in from the real env.
            with mock.patch.dict(os.environ,
                                 {"YOUTUBE_COOKIES_FILE": ""}):
                proc = es._run_ytdlp(["https://youtu.be/x"], timeout=60,
                                     label="test")
        self.assertIsNotNone(proc)
        self.assertEqual(len(calls), 2)
        self.assertIn("youtube:player_client=mweb", " ".join(calls[0]))
        self.assertIn("youtube:player_client=android_vr",
                      " ".join(calls[1]))
        self.assertTrue(all("--cookies" not in c for c in calls))

    def test_run_caps_attempts_and_stops_on_unavailable(self):
        from unittest import mock
        calls = []

        def bot_run(cmd, **kw):
            calls.append(cmd)
            return self._fake_proc(1, stderr="Sign in to confirm "
                                             "you're not a bot")

        env = {"YTDLP_CLIENT_BACKOFF_SECONDS": "0",
               "YTDLP_MAX_ATTEMPTS": "2", "YOUTUBE_COOKIES_FILE": ""}
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(es.subprocess, "run", bot_run):
            self.assertIsNone(es._run_ytdlp(["u"], timeout=60,
                                            label="cap"))
        self.assertEqual(len(calls), 2)

        calls.clear()

        def gone_run(cmd, **kw):
            calls.append(cmd)
            return self._fake_proc(1, stderr="ERROR: Video unavailable")

        env["YTDLP_MAX_ATTEMPTS"] = ""
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(es.subprocess, "run", gone_run):
            self.assertIsNone(es._run_ytdlp(["u"], timeout=60,
                                            label="gone"))
        self.assertEqual(len(calls), 1)  # no client fixes unavailable

    def test_search_ok(self):
        self.assertTrue(es._search_ok(
            self._fake_proc(0, stdout='{"entries": []}')))
        self.assertFalse(es._search_ok(
            self._fake_proc(1, stderr="Sign in to confirm you're "
                                      "not a bot")))
        self.assertFalse(es._search_ok(self._fake_proc(0, stdout="")))
