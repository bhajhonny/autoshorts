"""Every Telegram caption/message must name the repo exactly once."""
import os
import sys
import unittest
import urllib.parse
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
for mod in ("google.oauth2.credentials", "google.auth.transport.requests",
            "googleapiclient.discovery", "googleapiclient.http",
            "google.oauth2", "google.auth.transport", "googleapiclient"):
    sys.modules.setdefault(mod, mock.MagicMock())
import approvals as ap
import common
import draft_and_notify as dn
import tg_send

REPO = "Repo: bhajhonny/autoshorts"


def assert_repo_once(case, text, limit):
    case.assertLessEqual(len(text), limit)
    case.assertEqual(text.splitlines().count(REPO), 1, text)
    case.assertTrue(text.endswith(REPO), text)


class TestHelper(unittest.TestCase):
    def test_appends_exact_line(self):
        self.assertEqual(common.with_repo_caption("Hello"),
                         "Hello\n\n" + REPO)
        self.assertEqual(common.with_repo_caption(""), REPO)
        self.assertEqual(common.with_repo_caption(None), REPO)

    def test_idempotent_and_dedupes(self):
        once = common.with_repo_caption("Hello")
        self.assertEqual(common.with_repo_caption(once), once)
        dup = "Hello\n" + REPO + "\n" + REPO
        assert_repo_once(self, common.with_repo_caption(dup), 1024)

    def test_long_caption_truncated_repo_kept(self):
        out = common.with_repo_caption("x" * 5000, 1024)
        assert_repo_once(self, out, 1024)

    def test_long_text_truncated_repo_kept(self):
        out = common.with_repo_caption("y" * 9000, 4096)
        assert_repo_once(self, out, 4096)

    def test_repo_kept_when_already_present_in_long_text(self):
        out = common.with_repo_caption(REPO + "\n" + "z" * 5000, 1024)
        assert_repo_once(self, out, 1024)

    def test_tg_send_helper_matches(self):
        self.assertEqual(tg_send.with_repo_caption("Hi"),
                         common.with_repo_caption("Hi"))
        assert_repo_once(self, tg_send.with_repo_caption("x" * 5000), 1024)


class TestDraftCaption(unittest.TestCase):
    def test_build_caption_names_repo(self):
        for vid, err in ((None, "YouTube daily upload limit reached"),
                         ("abc123", "")):
            cap = dn.build_caption("Title", "desc " * 200, vid, err)
            assert_repo_once(self, cap, 1024)
            self.assertIn("Publish", cap)


class TestCommonTgGuard(unittest.TestCase):
    def capture(self, method, **kw):
        sent = {}

        class Resp:
            def read(self):
                return b'{"ok": true}'

        def fake_urlopen(req, timeout=None):
            sent["data"] = urllib.parse.parse_qs(req.data.decode())
            return Resp()

        with mock.patch.dict(os.environ, {"TG_TOKEN": "t"}), \
                mock.patch.object(common.urllib.request, "urlopen",
                                  fake_urlopen):
            common.tg(method, **kw)
        return sent["data"]

    def test_send_message_names_repo(self):
        data = self.capture("sendMessage", chat_id="1", text="Done ✅")
        assert_repo_once(self, data["text"][0], 4096)

    def test_send_message_long_truncated(self):
        data = self.capture("sendMessage", chat_id="1", text="x" * 9000)
        assert_repo_once(self, data["text"][0], 4096)

    def test_caption_names_repo(self):
        data = self.capture("sendVideo", chat_id="1", caption="c" * 3000)
        assert_repo_once(self, data["caption"][0], 1024)


class TestApprovalsNotify(unittest.TestCase):
    def test_publish_confirmation_names_repo(self):
        sent = []

        def fake_tg(method, **kw):
            if method == "getUpdates":
                return {"result": [{
                    "update_id": 1,
                    "callback_query": {
                        "id": "cb1", "data": "ok:k",
                        "message": {"chat": {"id": 1}}}}]}
            sent.append((method, kw))
            return {"ok": True}

        def fake_publish(key, item, notify):
            notify("Title\nYouTube: public ✅")
            return True

        pend = {"k": {"title": "Title", "youtube_id": "v1"}}
        with mock.patch.dict(os.environ,
                             {"TG_CHAT_ID": "1", "TG_TOKEN": "t"}), \
                mock.patch.object(ap, "tg", fake_tg), \
                mock.patch.object(ap, "publish", fake_publish), \
                mock.patch.object(
                    ap, "load",
                    side_effect=lambda p, d: pend if "pending" in p
                    else {"o": 0}), \
                mock.patch.object(ap, "save"), \
                mock.patch.object(ap, "retry_pending_youtube"):
            ap.main()
        msgs = [kw["text"] for m, kw in sent if m == "sendMessage"]
        self.assertEqual(len(msgs), 1)
        assert_repo_once(self, msgs[0], 4096)


class TestTgSend(unittest.TestCase):
    def capture_fields(self, fn):
        cmds = []

        class R:
            stdout = '{"ok": true}'
            stderr = ""

        def fake_run(cmd, capture_output=None, text=None):
            cmds.append(cmd)
            return R()

        with mock.patch.object(tg_send.subprocess, "run", fake_run):
            fn()
        fields = {}
        cmd = cmds[-1]
        for i, arg in enumerate(cmd):
            if arg == "--form-string":
                k, _, v = cmd[i + 1].partition("=")
                fields[k] = v
        return cmd, fields

    def test_message_names_repo_and_truncates(self):
        cmd, fields = self.capture_fields(
            lambda: tg_send.message("x" * 9000))
        self.assertIn("sendMessage", " ".join(cmd))
        assert_repo_once(self, fields["text"], 4096)

    def test_send_document_caption_names_repo(self):
        with mock.patch.object(tg_send, "fit", return_value="/tmp/v.mp4"):
            cmd, fields = self.capture_fields(
                lambda: tg_send.send_video("/tmp/v.mp4", "c" * 3000))
        assert_repo_once(self, fields["caption"], 1024)

    def test_script_document_caption_names_repo(self):
        # main() sends the script via curl("sendDocument", caption=...)
        _, fields = self.capture_fields(lambda: tg_send.curl(
            "sendDocument",
            {"chat_id": "1", "caption": "Script / narration: T"},
            {"document": "/tmp/s.json"}))
        assert_repo_once(self, fields["caption"], 1024)


if __name__ == "__main__":
    unittest.main()
