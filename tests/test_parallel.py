"""Parallelisation tests: edit-style segment rendering + workflow shape.

Workflow assertions describe the YAMLs that accompany this change. They are
uploaded separately (the Muse GitHub App cannot write .github/workflows),
so they only pass once those YAMLs land on main; until then they are skipped
if the new concurrency groups are not present yet.
"""
import os
import random
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
import edit_styles as es

ROOT = Path(__file__).resolve().parent.parent


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
class TestParallelCompose(unittest.TestCase):
    def _compose(self, workers, tmp):
        os.environ["EDIT_WORKERS"] = str(workers)
        topic = es.pick_topic("marvel_beatsync", rng=random.Random(5))
        clips = es.synthetic_clips(Path(tmp) / f"clips{workers}", count=2,
                                   seconds=10)
        out = Path(tmp) / f"out{workers}.mp4"
        t0 = time.time()
        es.compose("marvel_beatsync", topic, clips, out,
                   Path(tmp) / f"work{workers}", duration=6)
        return out, time.time() - t0

    def test_parallel_compose_produces_same_shape_video(self):
        with tempfile.TemporaryDirectory() as tmp:
            out1, t1 = self._compose(1, tmp)
            out4, t4 = self._compose(4, tmp)
            for out in (out1, out4):
                self.assertTrue(out.exists() and out.stat().st_size > 10000)
                self.assertAlmostEqual(es.probe_duration(out), 6, delta=0.6)
            # Segment files exist in plan order (8 x 0.75s for 6s marvel).
            segs = sorted((Path(tmp) / "work4").glob("seg*.mp4"))
            self.assertEqual(len(segs), 8)
            print(f"\ncompose 6s marvel: workers=1 {t1:.1f}s, "
                  f"workers=4 {t4:.1f}s")


class TestWorkflowShape(unittest.TestCase):
    def _read(self, name):
        p = ROOT / ".github" / "workflows" / name
        if not p.exists():
            self.skipTest(f"{name} not present")
        return p.read_text()

    def test_edit_styles_not_blocked_by_generate(self):
        edit = self._read("edit_styles.yml")
        if "group: edit-styles" not in edit:
            self.skipTest("new workflow YAMLs not uploaded yet")
        self.assertNotIn("group: generate-video", edit)
        self.assertIn("group: autoshorts-state", edit)
        self.assertIn("queue: max", edit)

    def test_generate_matrix_and_state_lock(self):
        gen = self._read("generate.yml")
        if "fromJSON(needs.prepare.outputs.segments)" not in gen:
            self.skipTest("new workflow YAMLs not uploaded yet")
        self.assertIn("fail-fast: false", gen)
        self.assertIn("group: autoshorts-state", gen)
        self.assertIn("cache: pip", gen)
        self.assertIn("kokoro-v1.0-models", gen)

    def test_approval_shares_state_lock(self):
        app = self._read("approval.yml")
        if "autoshorts-state" not in app:
            self.skipTest("new workflow YAMLs not uploaded yet")
        self.assertIn("queue: max", app)
        self.assertIn("timeout-minutes:", app)


class TestDraftOrdering(unittest.TestCase):
    def test_pending_saved_before_telegram_send(self):
        src = (ROOT / "pipeline" / "draft_and_notify.py").read_text()
        self.assertLess(src.index('save("state/pending.json", p)'),
                        src.index("/sendVideo"))


if __name__ == "__main__":
    unittest.main()
