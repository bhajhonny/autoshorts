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

This poller is the ONLY getUpdates reader on the shared bot (central
poller). Drafts from bhajhonny/movies-view- carry callbacks
1:p:mw:<draft-id> / 1:r:mw:<draft-id>; those taps are routed to that
repo via repository_dispatch (approval-action) using the DISPATCH_PAT
secret, and movies-view- publishes/rejects there. Legacy autoshorts
callbacks ok:<key> / no:<key> keep working unchanged.
"""
import re, sys, os, time, subprocess, requests
sys.path.insert(0, os.path.dirname(__file__))
from common import yt, tg, load, save, require_env, with_repo_caption
from draft_and_notify import upload_youtube_private, classify_upload_error


def release_del(tag):
    if tag:
        subprocess.run(["gh", "release", "delete", tag,
                        "--cleanup-tag", "-y"], check=False)


# --- movies-view- central-poller routing (repo code "mw") ---
MW_CALLBACK_RE = re.compile(r"^1:(p|r):mw:([A-Za-z0-9_-]+)$")
MW_DISPATCH_URL = ("https://api.github.com/repos/bhajhonny/"
                   "movies-view-/dispatches")


def parse_mw_callback(data):
    """Return ("publish"|"reject", draft_id) for movies-view- taps,
    else None. Legacy ok:/no: callbacks return None here."""
    m = MW_CALLBACK_RE.match(data or "")
    if not m:
        return None
    return ("publish" if m.group(1) == "p" else "reject", m.group(2))


def dispatch_movies_view(action, draft_id, notify, post=requests.post,
                         pat=None):
    """Fire repository_dispatch approval-action at movies-view-.

    Returns True on HTTP 204. Missing DISPATCH_PAT or a failed dispatch
    is logged and told to Bharat on Telegram (never silently dropped,
    never raises into the poller loop). The draft stays pending in
    movies-view-, so the tap can be repeated after the fix.
    """
    pat = (os.environ.get("DISPATCH_PAT", "") if pat is None
           else pat).strip()
    if not pat or pat == "...":
        print("[mw] WARNING: DISPATCH_PAT secret missing in autoshorts; "
              f"cannot route {action} for movies-view- draft {draft_id}")
        notify("⚠️ movies-view- draft par tap mila, lekin DISPATCH_PAT "
               "secret autoshorts repo me missing hai, isliye tap "
               "movies-view- tak nahi gaya. Draft wahi pending hai — "
               "DISPATCH_PAT add karke Publish/Reject dobara dabana.")
        return False
    try:
        r = post(MW_DISPATCH_URL,
                 headers={"Authorization": f"Bearer {pat}",
                          "Accept": "application/vnd.github+json",
                          "X-GitHub-Api-Version": "2022-11-28"},
                 json={"event_type": "approval-action",
                       "client_payload": {"action": action,
                                          "draft_id": draft_id}},
                 timeout=30)
    except Exception as e:
        print(f"[mw] dispatch failed for {action} {draft_id}: "
              f"{repr(e)[:200]}")
        notify(f"⚠️ movies-view- {action} tap route nahi hua "
               f"(dispatch error). Draft pending hai, dobara try karna.")
        return False
    if r.status_code == 204:
        print(f"[mw] routed {action} for movies-view- draft {draft_id}")
        return True
    print(f"[mw] dispatch failed for {action} {draft_id}: "
          f"HTTP {r.status_code} {getattr(r, 'text', '')[:200]}")
    notify(f"⚠️ movies-view- {action} tap route nahi hua "
           f"(GitHub HTTP {r.status_code}). DISPATCH_PAT ki permission "
           "check karo (movies-view- par Contents read/write). "
           "Draft pending hai, dobara try karna.")
    return False


def handle_callback(data, pend, notify, answer,
                    dispatch=dispatch_movies_view,
                    publish_fn=None, reject_fn=None):
    """Route one Telegram callback. Mutates pend for legacy drafts.

    movies-view- (mw) taps dispatch cross-repo and never touch local
    pending state. Legacy ok:/no: behave exactly as before. Unknown
    callbacks are answered and ignored (never treated as Reject).
    """
    mw = parse_mw_callback(data)
    if mw:
        answer()
        dispatch(mw[0], mw[1], notify)
        return
    if ":" not in (data or ""):
        return
    act, key = data.split(":", 1)
    if act not in ("ok", "no"):
        answer()
        print(f"[approvals] ignoring unknown callback: {data[:40]}")
        return
    item = pend.get(key)
    answer()
    if not item:
        return
    # Legacy entries: key was the YouTube id, no youtube_id field.
    if "youtube_id" not in item:
        item["youtube_id"] = key
    done = (publish_fn or publish)(key, item, notify) if act == "ok" \
        else (reject_fn or reject)(key, item, notify)
    if done:
        pend.pop(key, None)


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
            handle_callback(
                data, pend, notify,
                answer=lambda: tg("answerCallbackQuery",
                                  callback_query_id=cb["id"]))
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
