"""Run every ~10 min: reads your Telegram taps. Publish -> YouTube public + Instagram Reel. Reject -> deletes everything."""
import sys, os, time, subprocess, requests
sys.path.insert(0, os.path.dirname(__file__))
from common import yt, tg, load, save, with_repo_caption

pend = load("state/pending.json", {}); off = load("state/offset.json", {"o": 0})["o"]
ups = tg("getUpdates", offset=off, timeout=0).get("result", [])
def release_del(tag): subprocess.run(["gh", "release", "delete", tag, "--cleanup-tag", "-y"], check=False)

def instagram(item):
    tok, ig = os.environ.get("IG_TOKEN"), os.environ.get("IG_USER_ID")
    if not tok or not ig: return "Instagram skipped (no IG_TOKEN / IG_USER_ID set)"
    g = "https://graph.facebook.com/v21.0"
    c = requests.post(f"{g}/{ig}/media", data={"media_type": "REELS", "video_url": item["url"], "caption": item["title"] + "\n\n" + item["desc"], "access_token": tok}).json()
    if "id" not in c: return f"Instagram failed: {c}"
    for _ in range(40):
        st = requests.get(f"{g}/{c['id']}", params={"fields": "status_code", "access_token": tok}).json().get("status_code")
        if st == "FINISHED": break
        if st == "ERROR": return "Instagram processing error"
        time.sleep(15)
    p = requests.post(f"{g}/{ig}/media_publish", data={"creation_id": c["id"], "access_token": tok}).json()
    return "Instagram posted" if "id" in p else f"Instagram failed: {p}"

for u in ups:
    off = u["update_id"] + 1
    cb = u.get("callback_query")
    if not cb or str(cb["message"]["chat"]["id"]) != os.environ["TG_CHAT_ID"]: continue
    act, vid = cb["data"].split(":", 1)
    item = pend.pop(vid, None)
    tg("answerCallbackQuery", callback_query_id=cb["id"])
    if not item: continue
    y = yt()
    if act == "ok":
        try:
            y.videos().update(part="status", body={"id": vid, "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}}).execute(); res = "YouTube: public ✅"
        except Exception as e:
            res = f"YouTube could not go public via API ({str(e)[:80]}). Open https://studio.youtube.com/video/{vid}/edit and set Visibility to Public."
        res += "\n" + instagram(item)
    else:
        try: y.videos().delete(id=vid).execute()
        except Exception: pass
        res = "Rejected and deleted."
    release_del(item["tag"])
    tg("sendMessage", chat_id=os.environ["TG_CHAT_ID"], text=with_repo_caption(f"{item['title']}\n{res}", 4096))
save("state/pending.json", pend); save("state/offset.json", {"o": off})
