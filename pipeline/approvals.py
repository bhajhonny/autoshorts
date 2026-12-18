"""Run every ~10 min: reads your Telegram taps. Publish -> YouTube public + Instagram Reel (+ Facebook Page video if FB_PAGE_ID/FB_PAGE_ACCESS_TOKEN set). Reject -> deletes everything."""
import sys, os, time, subprocess, requests
sys.path.insert(0, os.path.dirname(__file__))
from common import yt, tg, load, save, require_env

CHAT_ID = require_env("TG_CHAT_ID")
require_env("TG_TOKEN")

pend = load("state/pending.json", {})
off = load("state/offset.json", {"o": 0}).get("o", 0)
try:
    ups = tg("getUpdates", offset=off, timeout=0).get("result", [])
except Exception as e:
    # e.g. 409 Conflict if another workflow/bot instance is polling getUpdates.
    raise SystemExit(f"Telegram getUpdates failed ({e}). Check TG_TOKEN is valid and "
                     "that no other workflow/repo is polling the same bot.")

def release_del(tag):
    if tag:
        subprocess.run(["gh", "release", "delete", tag, "--cleanup-tag", "-y"], check=False)

def instagram(item):
    tok, ig = os.environ.get("IG_TOKEN", "").strip(), os.environ.get("IG_USER_ID", "").strip()
    if not tok or not ig or tok == "...":
        return "Instagram skipped (no IG_TOKEN / IG_USER_ID set)"
    g = "https://graph.facebook.com/v21.0"
    c = requests.post(f"{g}/{ig}/media", data={"media_type": "REELS", "video_url": item.get("url", ""),
                      "caption": item.get("title", "") + "\n\n" + item.get("desc", ""),
                      "access_token": tok}, timeout=60).json()
    if "id" not in c:
        return f"Instagram failed: {c}"
    for _ in range(40):
        st = requests.get(f"{g}/{c['id']}", params={"fields": "status_code", "access_token": tok},
                          timeout=60).json().get("status_code")
        if st == "FINISHED":
            break
        if st == "ERROR":
            return "Instagram processing error"
        time.sleep(15)
    p = requests.post(f"{g}/{ig}/media_publish", data={"creation_id": c["id"], "access_token": tok},
                      timeout=60).json()
    return "Instagram posted" if "id" in p else f"Instagram failed: {p}"

def facebook(item):
    """Optional Facebook Page upload, gated on FB_PAGE_ID + FB_PAGE_ACCESS_TOKEN.

    Skips gracefully (clear Telegram message) when unset -- Bharat has not
    provided these yet. Uses the hosted release-asset URL, same as Instagram.
    """
    page = os.environ.get("FB_PAGE_ID", "").strip()
    tok = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()
    if not page or not tok or tok == "...":
        return "Facebook skipped (FB_PAGE_ID / FB_PAGE_ACCESS_TOKEN not set)"
    try:
        r = requests.post(
            f"https://graph.facebook.com/v21.0/{page}/videos",
            data={"file_url": item.get("url", ""),
                  "title": item.get("title", ""),
                  "description": item.get("desc", ""),
                  "access_token": tok}, timeout=300).json()
    except Exception as e:
        return f"Facebook failed: {str(e)[:120]}"
    return "Facebook posted" if "id" in r else f"Facebook failed: {r}"


for u in ups:
    try:
        off = u["update_id"] + 1
        cb = u.get("callback_query") or {}
        msg = cb.get("message") or {}
        chat = (msg.get("chat") or {}).get("id")
        data = cb.get("data") or ""
        if chat is None or str(chat) != CHAT_ID or ":" not in data:
            continue
        act, vid = data.split(":", 1)
        item = pend.pop(vid, None)
        tg("answerCallbackQuery", callback_query_id=cb["id"])
        if not item:
            continue
        y = yt()
        if act == "ok":
            try:
                y.videos().update(part="status", body={"id": vid, "status": {
                    "privacyStatus": "public", "selfDeclaredMadeForKids": False}}).execute()
                res = "YouTube: public ✅"
            except Exception as e:
                res = (f"YouTube could not go public via API ({str(e)[:80]}). "
                       f"Open https://studio.youtube.com/video/{vid}/edit and set Visibility to Public.")
            res += "\n" + instagram(item)
            res += "\n" + facebook(item)
        else:
            try:
                y.videos().delete(id=vid).execute()
            except Exception:
                pass
            res = "Rejected and deleted."
        release_del(item.get("tag"))
        tg("sendMessage", chat_id=CHAT_ID, text=f"{item.get('title', vid)}\n{res}")
    except Exception as e:
        # One bad update must not crash the run or block offset saving,
        # otherwise the same update re-crashes every scheduled run.
        print("skipping update due to error:", repr(e)[:200])

save("state/pending.json", pend)
save("state/offset.json", {"o": off})
