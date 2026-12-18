"""Run every ~10 min: reads Bharat's Telegram taps + YouTube retries.

Publish -> YouTube public + Instagram Reel (+ Facebook Page video if
FB_PAGE_ID/FB_PAGE_ACCESS_TOKEN set). Bharat's final rule when the
YouTube upload limit is exceeded: send to Telegram AND publish to
Instagram only; YouTube stays pending-retry and is retried on later
approval runs until it succeeds, then notify (Facebook publishes
then). Reject -> deletes the draft.

Pending entries may have youtube_id=null (draft upload failed, e.g.
uploadLimitExceeded): Publish then retries the upload from the hosted
release-asset copy. Nothing goes public before the Publish tap.
"""
import sys, os, time, subprocess, requests
sys.path.insert(0, os.path.dirname(__file__))
from common import yt, tg, load, save, require_env, with_repo_caption
from draft_and_notify import upload_youtube_private, classify_upload_error


def release_del(tag):
    if tag:
        subprocess.run(["gh", "release", "delete", tag,
                        "--cleanup-tag", "-y"], check=False)


def instagram(item):
    tok, ig = os.environ.get("IG_TOKEN", "").strip(), \
        os.environ.get("IG_USER_ID", "").strip()
    if not tok or not ig or tok == "...":
        return "Instagram skipped (no IG_TOKEN / IG_USER_ID set)"
    if not item.get("url"):
        return "Instagram failed: no hosted video URL"
    g = "https://graph.facebook.com/v21.0"
    c = requests.post(f"{g}/{ig}/media",
                      data={"media_type": "REELS",
                            "video_url": item.get("url", ""),
                            "caption": item.get("title", "") + "\n\n"
                            + item.get("desc", ""),
                            "access_token": tok}, timeout=60).json()
    if "id" not in c:
        return f"Instagram failed: {c}"
    for _ in range(40):
        st = requests.get(f"{g}/{c['id']}",
                          params={"fields": "status_code",
                                  "access_token": tok},
                          timeout=60).json().get("status_code")
        if st == "FINISHED":
            break
        if st == "ERROR":
            return "Instagram processing error"
        time.sleep(15)
    p = requests.post(f"{g}/{ig}/media_publish",
                      data={"creation_id": c["id"], "access_token": tok},
                      timeout=60).json()
    return "Instagram posted ✅" if "id" in p else f"Instagram failed: {p}"


def facebook(item):
    """Optional Facebook Page upload, gated on FB secrets; skips clean."""
    page = os.environ.get("FB_PAGE_ID", "").strip()
    tok = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()
    if not page or not tok or tok == "...":
        return "Facebook skipped (FB_PAGE_ID / FB_PAGE_ACCESS_TOKEN not set)"
    if not item.get("url"):
        return "Facebook failed: no hosted video URL"
    try:
        r = requests.post(
            f"https://graph.facebook.com/v21.0/{page}/videos",
            data={"file_url": item.get("url", ""),
                  "title": item.get("title", ""),
                  "description": item.get("desc", ""),
                  "access_token": tok}, timeout=300).json()
    except Exception as e:
        return f"Facebook failed: {str(e)[:120]}"
    return "Facebook posted ✅" if "id" in r else f"Facebook failed: {r}"


def download_hosted(item, dest="/tmp/retry_upload.mp4"):
    r = requests.get(item["url"], timeout=600)
    r.raise_for_status()
    with open(dest, "wb") as f:
        f.write(r.content)
    return dest


def try_youtube(item, y=None, download=download_hosted,
                upload=upload_youtube_private):
    """Make the video public on YouTube. Returns (ok, message).

    Handles both states: private draft exists (set public) and
    youtube_id=null (re-upload from hosted copy, then set public).
    On failure records retry info on item; caller keeps the entry.
    """
    y = y or yt()
    vid = item.get("youtube_id")
    try:
        if not vid:
            if not item.get("url"):
                raise RuntimeError("no hosted copy to retry upload from")
            path = download(item)
            vid = upload(y, path, item.get("title", "Untitled"),
                         item.get("desc", ""), item.get("tags", []))
            item["youtube_id"] = vid
        y.videos().update(part="status", body={
            "id": vid, "status": {"privacyStatus": "public",
                                  "selfDeclaredMadeForKids": False}}
        ).execute()
    except Exception as e:
        reason = classify_upload_error(e)
        item["youtube_pending_retry"] = True
        item["upload_error"] = reason
        retry = item.setdefault("retry", {"attempts": 0})
        retry["attempts"] = retry.get("attempts", 0) + 1
        retry["last_error"] = reason
        retry["last_try"] = int(time.time())
        return False, f"YouTube pending ⏳ {reason}. Retrying automatically."
    item["youtube_pending_retry"] = False
    item["upload_error"] = ""
    return True, f"YouTube: public ✅ https://youtu.be/{vid}"


def _publish_rest(key, item, lines, ig=instagram, fb=facebook):
    """Instagram/Facebook once YouTube is public. Appends messages."""
    if not item.get("ig_done"):
        msg = ig(item)
        lines.append(msg)
        item["ig_done"] = "posted" in msg or "skipped" in msg
    if not item.get("fb_done"):
        msg = fb(item)
        lines.append(msg)
        item["fb_done"] = "posted" in msg or "skipped" in msg
    return bool(item.get("ig_done") and item.get("fb_done"))


def publish(key, item, notify, y=None, ig=instagram, fb=facebook,
            **yt_kw):
    """Publish tap. Returns True if entry is fully done (drop it).

    YouTube first. If its upload limit is exceeded (or upload fails):
    Instagram only (Bharat's final rule), Facebook held, entry kept
    for automatic YouTube retry. Normal flow publishes all.
    """
    item["approved"] = True
    yt_ok, yt_msg = try_youtube(item, y=y, **yt_kw)
    lines = [yt_msg]
    if not yt_ok:
        if not item.get("ig_done"):
            msg = ig(item)
            lines.append(msg)
            item["ig_done"] = "posted" in msg or "skipped" in msg
        lines.append("Instagram only for now; YouTube saved and "
                     "retried automatically on approval runs until "
                     "it succeeds.")
        notify(f"{item.get('title', key)}\n" + "\n".join(lines))
        return False
    done = _publish_rest(key, item, lines, ig=ig, fb=fb)
    notify(f"{item.get('title', key)}\n" + "\n".join(lines))
    if done:
        release_del(item.get("tag"))
    return done


def retry_pending_youtube(pend, notify, y=None, ig=instagram,
                          fb=facebook, **yt_kw):
    """Retry approved entries waiting on YouTube. Mutates pend.

    Silent while the limit still blocks; on YouTube success publishes
    Instagram/Facebook, notifies, and drops the entry when all done.
    """
    for key in list(pend):
        item = pend[key]
        if not item.get("approved"):
            continue
        if item.get("youtube_pending_retry"):
            ok, msg = try_youtube(item, y=y, **yt_kw)
            print(f"[retry] {key}: {msg}")
            if not ok:
                continue
            lines = [msg, "(YouTube retry succeeded after earlier "
                          "limit.)"]
            done = _publish_rest(key, item, lines, ig=ig, fb=fb)
            notify(f"{item.get('title', key)}\n" + "\n".join(lines))
            if done:
                release_del(item.get("tag"))
                del pend[key]
        elif not (item.get("ig_done") and item.get("fb_done")):
            lines = []
            if _publish_rest(key, item, lines, ig=ig, fb=fb):
                notify(f"{item.get('title', key)}\n" + "\n".join(lines))
                release_del(item.get("tag"))
                del pend[key]
    return pend


def reject(key, item, notify, y=None):
    vid = item.get("youtube_id") or (key if not item.get("approved")
                                     and "youtube_id" not in item else None)
    if vid:
        try:
            (y or yt()).videos().delete(id=vid).execute()
        except Exception:
            pass
    release_del(item.get("tag"))
    note = ""
    if item.get("ig_done") or item.get("fb_done"):
        note = (" Note: Instagram/Facebook copy already published "
                "cannot be auto-deleted.")
    notify(f"{item.get('title', key)}\nRejected and draft deleted.{note}")
    return True


def main():
    chat_id = require_env("TG_CHAT_ID")
    require_env("TG_TOKEN")
    pend = load("state/pending.json", {})
    off = load("state/offset.json", {"o": 0}).get("o", 0)
    try:
        ups = tg("getUpdates", offset=off, timeout=0).get("result", [])
    except Exception as e:
        raise SystemExit(
            f"Telegram getUpdates failed ({e}). Check TG_TOKEN is valid "
            "and that no other workflow/repo is polling the same bot.")

    def notify(text):
        tg("sendMessage", chat_id=chat_id,
           text=with_repo_caption(text, 4096))

    for u in ups:
        try:
            off = u["update_id"] + 1
            cb = u.get("callback_query") or {}
            msg = cb.get("message") or {}
            chat = (msg.get("chat") or {}).get("id")
            data = cb.get("data") or ""
            if chat is None or str(chat) != chat_id or ":" not in data:
                continue
            act, key = data.split(":", 1)
            item = pend.get(key)
            tg("answerCallbackQuery", callback_query_id=cb["id"])
            if not item:
                continue
            # Legacy entries: key was the YouTube id, no youtube_id field.
            if "youtube_id" not in item:
                item["youtube_id"] = key
            done = publish(key, item, notify) if act == "ok" \
                else reject(key, item, notify)
            if done:
                pend.pop(key, None)
        except Exception as e:
            print("skipping update due to error:", repr(e)[:200])

    # Automatic YouTube retries for already-approved videos.
    try:
        retry_pending_youtube(pend, notify)
    except Exception as e:
        print("youtube retry pass error:", repr(e)[:200])

    save("state/pending.json", pend)
    save("state/offset.json", {"o": off})


if __name__ == "__main__":
    main()
