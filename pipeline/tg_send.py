"""Send EVERY result to Telegram: the video (compressed to fit 50 MB), the story/script file, or an error message with the log tail.
Usage:
  python pipeline/tg_send.py --title "AutoShorts" --status success --video out.mp4 --script script.json
  python pipeline/tg_send.py --title "Hanuman Studio" --status failure --run-dir "hanuman_runs/*"
Env: TG_TOKEN, TG_CHAT_ID (GitHub secrets). Optional: RUN_URL (link to the Actions run)."""
import argparse, glob, json, os, subprocess, sys, tempfile

TOKEN, CHAT = os.environ.get("TG_TOKEN", "").strip(), os.environ.get("TG_CHAT_ID", "").strip()
LIMIT = 48 * 1024 * 1024
API = "https://api.telegram.org/bot%s/" % TOKEN

REPO_LINE = "Repo: bhajhonny/autoshorts"

def with_repo_caption(text="", limit=1024):
    """Append the exact repo line to a Telegram caption/message.

    Idempotent: existing repo lines are removed first, so applying this
    twice (or to text that already names the repo) yields one line.
    Other text is truncated so the result fits ``limit`` (1024 for
    captions, 4096 for text messages); the repo line is never dropped.
    """
    body = "" if text is None else str(text).strip()
    body = "\n".join(line for line in body.splitlines()
                      if line.strip() != REPO_LINE).strip()
    if not body:
        return REPO_LINE
    room = limit - len(REPO_LINE) - 2  # blank line before the repo line
    if room <= 0:
        return REPO_LINE
    return body[:room].rstrip() + "\n\n" + REPO_LINE


def curl(method, fields, files=None):
    # Every Telegram caption/text leaving through here names the repo.
    fields = dict(fields)
    if fields.get("caption") is not None:
        fields["caption"] = with_repo_caption(fields["caption"], 1024)
    if fields.get("text") is not None:
        fields["text"] = with_repo_caption(fields["text"], 4096)
    cmd = ["curl", "-s", "--max-time", "600", "-X", "POST", API + method]
    for k, v in fields.items(): cmd += ["--form-string", "%s=%s" % (k, v)]
    for k, p in (files or {}).items(): cmd += ["-F", "%s=@%s" % (k, p)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    try: ok = json.loads(r.stdout).get("ok")
    except Exception: ok = False
    if not ok: print("telegram error:", r.stdout[:300], r.stderr[:200])
    return ok

def message(text):
    return curl("sendMessage", {"chat_id": CHAT, "text": text, "disable_web_page_preview": "true"})

def duration(p):
    try: return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip())
    except Exception: return 0

def fit(p):
    if os.path.getsize(p) <= LIMIT: return p
    d = max(1.0, duration(p)); kbps = int(LIMIT * 8 * 0.9 / d / 1000) - 128
    out = os.path.join(tempfile.mkdtemp(), "tg.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-c:v", "libx264", "-b:v", "%dk" % max(300, kbps), "-maxrate", "%dk" % max(400, kbps * 2),
                    "-bufsize", "%dk" % max(800, kbps * 4), "-preset", "veryfast", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", out], check=False)
    return out if os.path.exists(out) else p

def send_video(p, caption):
    q = fit(p)
    # document keeps full quality for you to upload; also try an inline-playable video
    ok = curl("sendDocument", {"chat_id": CHAT, "caption": caption}, {"document": q})
    return ok

def tail(p, n=25):
    try: return "".join(open(p, encoding="utf-8", errors="replace").readlines()[-n:])
    except Exception: return ""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", default="AutoShorts"); ap.add_argument("--status", default="success")
    ap.add_argument("--video"); ap.add_argument("--script"); ap.add_argument("--run-dir"); ap.add_argument("--log")
    a = ap.parse_args()
    if not TOKEN or not CHAT: print("TG_TOKEN / TG_CHAT_ID missing: add them as repository secrets"); return
    url = os.environ.get("RUN_URL", "")
    video, script, log = a.video, a.script, a.log
    if a.run_dir:
        dirs = sorted(glob.glob(a.run_dir))
        if dirs:
            d = dirs[-1]; video = video or os.path.join(d, "final.mp4"); script = script or os.path.join(d, "script.json"); log = log or os.path.join(d, "run.log")
            clips = sorted(glob.glob(os.path.join(d, "clips", "scene_*.mp4")))
        else: clips = []
    else: clips = []
    title, desc = a.title, ""
    if script and os.path.exists(script):
        try:
            s = json.load(open(script, encoding="utf-8")); title = s.get("title") or title
            desc = s.get("description") or s.get("hook") or ""
        except Exception: pass
    cap = ("%s\n\n%s\n\n%s" % (title, desc, url)).strip()
    sent = False
    if video and os.path.exists(video): sent = send_video(video, cap)
    elif clips:
        message("%s: the full video was not made, sending the %d finished clips" % (a.title, len(clips)))
        for c in clips[:10]: sent = send_video(c, "%s - %s" % (a.title, os.path.basename(c))) or sent
    if script and os.path.exists(script): curl("sendDocument", {"chat_id": CHAT, "caption": "Script / narration: " + title}, {"document": script})
    if not sent or a.status != "success":
        msg = "%s: %s\n%s" % (a.title, "no video was produced" if not sent else "finished with problems", url)
        t = tail(log) if log else ""
        if t: msg += "\n\nLast log lines:\n" + t
        message(msg)

if __name__ == "__main__": main()
