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

## Edit styles (marvel_beatsync / anime_ranking / positive_villain / bollywood_romance / hindi_meme_cartoon / taarak_mehta / anime_fight_vs)

`pipeline/make_edit.py` renders three short-form edit styles into the same
approval flow (private YouTube draft -> Telegram -> Publish tap -> YouTube
public + Instagram Reel, plus Facebook Page video if configured):

- `marvel_beatsync` — letterboxed MCU clips, ~0.75s beat-synced cuts, one
  huge animated word, watermark (~22s).
- `anime_ranking` — full-frame saturated anime clips, hook/ranking overlay,
  hard cuts (~40s).
- `positive_villain` — letterboxed villain clips, ironic positive AI
  narration (edge-tts) with captions (~48s).
- `taarak_mehta` — original society-comedy edit (TMKOC-Shorts feel:
  dialogue hook, character label, meme captions, punchline card,
  ~24s). No show clips/audio ever: Pixabay stock footage + original
  Hinglish lines only (`pipeline/taarak_mehta.py`,
  `pipeline/taarak_pool.json`); needs the `PIXABAY_API_KEY` secret.
  Topic override picks a scenario, e.g. `bapuji_don`, `jetha_dimag`.
- `anime_fight_vs` — free original sorcerer-vs-ninja anime fight
  (~45s, code-drawn rivals Kael vs Ren, powers VFX, 140 BPM
  beat-locked impacts, synth music/SFX, "WHO WINS?" hook). No
  copyrighted characters/assets and no paid AI video; optional
  Pixabay stock arena plates when `PIXABAY_API_KEY` is set
  (`pipeline/anime_fight.py`). Topic override names the arena.

Run manually: Actions -> **edit-styles** -> Run workflow -> pick style/topic.
It also runs daily 12:00 IST with a random style. Local test:
`python pipeline/make_edit.py --style marvel_beatsync --synthetic`.

Music: `EDIT_MUSIC=trending` (default) picks a trending Shorts sound from
`pipeline/music_pool.json` per style (Love Me, PASSO BEM SOLTO slowed,
MONTAGEM ZORA, etc. — edit the pool freely), downloads its audio at render
time with yt-dlp (uses the `YOUTUBE_COOKIES` secret), trims the loudest
window, loudness-normalises, detects the beat grid and aligns cuts + letter
reveals to the beat. Any failure falls back to the original synthesised
beat. `EDIT_MUSIC=synth` = synth beat only, `EDIT_MUSIC=off` = no music,
`EDIT_MUSIC_TRACK="Love Me"` forces one track, `EDIT_MUSIC_FILE=/path`
uses a local file. The workflow dispatch form has music/track inputs.
The caption credits the track.

**Content ID warning:** YouTube's Shorts Sounds picker licence cannot be
attached through the upload API — a downloaded trending track is commercial
music baked into the file. Expect possible Content ID claims / revenue
sharing on YouTube and muting or blocks on Instagram/Facebook. Nothing
goes public without your Telegram approval tap; `EDIT_MUSIC=synth` is the
zero-claim option.

Facebook (optional): add secrets `FB_PAGE_ID` and `FB_PAGE_ACCESS_TOKEN`
(Page access token with video publishing permission). Without them, Facebook
is skipped with a clear Telegram message.

Copyright note: film/anime clips and commercial music can trigger Content ID
claims, blocks, or demonetisation on YouTube/Facebook/Instagram. This pipeline
uses short segments of public/official clips with attribution in the
description and nothing goes public without your Telegram approval — but the
platform risk remains yours to judge per video.
