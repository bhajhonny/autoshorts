"""Central-poller routing: movies-view- (mw) taps dispatch cross-repo,
legacy autoshorts ok:/no: callbacks keep working unchanged."""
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


class FakeResp:
    def __init__(self, status_code, text=""):
        self.status_code = status_code
        self.text = text


class TestParseMwCallback(unittest.TestCase):
    def test_publish_and_reject(self):
        self.assertEqual(ap.parse_mw_callback("1:p:mw:9f3ac21bd407"),
                         ("publish", "9f3ac21bd407"))
        self.assertEqual(ap.parse_mw_callback("1:r:mw:9f3ac21bd407"),
                         ("reject", "9f3ac21bd407"))

    def test_legacy_and_unknown_are_not_mw(self):
        for data in ("ok:abc123", "no:abc123", "1:p:mv:abc", "1:x:mw:abc",
                     "1:p:mw:", "1:p:mw:a b", "", None, "publish"):
            self.assertIsNone(ap.parse_mw_callback(data), data)


class TestDispatchMoviesView(unittest.TestCase):
    def test_payload_and_headers(self):
        post = mock.Mock(return_value=FakeResp(204))
        notes = []
        ok = ap.dispatch_movies_view("publish", "d1", notes.append,
                                     post=post, pat="tok")
        self.assertTrue(ok)
        self.assertEqual(notes, [])  # success is silent on Telegram
        url = post.call_args[0][0]
        kw = post.call_args[1]
        self.assertEqual(
            url,
            "https://api.github.com/repos/bhajhonny/movies-view-/dispatches")
        self.assertEqual(kw["json"], {
            "event_type": "approval-action",
            "client_payload": {"action": "publish", "draft_id": "d1"}})
        self.assertEqual(kw["headers"]["Authorization"], "Bearer tok")

    def test_missing_pat_notifies_and_does_not_post(self):
        post = mock.Mock()
        notes = []
        with mock.patch.dict(os.environ, {}, clear=True):
            ok = ap.dispatch_movies_view("reject", "d2", notes.append,
                                         post=post)
        self.assertFalse(ok)
        post.assert_not_called()
        self.assertEqual(len(notes), 1)
        self.assertIn("DISPATCH_PAT", notes[0])

    def test_http_failure_notifies_without_token(self):
        post = mock.Mock(return_value=FakeResp(404, "Not Found"))
        notes = []
        ok = ap.dispatch_movies_view("publish", "d3", notes.append,
                                     post=post, pat="secret-tok")
        self.assertFalse(ok)
        self.assertIn("404", notes[0])
        self.assertNotIn("secret-tok", notes[0])

    def test_network_error_notifies(self):
        post = mock.Mock(side_effect=RuntimeError("boom"))
        notes = []
        ok = ap.dispatch_movies_view("publish", "d4", notes.append,
                                     post=post, pat="tok")
        self.assertFalse(ok)
        self.assertEqual(len(notes), 1)


class TestHandleCallback(unittest.TestCase):
    def test_mw_tap_dispatches_and_leaves_pending_alone(self):
        pend = {"k": {"title": "T"}}
        dispatch = mock.Mock(return_value=True)
        answers = []
        ap.handle_callback("1:p:mw:draft9", pend, lambda t: None,
                           answer=lambda: answers.append(1),
                           dispatch=dispatch)
        dispatch.assert_called_once()
        self.assertEqual(dispatch.call_args[0][:2], ("publish", "draft9"))
        self.assertEqual(answers, [1])
        self.assertEqual(pend, {"k": {"title": "T"}})

    def test_legacy_publish_unchanged(self):
        pend = {"vid1": {"title": "T", "youtube_id": "vid1"}}
        publish_fn = mock.Mock(return_value=True)
        reject_fn = mock.Mock()
        answers = []
        ap.handle_callback("ok:vid1", pend, lambda t: None,
                           answer=lambda: answers.append(1),
                           publish_fn=publish_fn, reject_fn=reject_fn)
        publish_fn.assert_called_once()
        reject_fn.assert_not_called()
        self.assertEqual(answers, [1])
        self.assertEqual(pend, {})  # done -> dropped, as before

    def test_legacy_reject_keeps_entry_when_not_done(self):
        pend = {"vid2": {"title": "T"}}  # legacy: no youtube_id field
        reject_fn = mock.Mock(return_value=False)
        ap.handle_callback("no:vid2", pend, lambda t: None,
                           answer=lambda: None, reject_fn=reject_fn)
        reject_fn.assert_called_once()
        # legacy youtube_id backfilled from key, entry kept
        self.assertEqual(pend["vid2"]["youtube_id"], "vid2")

    def test_unknown_callback_never_rejects(self):
        pend = {"k": {"title": "T"}}
        publish_fn, reject_fn = mock.Mock(), mock.Mock()
        answers = []
        ap.handle_callback("1:p:zz:k", pend, lambda t: None,
                           answer=lambda: answers.append(1),
                           publish_fn=publish_fn, reject_fn=reject_fn)
        publish_fn.assert_not_called()
        reject_fn.assert_not_called()
        self.assertEqual(answers, [1])
        self.assertIn("k", pend)

    def test_legacy_unknown_key_is_noop(self):
        pend = {}
        publish_fn = mock.Mock()
        ap.handle_callback("ok:missing", pend, lambda t: None,
                           answer=lambda: None, publish_fn=publish_fn)
        publish_fn.assert_not_called()


if __name__ == "__main__":
    unittest.main()
