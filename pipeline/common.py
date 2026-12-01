import os, json, urllib.request, urllib.parse
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

def yt():
    c = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token",
                    client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"], scopes=["https://www.googleapis.com/auth/youtube"])
    c.refresh(Request()); return build("youtube", "v3", credentials=c)

def tg(method, **kw):
    url = f"https://api.telegram.org/bot{os.environ['TG_TOKEN']}/{method}"
    data = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in kw.items()}
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, urllib.parse.urlencode(data).encode()), timeout=60).read())

def load(p, d):
    return json.load(open(p)) if os.path.exists(p) else d
def save(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, "w"), indent=1)
