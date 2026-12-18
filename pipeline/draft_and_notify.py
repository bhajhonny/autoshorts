"""Draft a finished video and ask Bharat on Telegram. Nothing public yet.

Resilient flow (edit-styles #3 lesson): a YouTube uploadLimitExceeded
used to crash this script before Telegram was ever sent and the video
was lost. Now:
  1. Try YouTube PRIVATE upload; failure (limit/quota/auth) is recorded,
     never fatal.
  2. Host a copy as a GitHub release asset (Instagram/Facebook source
     and the file approvals.py re-uploads to YouTube on retry).
  3. Save pending state BEFORE Telegram (youtube_id may be null, with
     retry info), then always send the video to Telegram with
     Publish/Reject buttons and a caption naming the platforms.
On Publish, approvals.py retries YouTube; if the limit is still hit
it publishes Instagram only (Bharat's final rule), keeps YouTube
pending-retry, and retries YouTube on later runs until it succeeds
(Facebook, if configured, publishes then).
"""
import sys, os, json, time, hashlib, subprocess, requests
sys.path.insert(0, os.path.dirname(__file__))
from common import yt, tg, load, save, require_env, with_repo_caption


def classify_upload_error(e):
    """Short human reason for a YouTube upload failure."""
    text = str(e)
    low = text.lower()
    if "uploadlimitexceeded" in low or "upload limit" in low:
        return "YouTube daily upload limit reached (uploadLimitExceeded)"
    if "quota" in low:
        return "YouTube API quota exceeded"
    if any(k in low for k in ("unauthorized", "invalid_grant", "401",
                              "403", "auth")):
        return f"YouTube auth error: {text[:120]}"
    return f"YouTube upload failed: {text[:160]}"


def upload_youtube_private(y, video, title, desc, tags):
    """Resumable private upload -> video id. Raises on failure."""
    from googleapiclient.http import MediaFileUpload
    req = y.videos().insert(
        part="snippet,status",
        body={"snippet": {"title": title, "description": desc,
                          "tags": tags, "categoryId": "24"},
              "status": {"privacyStatus": "private",
                         "selfDeclaredMadeForKids": False}},
        media_body=MediaFileUpload(video, chunksize=-1, resumable=True,
                                   mimetype="video/mp4"))
    r = None
    while r is None:
        _, r = req.next_chunk()
    return r["id"]


def make_pending_key(title, video):
    seed = f"{title}|{os.path.basename(video)}|{time.time()}"
    return "p" + hashlib.sha1(seed.encode()).hexdigest()[:16]


def platforms_text():
    plats = ["YouTube", "Instagram"]
    if os.environ.get("FB_PAGE_ID", "").strip() and \
            os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip():
        plats.append("Facebook")
    return " + ".join(plats)


def build_caption(title, desc, vid, upload_error):
    lines = [title, "", desc[:300], ""]
    if vid:
        lines.append(f"Private on YouTube: "
                     f"https://studio.youtube.com/video/{vid}/edit")
    else:
        lines.append(f"⚠️ YouTube upload pending: {upload_error}. "
                     "Video is saved; nothing is public yet.")
    lines.append(f"✅ Publish → {platforms_text()}"
                 + ("" if vid else
                    " (YouTube retried on Publish; if the limit is "
                    "still exceeded, Instagram only + Telegram, "
                    "YouTube saved and retried automatically)"))
    lines.append("❌ Reject → delete draft")
    return with_repo_caption("\n".join(lines), 1024)


def host_release_asset(key, video, repo, run=subprocess.run):
    """GitHub release asset copy -> (tag, url) or (tag, '') on failure."""
    tag = "pending-" + key
    try:
        run(["gh", "release", "create", tag, video, "--title", tag,
             "--notes", "pending approval", "--prerelease"], check=True)
        return tag, (f"https://github.com/{repo}/releases/download/"
                     f"{tag}/{os.path.basename(video)}")
    except Exception as e:
        print(f"release host failed ({e}); Telegram copy still sent")
        return tag, ""


def telegram_copy(video, run=subprocess.run):
    """Small Telegram-friendly copy; falls back to the original file."""
    small = "/tmp/tg.mp4"
    try:
        run(["ffmpeg", "-v", "error", "-y", "-i", video,
             "-vf", "scale=540:-2", "-c:v", "libx264",
             "-preset", "veryfast", "-b:v", "900k",
             "-c:a", "aac", "-b:a", "96k", small], check=True)
        return small
    except Exception as e:
        print(f"telegram compress failed ({e}); sending original")
        return video


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 2:
        raise SystemExit("Usage: python pipeline/draft_and_notify.py "
                         "<script.json> <video.mp4>")
    script, video = argv[0], argv[1]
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

    # 1) YouTube private upload -- failure recorded, never fatal.
    vid, upload_error = None, ""
    try:
        vid = upload_youtube_private(yt(), video, title, desc, tags)
    except Exception as e:
        upload_error = classify_upload_error(e)
        print(f"[draft] {upload_error}; Telegram-only draft")

    key = vid or make_pending_key(title, video)

    # 2) Hosted copy for Instagram/Facebook + YouTube retry source.
    tag, url = host_release_asset(key, video, repo)

    # 3) Pending state BEFORE Telegram, so a fast tap is never lost.
    p = load("state/pending.json", {})
    p[key] = {"title": title, "desc": desc, "tags": tags, "url": url,
              "tag": tag, "youtube_id": vid,
              "youtube_pending_retry": vid is None,
              "upload_error": upload_error,
              "retry": {"attempts": 0 if vid else 1,
                        "last_error": upload_error},
              "approved": False, "ig_done": False, "fb_done": False,
              "video_name": os.path.basename(video),
              "created": int(time.time())}
    save("state/pending.json", p)

    # 4) Always Telegram with Publish/Reject.
    small = telegram_copy(video)
    caption = with_repo_caption(
        build_caption(title, desc, vid, upload_error), 1024)
    with open(small, "rb") as fh:
        requests.post(
            f"https://api.telegram.org/bot{tg_token}/sendVideo",
            data={"chat_id": chat, "caption": caption,
                  "reply_markup": json.dumps({"inline_keyboard": [[
                      {"text": "✅ Publish", "callback_data": "ok:" + key},
                      {"text": "❌ Reject",
                       "callback_data": "no:" + key}]]})},
            files={"video": fh}, timeout=300).raise_for_status()
    print("drafted", key, "youtube_id", vid or "pending-retry")
    return key


if __name__ == "__main__":
    main()
