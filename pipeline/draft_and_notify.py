"""Uploads the finished video to YouTube as PRIVATE, hosts a copy for Instagram, and asks you on Telegram. Nothing is public yet."""
import sys, os, json, subprocess, requests
sys.path.insert(0, os.path.dirname(__file__))
from common import yt, tg, load, save, require_env
from googleapiclient.http import MediaFileUpload

if len(sys.argv) < 3:
    raise SystemExit("Usage: python pipeline/draft_and_notify.py <script.json> <video.mp4>")
script, video = sys.argv[1], sys.argv[2]
if not os.path.exists(script):
    raise SystemExit(f"Script file not found: {script}")
if not os.path.exists(video):
    raise SystemExit(f"Video file not found: {video}")
chat = require_env("TG_CHAT_ID")
tg_token = require_env("TG_TOKEN")
repo = require_env("GITHUB_REPOSITORY")

with open(script, encoding="utf-8") as f:
    s = json.load(f)
title = (s.get("title") or "Untitled")[:95]
desc = (s.get("description") or "") + "\n\n#shorts #story #animation"
tags = s.get("tags", [])
y = yt()
req = y.videos().insert(part="snippet,status",
      body={"snippet": {"title": title, "description": desc, "tags": tags, "categoryId": "24"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False}},
      media_body=MediaFileUpload(video, chunksize=-1, resumable=True, mimetype="video/mp4"))
r = None
while r is None:
    _, r = req.next_chunk()
vid = r["id"]
# copy for Instagram (needs a public URL) -> GitHub release asset on this (public) repo
tag = "pending-" + vid
subprocess.run(["gh", "release", "create", tag, video, "--title", tag,
                "--notes", "pending approval", "--prerelease"], check=True)
url = f"https://github.com/{repo}/releases/download/{tag}/{os.path.basename(video)}"
small = "/tmp/tg.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", "scale=540:-2",
                "-c:v", "libx264", "-preset", "veryfast", "-b:v", "900k", "-c:a", "aac", "-b:a", "96k", small], check=True)
caption = f"{title}\n\n{desc[:300]}\n\nPrivate on YouTube: https://studio.youtube.com/video/{vid}/edit"
# Record the pending draft BEFORE asking on Telegram. Previously pending.json
# was written after sendVideo, so a fast Publish/Reject tap could be polled by
# approvals.py before the entry existed; approvals.py then advanced the offset
# past that tap and the approval was lost. If sendVideo fails, the orphan
# entry just points at a private draft that is never published.
p = load("state/pending.json", {})
p[vid] = {"title": title, "desc": desc, "url": url, "tag": tag}
save("state/pending.json", p)
with open(small, "rb") as fh:
    requests.post(f"https://api.telegram.org/bot{tg_token}/sendVideo",
        data={"chat_id": chat, "caption": caption[:1000],
              "reply_markup": json.dumps({"inline_keyboard": [[
                  {"text": "✅ Publish", "callback_data": "ok:" + vid},
                  {"text": "❌ Reject", "callback_data": "no:" + vid}]]})},
        files={"video": fh}, timeout=300).raise_for_status()
print("drafted", vid)
