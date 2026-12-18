import os, json, urllib.request, urllib.parse
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

def require_env(name):
    """Return env var or fail with a clear message naming the missing secret."""
    v = os.environ.get(name, "").strip()
    if not v or v == "...":
        raise SystemExit(
            f"Missing {name}. Add it as a GitHub repository secret "
            f"(Settings > Secrets and variables > Actions) or set it in your environment."
        )
    return v

def yt():
    c = Credentials(None, refresh_token=require_env("YT_REFRESH_TOKEN"),
                    token_uri="https://oauth2.googleapis.com/token",
                    client_id=require_env("YT_CLIENT_ID"),
                    client_secret=require_env("YT_CLIENT_SECRET"),
                    scopes=["https://www.googleapis.com/auth/youtube"])
    c.refresh(Request())
    return build("youtube", "v3", credentials=c)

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
    # Every Telegram caption/text leaving through here names the repo.
    # answerCallbackQuery is just a tap acknowledgement (no text sent).
    if kw.get("caption") is not None:
        kw["caption"] = with_repo_caption(kw["caption"], 1024)
    if kw.get("text") is not None and method != "answerCallbackQuery":
        kw["text"] = with_repo_caption(kw["text"], 4096)
    url = f"https://api.telegram.org/bot{require_env('TG_TOKEN')}/{method}"
    data = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in kw.items()}
    req = urllib.request.Request(url, urllib.parse.urlencode(data).encode())
    return json.loads(urllib.request.urlopen(req, timeout=60).read())

def load(p, d):
    if not os.path.exists(p):
        return d
    with open(p, encoding="utf-8") as f:
        return json.load(f)

def save(p, o):
    d = os.path.dirname(p)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(o, f, indent=1, ensure_ascii=False)
