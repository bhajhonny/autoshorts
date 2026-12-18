"""CLI: render one edit-style video + script.json for draft_and_notify.py.

Usage:
  python pipeline/make_edit.py --style marvel_beatsync
  python pipeline/make_edit.py --style anime_ranking --topic "Top 9 ..."
  python pipeline/make_edit.py --style positive_villain --topic Thanos
  python pipeline/make_edit.py --style random --synthetic   # local test

Env: EDIT_MUSIC_FILE (licensed track path, optional), EDIT_WATERMARK.
Downloads are cookie-free first (mweb + PO Token via the local bgutil
POT server, then android_vr/web_embedded/tv); YOUTUBE_COOKIES_FILE is
an optional last fallback only. See edit_styles.ytdlp_attempts.
Output defaults out.mp4 + script.json, matching draft_and_notify.py.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from edit_styles import STYLES, build


def main():
    ap = argparse.ArgumentParser()
    # No argparse choices: an invented EDIT_STYLE must fall back (via
    # edit_styles.resolve_style), not crash the run.
    ap.add_argument("--style", default=os.environ.get("EDIT_STYLE", "random"))
    ap.add_argument("--topic", default=os.environ.get("EDIT_TOPIC", ""))
    ap.add_argument("--out", default="out.mp4")
    ap.add_argument("--script", default="script.json")
    ap.add_argument("--workdir", default="edit_work")
    ap.add_argument("--source-clips", nargs="*", default=None,
                    help="use these local clip files instead of downloading")
    ap.add_argument("--synthetic", action="store_true",
                    help="generated test clips (no downloads)")
    ap.add_argument("--music", default=None)
    ap.add_argument("--duration", type=float, default=None)
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args()
    build(a.style, a.topic, a.out, a.script, a.workdir,
          source_clips=a.source_clips, synthetic=a.synthetic,
          music_path=a.music, duration=a.duration, seed=a.seed)


if __name__ == "__main__":
    main()
