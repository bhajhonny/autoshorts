"""Uploads the finished video to YouTube as PRIVATE, hosts a copy for Instagram, and asks you on Telegram. Nothing is public yet."""
import sys, os, json, subprocess, uuid, requests
sys.path.insert(0, os.path.dirname(__file__))
from common import yt, tg, load, save, with_repo_caption
from googleapiclient.http import MediaFileUpload

script, video = sys.argv[1], sys.argv[2]
s = json.load(open(script))
title = s["title"][:95]; desc = s["description"] + "\n\n#shorts #story #animation"; tags = s.get("tags", [])
y = yt()
req = y.videos().insert(part="snippet,status", body={"snippet": {"title": title, "description": desc, "tags": tags, "categoryId": "24"},
      "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False}},
      media_body=MediaFileUpload(video, chunksize=-1, resumable=True, mimetype="video/mp4"))
r = None
while r is None: _, r = req.next_chunk()
vid = r["id"]
# copy for Instagram (needs a public URL) -> GitHub release asset on this (public) repo
tag = "pending-" + vid
subprocess.run(["gh", "release", "create", tag, video, "--title", tag, "--notes", "pending approval", "--prerelease"], check=True)
url = f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/releases/download/{tag}/{os.path.basename(video)}"
small = "/tmp/tg.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", "scale=540:-2", "-c:v", "libx264", "-b:v", "900k", "-c:a", "aac", "-b:a", "96k", small], check=True)
chat = os.environ["TG_CHAT_ID"]
requests.post(f"https://api.telegram.org/bot{os.environ['TG_TOKEN']}/sendVideo", data={"chat_id": chat, "caption": with_repo_caption(f"{title}\n\n{desc[:300]}\n\nPrivate on YouTube: https://studio.youtube.com/video/{vid}/edit", 1024),
    "reply_markup": json.dumps({"inline_keyboard": [[{"text": "✅ Publish", "callback_data": "ok:" + vid}, {"text": "❌ Reject", "callback_data": "no:" + vid}]]})},
    files={"video": open(small, "rb")}, timeout=300).raise_for_status()
p = load("state/pending.json", {}); p[vid] = {"title": title, "desc": desc, "url": url, "tag": tag}; save("state/pending.json", p)
print("drafted", vid)
