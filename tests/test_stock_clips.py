"""Pixabay stock fallback: mocked API, no network, no real key."""
import os
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
import stock_clips as sc
import edit_styles as es


def hit(hit_id, videos, user="alice", duration=20, downloads=100):
    return {"id": hit_id, "user": user, "duration": duration,
            "downloads": downloads,
            "pageURL": f"https://pixabay.com/videos/id-{hit_id}/",
            "videos": videos}


def variant(url, width, height, size=1_000_000):
    return {"url": url, "width": width, "height": height, "size": size}


VERTICAL_HD = hit(1, {
    "large": variant("https://cdn.example/1-large.mp4", 1080, 1920),
    "small": variant("https://cdn.example/1-small.mp4", 360, 640)})
LANDSCAPE_HD = hit(2, {
    "large": variant("https://cdn.example/2-large.mp4", 1920, 1080)})
VERTICAL_SD = hit(3, {
    "medium": variant("https://cdn.example/3-medium.mp4", 540, 960)})


class FakeAPI:
    """Records URLs, returns canned hits per query, no network."""

    def __init__(self, hits_by_query):
        self.hits_by_query = hits_by_query
        self.urls = []

    def __call__(self, url):
        self.urls.append(url)
        query = urllib.parse.parse_qs(
            urllib.parse.urlparse(url).query)["q"][0]
        return {"hits": self.hits_by_query.get(query, [])}


def fake_downloader(url, dest):
    Path(dest).write_bytes(b"x" * (sc.MIN_BYTES + 1))


class TestQueryBuilding(unittest.TestCase):
    def test_search_url_params(self):
        url = sc.build_search_url("romantic couple", "KEY",
                                  per_page=500, video_type="animation")
        parsed = urllib.parse.urlparse(url)
        params = urllib.parse.parse_qs(parsed.query)
        self.assertEqual(parsed.netloc, "pixabay.com")
        self.assertEqual(params["q"], ["romantic couple"])
        self.assertEqual(params["per_page"], ["200"])  # clamped
        self.assertEqual(params["video_type"], ["animation"])
        self.assertEqual(params["safesearch"], ["true"])

    def test_style_ladders(self):
        for style in es.STOCK_STYLES:
            ladder = sc.query_ladder(style)
            self.assertEqual(ladder[:len(sc.STYLE_QUERIES[style])],
                             sc.STYLE_QUERIES[style])
            self.assertIn("city night", ladder)  # generic tail
        self.assertIn("romantic couple",
                      sc.query_ladder("bollywood_romance"))
        self.assertIn("animation", sc.query_ladder("anime_ranking"))
        # Caller queries first, duplicates removed.
        ladder = sc.query_ladder("marvel_beatsync",
                                 ["action city", "custom query"])
        self.assertEqual(ladder[:2], ["action city", "custom query"])
        self.assertEqual(ladder.count("action city"), 1)


class TestSelection(unittest.TestCase):
    def test_vertical_1080_preferred_within_hit(self):
        best = sc.select_video_file(VERTICAL_HD)
        self.assertEqual((best["width"], best["height"]), (1080, 1920))

    def test_ranking_vertical_hd_then_vertical_then_landscape(self):
        ranked = sc.rank_hits([LANDSCAPE_HD, VERTICAL_SD, VERTICAL_HD])
        self.assertEqual([h["id"] for h, _ in ranked], [1, 3, 2])

    def test_landscape_1080_fallback_when_no_vertical(self):
        ranked = sc.rank_hits([LANDSCAPE_HD])
        self.assertEqual(ranked[0][1]["height"], 1080)

    def test_unusable_hits_dropped(self):
        self.assertEqual(sc.rank_hits([hit(9, {}), {"id": 10}]), [])
        self.assertIsNone(sc.select_video_file({"videos": {}}))


class TestSearchAndCache(unittest.TestCase):
    def test_no_key_returns_empty(self):
        api = FakeAPI({})
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(
                sc.search_pixabay("couple", api_key="", cache_dir=td,
                                  fetcher=api), [])
            self.assertEqual(
                sc.fetch_stock_clips("bollywood_romance", td, api_key=""),
                [])
        self.assertEqual(api.urls, [])  # never called without a key

    def test_cache_24h(self):
        api = FakeAPI({"romantic couple": [VERTICAL_HD]})
        with tempfile.TemporaryDirectory() as td:
            kw = dict(api_key="KEY", cache_dir=td, fetcher=api)
            hits = sc.search_pixabay("romantic couple", now=1000.0, **kw)
            self.assertEqual([h["id"] for h in hits], [1])
            self.assertEqual(len(api.urls), 1)
            # Within 24h: served from cache, no second API call, and
            # the key is not written into the cache file.
            sc.search_pixabay("romantic couple", now=1000.0 + 3600, **kw)
            self.assertEqual(len(api.urls), 1)
            cached = "".join(p.read_text() for p in Path(td).glob("*.json"))
            self.assertNotIn("KEY", cached)
            # After 24h: refetched.
            sc.search_pixabay("romantic couple",
                              now=1000.0 + sc.CACHE_TTL_SECONDS + 1, **kw)
            self.assertEqual(len(api.urls), 2)

    def test_api_error_returns_empty(self):
        def boom(url):
            raise OSError("network down")
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(
                sc.search_pixabay("couple", api_key="KEY", cache_dir=td,
                                  fetcher=boom), [])


class TestFetch(unittest.TestCase):
    def test_fetch_downloads_validates_and_attributes(self):
        api = FakeAPI({"romantic couple": [LANDSCAPE_HD, VERTICAL_HD]})
        with tempfile.TemporaryDirectory() as td:
            paths, credits = sc.fetch_stock_clips_detailed(
                "bollywood_romance", td, count=1, api_key="KEY",
                cache_dir=td, fetcher=api, downloader=fake_downloader,
                probe=lambda p: (20.0, 1080, 1920))
            self.assertEqual([p.name for p in paths],
                             ["stock_bollywood_romance_1.mp4"])
            self.assertIn("alice", credits[0])
            self.assertIn("pixabay.com/videos/id-1", credits[0])

    def test_query_ladder_and_invalid_download_skipped(self):
        # First query: nothing. Second: a hit whose download is too
        # small (invalid), then a good one via the third query.
        api = FakeAPI({"couple rain": [VERTICAL_SD],
                       "couple city night": [VERTICAL_HD]})
        downloads = []

        def downloader(url, dest):
            downloads.append(url)
            size = 10 if "3-medium" in url else sc.MIN_BYTES + 1
            Path(dest).write_bytes(b"x" * size)

        with tempfile.TemporaryDirectory() as td:
            paths, _ = sc.fetch_stock_clips_detailed(
                "bollywood_romance", td, count=1, api_key="KEY",
                cache_dir=td, fetcher=api, downloader=downloader,
                probe=lambda p: (20.0, 1080, 1920))
            self.assertEqual([p.name for p in paths],
                             ["stock_bollywood_romance_1.mp4"])
            self.assertEqual(len(downloads), 2)

    def test_validate_clip(self):
        with tempfile.TemporaryDirectory() as td:
            good = Path(td) / "good.mp4"
            good.write_bytes(b"x" * (sc.MIN_BYTES + 1))
            small = Path(td) / "small.mp4"
            small.write_bytes(b"x" * 10)
            self.assertTrue(sc.validate_clip(
                good, probe=lambda p: (10.0, 1080, 1920)))
            self.assertFalse(sc.validate_clip(
                good, probe=lambda p: (0.5, 1080, 1920)))
            self.assertFalse(sc.validate_clip(
                small, probe=lambda p: (10.0, 1080, 1920)))
            # No ffprobe -> size check only.
            self.assertTrue(sc.validate_clip(good, probe=lambda p: None))


class TestFallbackWiring(unittest.TestCase):
    def stock_fn(self, style, outdir, count):
        return [Path(outdir) / "stock.mp4"], ["Pixabay stock by alice"]

    def test_clip_source_modes(self):
        self.assertEqual(es.clip_source({}), "auto")
        self.assertEqual(es.clip_source({"CLIP_SOURCE": "stock"}), "stock")
        self.assertEqual(es.clip_source({"CLIP_SOURCE": " YouTube "}),
                         "youtube")
        self.assertEqual(es.clip_source({"CLIP_SOURCE": "bogus"}), "auto")

    def test_auto_youtube_first_no_stock(self):
        result, used, _ = es.resolve_clips(
            "marvel_beatsync", lambda: ["yt.mp4"], "out",
            env={}, stock_fn=self.stock_fn)
        self.assertEqual(result, ["yt.mp4"])
        self.assertFalse(used)

    def test_auto_falls_back_on_youtube_failure(self):
        def bot_blocked():
            raise RuntimeError("Sign in to confirm you're not a bot")
        result, used, credits = es.resolve_clips(
            "bollywood_romance", bot_blocked, "out",
            env={}, stock_fn=self.stock_fn)
        self.assertTrue(used)
        self.assertEqual(result[0].name, "stock.mp4")
        self.assertTrue(credits)

    def test_stock_only_skips_youtube(self):
        def must_not_run():
            raise AssertionError("youtube_fn called in stock mode")
        _, used, _ = es.resolve_clips(
            "anime_ranking", must_not_run, "out",
            env={"CLIP_SOURCE": "stock"}, stock_fn=self.stock_fn)
        self.assertTrue(used)

    def test_youtube_only_never_falls_back(self):
        def bot_blocked():
            raise RuntimeError("bot check")
        with self.assertRaises(RuntimeError):
            es.resolve_clips("positive_villain", bot_blocked, "out",
                             env={"CLIP_SOURCE": "youtube"},
                             stock_fn=self.stock_fn)

    def test_both_fail_raises_naming_key(self):
        def bot_blocked():
            raise RuntimeError("bot check")
        with self.assertRaises(RuntimeError) as ctx:
            es.resolve_clips(
                "marvel_beatsync", bot_blocked, "out", env={},
                stock_fn=lambda s, o, c: ([], []))
        self.assertIn("PIXABAY_API_KEY", str(ctx.exception))

    def test_stock_note_in_caption_and_description(self):
        topic = {"description": "desc", "caption": "cap"}
        noted = es.apply_stock_note(topic, ["Pixabay stock by alice"])
        self.assertIn("Stock footage: Pixabay", noted["description"])
        self.assertIn("Stock footage: Pixabay", noted["caption"])
        self.assertIn("alice", noted["caption"])
        self.assertEqual(topic["caption"], "cap")  # original untouched


if __name__ == "__main__":
    unittest.main()
