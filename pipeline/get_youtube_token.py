"""Run ONCE on your own PC: python get_youtube_token.py client_secret.json  -> prints the 3 values to save as GitHub secrets."""
import sys, json
from google_auth_oauthlib.flow import InstalledAppFlow
f = InstalledAppFlow.from_client_secrets_file(sys.argv[1], ["https://www.googleapis.com/auth/youtube"])
c = f.run_local_server(port=0, access_type="offline", prompt="consent")
d = json.load(open(sys.argv[1])); d = d.get("installed") or d.get("web")
print("\nYT_CLIENT_ID=", d["client_id"]); print("YT_CLIENT_SECRET=", d["client_secret"]); print("YT_REFRESH_TOKEN=", c.refresh_token)
