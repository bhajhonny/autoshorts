# AutoShorts — free 2 story videos a day, you approve before anything goes public

Flow (all free): trends -> Gemini writes story -> 3D engine + Kokoro voice render ->
private upload to YouTube -> Telegram asks you -> tap Publish -> YouTube public + Instagram Reel.

## One-time setup (~30 min)
1. Create a **public** GitHub repo and push this folder (public = free Actions minutes).
2. Gemini key (free): https://aistudio.google.com/apikey -> secret `GEMINI_API_KEY`.
3. Telegram: talk to @BotFather -> /newbot -> secret `TG_TOKEN`. Message your bot once, then open
   https://api.telegram.org/bot<TOKEN>/getUpdates and copy `chat.id` -> secret `TG_CHAT_ID`.
4. YouTube: Google Cloud console -> new project -> enable "YouTube Data API v3" -> OAuth consent (External, add yourself as test user)
   -> Credentials -> OAuth client ID -> Desktop -> download JSON. On your PC: `pip install google-auth-oauthlib` and
   `python pipeline/get_youtube_token.py client_secret.json` -> secrets `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.
   Note: an unaudited API project can only upload PRIVATE and cannot flip to public by API. Bot then tells you to tap Public in Studio
   (10 s). Google's free "API audit" form removes this.
5. Instagram (optional): Business/Creator account linked to a Facebook Page + Meta developer app -> long-lived token `IG_TOKEN`, `IG_USER_ID`.
6. Actions tab -> run "generate-video" once manually to test. Then it runs 2x/day by itself.

Tips: review the first 2 weeks closely; YouTube demonetizes repetitive mass-produced channels, so keep varying stories.
