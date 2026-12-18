import os, json, urllib.request, urllib.parse
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

def yt():
    c = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token",
                    client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"], scopes=["https://www.googleapis.com/auth/youtube"])
    c.refresh(Request()); return build("youtube", "v3", credentials=c)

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


def tg(method, **kw):
    if kw.get("caption") is not None:
        kw["caption"] = with_repo_caption(kw["caption"], 1024)
    if kw.get("text") is not None and method != "answerCallbackQuery":
        kw["text"] = with_repo_caption(kw["text"], 4096)
    url = f"https://api.telegram.org/bot{os.environ['TG_TOKEN']}/{method}"
    data = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in kw.items()}
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, urllib.parse.urlencode(data).encode()), timeout=60).read())

def load(p, d):
    return json.load(open(p)) if os.path.exists(p) else d
def save(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, "w"), indent=1)
