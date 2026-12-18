import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
# common.py imports google libs; stub them if absent in test env
for mod in ("google.oauth2.credentials", "google.auth.transport.requests",
            "googleapiclient.discovery", "googleapiclient.http",
            "google.oauth2", "google.auth.transport", "googleapiclient"):
    sys.modules.setdefault(mod, mock.MagicMock())
import approvals as ap
import draft_and_notify as dn


class FakeYT:
    def __init__(self, fail_update=False):
        self.fail_update = fail_update
        self.updated = []
        self.deleted = []

    def videos(self):
        outer = self

        class V:
            def update(self, part, body):
                class R:
                    def execute(self_inner):
                        if outer.fail_update:
                            raise Exception(
                                "400 uploadLimitExceeded: user exceeded "
                                "the number of videos they may upload")
                        outer.updated.append(body["id"])
                        return {}
                return R()

            def delete(self, id):
                class R:
                    def execute(self_inner):
                        outer.deleted.append(id)
                        return {}
                return R()
        return V()


def item(**kw):
    base = {"title": "T", "desc": "D", "tags": [], "url": "https://x/v.mp4",
            "tag": "pending-k", "youtube_id": None,
            "youtube_pending_retry": True, "approved": False,
            "ig_done": False, "fb_done": False}
    base.update(kw)
    return base


class TestClassify(unittest.TestCase):
    def test_upload_limit(self):
        self.assertIn("upload limit", dn.classify_upload_error(
            Exception("HttpError 400 uploadLimitExceeded")))

    def test_caption_names_platforms_and_pending(self):
        cap = dn.build_caption("Title", "desc", None,
                               "YouTube daily upload limit reached")
        self.assertIn("YouTube upload pending", cap)
        self.assertIn("Publish → YouTube + Instagram", cap)
        cap2 = dn.build_caption("Title", "desc", "abc123", "")
        self.assertIn("Private on YouTube", cap2)
        for c in (cap, cap2):
            self.assertEqual(
                c.splitlines().count("Repo: bhajhonny/autoshorts"), 1)
            self.assertLessEqual(len(c), 1024)


class TestPublishResilience(unittest.TestCase):
    def test_limit_instagram_only_yt_pending_retry(self):
        notes = []
        it = item()
        ig = mock.Mock(return_value="Instagram posted ✅")
        fb = mock.Mock(return_value="Facebook posted ✅")
        done = ap.publish(
            "k", it, notes.append, y=FakeYT(), ig=ig, fb=fb,
            download=lambda i: "/tmp/v.mp4",
            upload=mock.Mock(side_effect=Exception(
                "400 uploadLimitExceeded")))
        self.assertFalse(done)                 # entry kept for YT retry
        self.assertTrue(it["approved"])
        self.assertTrue(it["youtube_pending_retry"])
        self.assertTrue(it["ig_done"])        # Instagram only on limit
        self.assertFalse(it["fb_done"])       # Facebook held for YT
        ig.assert_called_once()
        fb.assert_not_called()
        self.assertIsNone(it["youtube_id"])
        self.assertIn("Instagram only", notes[0])
        self.assertIn("Instagram posted", notes[0])
        self.assertIn("YouTube pending", notes[0])

    def test_retry_succeeds_later_and_notifies(self):
        notes = []
        it = item(approved=True, ig_done=False, fb_done=False)
        pend = {"k": it}
        with mock.patch.object(ap, "release_del") as rd:
            ap.retry_pending_youtube(
                pend, notes.append, y=FakeYT(),
                ig=lambda i: "Instagram posted ✅",
                fb=lambda i: "Facebook skipped (not set)",
                download=lambda i: "/tmp/v.mp4",
                upload=lambda y, p, t, d, tags: "newvid1")
        self.assertEqual(pend, {})             # done, entry dropped
        self.assertEqual(it["youtube_id"], "newvid1")
        self.assertIn("public", notes[0])
        self.assertIn("Instagram posted", notes[0])
        rd.assert_called_once()

    def test_retry_still_limited_keeps_entry_silent(self):
        notes = []
        it = item(approved=True, ig_done=True, fb_done=True)
        pend = {"k": it}
        ap.retry_pending_youtube(
            pend, notes.append, y=FakeYT(),
            download=lambda i: "/tmp/v.mp4",
            upload=mock.Mock(side_effect=Exception("uploadLimitExceeded")))
        self.assertIn("k", pend)
        self.assertEqual(notes, [])            # no spam on failure
        self.assertGreaterEqual(it["retry"]["attempts"], 1)

    def test_unapproved_never_retried(self):
        notes = []
        pend = {"k": item(approved=False)}
        ap.retry_pending_youtube(
            pend, notes.append, y=FakeYT(),
            download=lambda i: "/tmp/v.mp4",
            upload=lambda *a: "should-not-happen")
        self.assertIsNone(pend["k"]["youtube_id"])
        self.assertEqual(notes, [])

    def test_private_draft_publish_all(self):
        notes = []
        it = item(youtube_id="vid9", youtube_pending_retry=False)
        with mock.patch.object(ap, "release_del"):
            done = ap.publish(
                "vid9", it, notes.append, y=FakeYT(),
                ig=lambda i: "Instagram posted ✅",
                fb=lambda i: "Facebook posted ✅")
        self.assertTrue(done)
        self.assertIn("YouTube: public", notes[0])

    def test_reject_null_youtube(self):
        notes = []
        with mock.patch.object(ap, "release_del") as rd:
            self.assertTrue(ap.reject("k", item(), notes.append,
                                      y=FakeYT()))
        rd.assert_called_once()
        self.assertIn("Rejected", notes[0])


if __name__ == "__main__":
    unittest.main()


class TestDraftNeverLosesVideo(unittest.TestCase):
    def test_upload_limit_still_sends_telegram_draft(self):
        import json
        import tempfile
        sent = {}
        saved = {}

        class Resp:
            def raise_for_status(self):
                pass

        def fake_post(url, data=None, files=None, timeout=None):
            sent["caption"] = data["caption"]
            sent["markup"] = data["reply_markup"]
            return Resp()

        with tempfile.TemporaryDirectory() as d:
            script = os.path.join(d, "script.json")
            video = os.path.join(d, "out.mp4")
            json.dump({"title": "Black Panther x WAKANDA",
                       "description": "edit", "tags": ["marvel"]},
                      open(script, "w"))
            open(video, "wb").write(b"x" * 1000)
            env = {"TG_CHAT_ID": "1", "TG_TOKEN": "t",
                   "GITHUB_REPOSITORY": "bhajhonny/autoshorts"}
            with mock.patch.dict(os.environ, env), \
                    mock.patch.object(
                        dn, "yt",
                        side_effect=Exception("400 uploadLimitExceeded")), \
                    mock.patch.object(
                        dn, "host_release_asset",
                        return_value=("pending-k", "https://x/out.mp4")), \
                    mock.patch.object(dn, "load", return_value={}), \
                    mock.patch.object(
                        dn, "save",
                        side_effect=lambda p, o: saved.update(o)), \
                    mock.patch.object(dn, "telegram_copy",
                                      return_value=video), \
                    mock.patch.object(dn.requests, "post", fake_post):
                key = dn.main([script, video])
        entry = saved[key]
        self.assertIsNone(entry["youtube_id"])
        self.assertTrue(entry["youtube_pending_retry"])
        self.assertIn("upload limit", entry["upload_error"])
        self.assertIn("YouTube upload pending", sent["caption"])
        self.assertIn("Publish → YouTube + Instagram", sent["caption"])
        self.assertIn("ok:" + key, sent["markup"])
        self.assertEqual(sent["caption"].splitlines().count(
            "Repo: bhajhonny/autoshorts"), 1)
        self.assertLessEqual(len(sent["caption"]), 1024)
