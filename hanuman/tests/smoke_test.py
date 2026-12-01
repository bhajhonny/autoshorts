"""Offline end-to-end test:  python -m hanuman.tests.smoke_test   (from the autoshorts folder)
Checks: script JSON, keyframes, hybrid routing, 2-account rotation on 429, polling, resume, ffmpeg stitch."""
import json, os, sys, tempfile
from . import mock_server

srv = mock_server.start()
base = f"http://127.0.0.1:{srv.server_port}"
os.environ.update(XAI_BASE_URL=base, GEMINI_BASE_URL=base, XAI_API_KEY="xai-ONE", XAI_API_KEY_2="xai-TWO",
                  GEMINI_API_KEY="gem-ONE", GEMINI_API_KEY_2="gem-TWO", HANUMAN_POLL_SECONDS="0.1",
                  HANUMAN_OUT=tempfile.mkdtemp(prefix="hrun_"))
from hanuman import studio  # noqa: E402  (after env is set)

cfg = studio.Config(topic="Bal Hanuman sweeps the temple", provider="hybrid", scenes=4, duration=4)
d = studio.run(cfg)
m = json.load(open(os.path.join(d, "manifest.json")))
print(json.dumps({"status": m["status"], "scenes": [(s["id"], s["status"], s.get("provider"), s.get("meta", {}).get("key")) for s in m["scenes"]], "final": m["final"]}, indent=1))
S = mock_server.STATE["hits"]
assert m["status"] == "done", m
assert {s["provider"] for s in m["scenes"]} == {"grok", "gemini"}, "hybrid should use both providers"
assert S.get(("grok_video", "xai-TWO"), 0) >= 1, "second Grok account should take over after 429"
assert os.path.getsize(os.path.join(d, "final.mp4")) > 1000
assert os.path.exists(os.path.join(d, "script.json")) and len(os.listdir(os.path.join(d, "keyframes"))) == 4
sc = json.load(open(os.path.join(d, "script.json")))["scenes"][0]
assert "golden-bronze" in sc["prompts"]["video_grok"] and "<IMAGE_" in sc["prompts"]["video_grok"]

# resume: delete one clip, rerun -> only that scene is generated again
before = sum(v for (t, _), v in S.items() if t in ("grok_video", "gem_video"))
os.remove(os.path.join(d, "clips", "scene_02.mp4"))
studio.run(cfg, run_dir=d, resume=True)
after = sum(v for (t, _), v in S.items() if t in ("grok_video", "gem_video"))
assert after - before == 1, f"resume regenerated {after - before} clips"
print("ALL OK")
