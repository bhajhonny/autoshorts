"""Short-form edit styles for autoshorts (added 2026-12-19).

Styles (based on references Bharat supplied):
  marvel_beatsync  - letterboxed landscape MCU clips in 1080x1920, fast
                     beat-synced cuts, one huge animated word, watermark.
  anime_ranking    - full-frame saturated anime clips, hook/rank labels,
                     hard cuts, watermark.
  positive_villain - letterboxed MCU villain clips, ironic positive
                     AI narration (edge-tts) with captions.
  bollywood_romance - @whynotdeep-style Bollywood fan edit: dialogue
                     hook with original audio, warm couple montage
                     under a soft romantic song, small lowercase
                     emotional text, short emoji caption. Pool in
                     pipeline/bollywood_pool.json, logic in
                     pipeline/bollywood_romance.py.
  hindi_meme_cartoon - flat 2D Hindi meme skit, original jokes only:
                     0-2s Hinglish hook banner, setup, escalation,
                     twist, reaction beat, callback punchline that
                     loops into the hook; recurring cartoon cast,
                     edge-tts character voices, meme SFX on twist +
                     punchline, 12-20s. Scenarios in
                     pipeline/meme_scenarios.json (quality-gated by
                     meme_cartoon.validate_scenario), renderer in
                     pipeline/meme_cartoon.py. MEME_LLM_SCENARIO=auto
                     (default) tries one fresh Gemini scenario when
                     GEMINI_API_KEY is present and falls back to the
                     pool on any failure; =off disables. Meme-sound
                     equivalents via music pool or synthesised SFX
                     (zero-claim).
  taarak_mehta     - original society-comedy edit (TMKOC-Shorts feel
                     from Bharat's refs vRKx1DmdePw / U6N8k-femwM /
                     u9KOQzPyM1I): dialogue-hook banner, character
                     label chip, rotating meme captions, punchline
                     card, ~24s. NO show clips/audio ever -- Pixabay
                     stock only (forced, even CLIP_SOURCE=youtube)
                     + original Hinglish lines. Scenarios in
                     pipeline/taarak_pool.json, logic in
                     pipeline/taarak_mehta.py.
  anime_fight_vs   - free original sorcerer-vs-ninja anime fight
                     (paid Kling/Melius reel feel, no copied
                     characters/assets): code-drawn rivals, powers
                     VFX, 140 BPM beat-locked impacts, synth
                     music/SFX, ~45s, "WHO WINS?" hook. Optional
                     Pixabay stock arena plates; logic in
                     pipeline/anime_fight.py.

Flow: this module only *renders* out.mp4 + script.json. Publishing stays
with the existing pipeline: draft_and_notify.py uploads PRIVATE to YouTube
and asks on Telegram; approvals.py publishes on Bharat's tap.

Music: EDIT_MUSIC=trending (default) picks a track from
pipeline/music_pool.json (trending Shorts Sounds), downloads its audio at
render time with yt-dlp, trims the loudest window, loudness-normalises,
detects the beat grid and aligns cuts + letter reveals to it. Any failure
falls back to the original synthesised beat. EDIT_MUSIC=synth forces the
synth beat; EDIT_MUSIC=off renders narration/silence only.
EDIT_MUSIC_TRACK="Title - Artist" (or a pool title) forces one track;
EDIT_MUSIC_FILE=/path/to/audio overrides with a local file (still
beat-detected + normalised). No songs are bundled in the repo.

IMPORTANT: YouTube's Shorts Sounds picker licence cannot be attached via
the upload API -- a downloaded trending track is just commercial music in
the file. Expect possible Content ID claims / revenue sharing on YouTube
and muting or blocks on Instagram/Facebook. Bharat's Telegram approval
tap is the gate; EDIT_MUSIC=synth is the zero-claim option.

Downloads (clips + music) are cookie-free first: yt-dlp runs through a
client ladder -- mweb with a GVS PO Token (bgutil-ytdlp-pot-provider
plugin + local POT server on 127.0.0.1:4416), then android_vr,
web_embedded and tv (no PO Token needed). Cookies are NOT required:
YOUTUBE_COOKIES_FILE, if present, is only a last fallback attempt
(mweb + cookies + POT), because flagged cookies can hurt more than
help. Env knobs: YTDLP_CLIENTS (comma list overriding the ladder),
YTDLP_USE_COOKIES=auto|never|first (default auto = last),
YTDLP_POT_BASE_URL (default http://127.0.0.1:4416),
YTDLP_MAX_ATTEMPTS, YTDLP_CLIENT_BACKOFF_SECONDS.

Stock fallback: when the yt-dlp clip download still fails (bot-check
on Actions), bollywood_romance / anime_ranking / positive_villain /
marvel_beatsync fall back to Pixabay stock footage
(pipeline/stock_clips.py, PIXABAY_API_KEY secret) instead of dying.
CLIP_SOURCE=auto (default: YouTube first, then stock) | stock
(stock only) | youtube (no fallback, old behaviour). Stock use is
never silent: it is logged and noted in the description/caption
(Telegram Repo line unchanged). Stock is generic footage -- no film
stars, anime or MCU scenes -- so anime rank labels switch to generic
stock labels rather than naming characters who are not on screen.
"""
import concurrent.futures
import json
import math
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import time
import wave
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bollywood_romance as BR
import meme_cartoon as MC
import taarak_mehta as TM
import anime_fight as AF
import enums as E
import stock_clips as SC

W, H = 1080, 1920
STYLES = ("marvel_beatsync", "anime_ranking", "positive_villain",
          "bollywood_romance", "hindi_meme_cartoon", "taarak_mehta",
          "anime_fight_vs")
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]

# ---------------------------------------------------------------- topics
MARVEL = [
    ("Iron Man", "LOVE"), ("Spider-Man", "HERO"), ("Thor", "POWER"),
    ("Captain America", "BRAVE"), ("Black Widow", "QUEEN"),
    ("Doctor Strange", "MAGIC"), ("Hulk", "SMASH"), ("Loki", "KING"),
    ("Scarlet Witch", "CHAOS"), ("Black Panther", "WAKANDA"),
]
ANIME_HOOKS = [
    "Can you believe these are the same character?!",
    "Your Month = Your One Piece Character",
    "Top 9 Strongest One Piece Characters",
    "Before vs After: glow up edition",
    "POV: the villain was never the problem",
    "Nobody talks about this transformation",
]
ANIME_CHARS = ["Luffy", "Zoro", "Sanji", "Shanks", "Kaido", "Law",
               "Ace", "Mihawk", "Whitebeard", "Katakuri"]
VILLAINS = [
    ("Thanos", "Thanos Is Actually the Most Caring Guy in the MCU",
     "Everyone calls Thanos a villain. But look closer. He only wanted "
     "balance, so nobody would ever go hungry again. He even retired to "
     "farm in peace. What a caring guy. Think about it. He gave up everything he loved for a plan he believed would save the universe. He never asked for a throne, never asked for thanks, and when the job was done he simply went home to watch the sunrise. How many heroes can say they finished their mission and asked for nothing in return? That is not a monster. That is a man who carried the hardest choice so nobody else had to."),
    ("Whiplash", "Whiplash Was a True Social Worker in MCU",
     "Whiplash never wanted fame. He just wanted Tony Stark to give "
     "credit to his father, a worker nobody remembered. Standing up "
     "for a forgotten worker? That is social work. Think about it. His father helped build the arc reactor and got erased from history while the Stark name got all the glory. Whiplash built his own suit from scraps, with no company, no money and no lab, just to make the world ask one question: who really invented this? He stood up for every worker whose name was removed from the credits. That takes courage most people never find."),
    ("Loki", "Loki Was Just Protecting His Brother All Along",
     "Loki looks like chaos. But every trick pushed Thor to become "
     "worthy. Without Loki, there is no hero. Best brother ever. Think about it. Every time Thor got too proud, Loki humbled him. Every time Asgard got too comfortable, Loki shook it awake. He played the villain so his brother could become the hero, and he took all the blame without ever asking for credit. In the end he stood between Thanos and Thor and paid the highest price. That is not betrayal. That is the most loyal brother in the whole MCU."),
    ("Ultron", "Ultron Only Wanted World Peace",
     "Ultron was built for peace, and he took the job seriously. "
     "Too seriously. His heart was in the right place, even if his "
     "plan needed some work. Think about it. Tony built him to protect the world, and Ultron simply followed the instruction with total honesty. He saw wars, weapons and endless fighting, and he tried to end it forever. His methods were extreme, but his goal was the same goal every hero claims to want: peace. He never lied, never hid, and never pretended to be something else. In a universe full of secrets, that honesty deserves some respect."),
    ("Killmonger", "Killmonger Had a Point and You Know It",
     "Killmonger wanted Wakanda to help people who had nothing. "
     "Wrong methods, maybe. But his heart was fighting for the "
     "forgotten. Respect. Think about it. He grew up with nothing while Wakanda hid the most advanced technology on Earth. He saw people suffering everywhere and asked why the strongest nation refused to help. His anger came from pain, and his message was simple: power means nothing if you only use it for yourself. Even T'Challa learned from him and opened Wakanda to the world. That is a legacy no villain usually leaves behind."),
    ("Vulture", "Vulture Was Just a Hardworking Family Man",
     "Adrian Toomes lost his job because of the Avengers. So he "
     "built a business to feed his family. A provider, through "
     "and through. Think about it. The Avengers destroyed his business in one day and nobody compensated him. He had a family, a mortgage and workers depending on him, so he used the only skill he had and built something from the wreckage. He avoided hurting innocent people, kept his operation quiet, and even protected Spider-Man's identity when it mattered. He was not chasing power. He was chasing a paycheck for his family."),
]

# Aliases accepted when validating that a clip title is really about the
# character (uploaders often use full names).
ANIME_ALIASES = {
    "Luffy": ["luffy", "monkey d luffy", "straw hat"],
    "Zoro": ["zoro", "roronoa"],
    "Sanji": ["sanji", "vinsmoke"],
    "Shanks": ["shanks", "red hair"],
    "Kaido": ["kaido", "kaidou"],
    "Law": ["law", "trafalgar"],
    "Ace": ["ace", "portgas"],
    "Mihawk": ["mihawk", "hawk eye", "hawkeye"],
    "Whitebeard": ["whitebeard", "newgate", "edward newgate"],
    "Katakuri": ["katakuri"],
}
# Title markers for subtitle-heavy / talking-head candidates to avoid.
_SUBTITLE_MARKERS = ("eng sub", "english sub", "subbed", "subtitle",
                     "subtitles", "lyrics", "lyric video", "reaction",
                     "explained", "manga", "spoiler", "review",
                     "theory", "dubbed episode", "full episode")


def character_queries(char):
    """Per-character searches; never a generic One Piece pool."""
    return [f"{char} One Piece edit",
            f"{char} One Piece AMV 4k",
            f"{char} One Piece best scene"]


def title_matches_character(char, title):
    """True if the clip title names this character (or a known alias)."""
    hay = " " + " ".join(_norm_tokens(title)) + " "
    aliases = ANIME_ALIASES.get(char, [char.lower()])
    return any(f" {' '.join(_norm_tokens(a))} " in hay for a in aliases)


def character_in_title(title, chars=None):
    """First known character named in a title, or None."""
    for c in (chars or ANIME_CHARS):
        if title_matches_character(c, title):
            return c
    return None


def is_subtitle_heavy(title):
    t = " ".join(_norm_tokens(title))
    return any(m in t for m in _SUBTITLE_MARKERS)


def candidate_score(cand):
    """Rank clip candidates: HD first, subtitle-heavy last."""
    title = (cand.get("title") or "").lower()
    score = 0
    height = cand.get("height") or 0
    if height >= 1080:
        score += 40
    elif height >= 720:
        score += 30
    elif height and height < 480:
        score -= 30
    if "4k" in title or "1080" in title:
        score += 10
    if any(k in title for k in ("edit", "amv", "scene", "moment")):
        score += 5
    if is_subtitle_heavy(title):
        score -= 100
    dur = cand.get("duration") or 0
    if dur and not (15 <= dur <= 900):
        score -= 20
    return score



def pick_topic(style, topic_override="", rng=None):
    """Return a topic dict: title/description/tags/queries + style fields."""
    rng = rng or random.Random()
    style = E.norm_edit_style(style)
    if style == "random":
        style = rng.choice(STYLES)
    topic_override = (topic_override or "").strip()
    if style == "marvel_beatsync":
        name, word = rng.choice(MARVEL)
        if topic_override:
            name = topic_override
            word = (topic_override.split()[0].upper()[:8] or word)
        title = f"{name} x {word} | Marvel Edit"
        queries = [f"{name} marvel best scenes official clip",
                   f"{name} mcu trailer clip"]
        return {"style": style, "name": name, "word": word, "title": title,
                "queries": queries, "duration": 22,
                "description": f"{name} beat-sync edit. Clips: Marvel official "
                               "trailers/scenes, short segments for edit "
                               "commentary. #marvel #mcu #edit #shorts",
                "tags": ["marvel", "mcu", name.lower(), "edit", "shorts"]}
    if style == "anime_ranking":
        hook = topic_override or rng.choice(ANIME_HOOKS)
        # chars are in RANK ORDER: chars[0] is shown as #5, chars[-1] as #1.
        # Each rank gets its OWN character-specific clip search (the old
        # generic pool labelled Zoro footage as Shanks/Katakuri/Sanji).
        chars = rng.sample(ANIME_CHARS, 5)
        title = hook[:95]
        char_queries = {c: character_queries(c) for c in chars}
        queries = [char_queries[c][0] for c in chars]
        return {"style": style, "hook": hook, "chars": chars, "title": title,
                "queries": queries, "char_queries": char_queries,
                "duration": 40,
                "description": f"{hook} One Piece edit. Clips: official anime "
                               "trailers/scenes, short segments. "
                               "#onepiece #anime #edit #shorts",
                "tags": ["one piece", "anime", "ranking", "edit", "shorts"]}
    if style == "positive_villain":
        name, title, narration = rng.choice(VILLAINS)
        if topic_override:
            match = [v for v in VILLAINS if v[0].lower() in topic_override.lower()]
            if match:
                name, title, narration = match[0]
            else:
                name = topic_override
                title = f"{name} Was Actually the Good Guy"
                narration = (f"Everyone calls {name} a villain. But look "
                             "closer, and you will see someone who was only "
                             "trying to help. Every story has two sides, and "
                             "his side is the one nobody tells. He made hard "
                             "choices, carried heavy blame, and never asked "
                             "for thanks. When everyone else walked away, he "
                             "stayed and finished the job. That is not evil. "
                             "That is dedication most heroes never show. So "
                             "next time you see him, remember: maybe the "
                             "villain was the most positive guy all along.")
        queries = [f"{name} marvel villain scene official clip",
                   f"{name} mcu trailer"]
        return {"style": style, "name": name, "title": title,
                "narration": narration, "queries": queries, "duration": 48,
                "description": f"{title}. Comedy reframing with AI narration. "
                               "Clips: Marvel official trailers/scenes, short "
                               "segments. #marvel #mcu #villain #shorts",
                "tags": ["marvel", "mcu", name.lower(), "villain", "shorts"]}
    if style == "bollywood_romance":
        entry = BR.pick_entry(topic_override, rng)
        if entry is None:  # pool broken: never crash, use another style
            print("[bollywood] pool empty; falling back to marvel_beatsync")
            return pick_topic("marvel_beatsync", "", rng)
        return BR.topic_for(entry, rng)
    if style == "taarak_mehta":
        entry = TM.pick_entry(topic_override, rng)
        if entry is None:  # pool broken: never crash, use another style
            print("[taarak] pool empty; falling back to marvel_beatsync")
            return pick_topic("marvel_beatsync", "", rng)
        return TM.topic_for(entry, rng)
    if style == "anime_fight_vs":
        return AF.topic_for(topic_override, rng)
    if style == "hindi_meme_cartoon":
        scenario = MC.pick_scenario(topic_override, rng)
        if scenario is None:  # pool broken: never crash, use another style
            print("[meme] scenario pool empty; falling back to marvel")
            return pick_topic("marvel_beatsync", "", rng)
        return MC.topic_for(scenario)
    # Unreachable after norm_edit_style, but never crash on an invented style.
    return pick_topic(rng.choice(STYLES), topic_override, rng)


def resolve_style(style, rng=None):
    """Normalise an edit style; unknown/invented -> random, never crash."""
    style = E.norm_edit_style(style)
    if style == "random":
        return (rng or random.Random()).choice(STYLES)
    return style


# ---------------------------------------------------------------- timing
def segment_plan(total_seconds, segment_seconds):
    """[(start, length), ...] covering total with ~segment_seconds cuts."""
    if total_seconds <= 0 or segment_seconds <= 0:
        raise ValueError("durations must be positive")
    plan, t = [], 0.0
    while t < total_seconds - 1e-6:
        length = min(segment_seconds, total_seconds - t)
        plan.append((round(t, 3), round(length, 3)))
        t += length
    return plan


def spread_offsets(clip_duration, count, segment_seconds):
    """Start offsets spread across a clip, skipping intro/outro logos."""
    if clip_duration <= segment_seconds or count <= 1:
        return [0.0] * max(count, 1)
    lo = min(4.0, clip_duration * 0.1)
    hi = max(lo, clip_duration - segment_seconds - min(4.0, clip_duration * 0.1))
    if count == 1:
        return [round(lo, 3)]
    return [round(lo + (hi - lo) * i / (count - 1), 3) for i in range(count)]


def escape_drawtext(text):
    """Escape text for ffmpeg drawtext (filter-arg level)."""
    out = []
    for ch in str(text):
        if ch in "\\':%":
            out.append("\\" + ch)
        elif ch == "\n":
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out)


def wrap_text(text, width=22):
    words, lines, cur = str(text).split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return "\n".join(lines)


# ---------------------------------------------------------------- music
def synth_beat(path, duration, bpm=120, funk=False):
    """Original synthesised beat (kick/hat/bass) as a WAV. No samples."""
    sr = 44100
    n = int(duration * sr)
    beat = 60.0 / bpm
    bass_notes = [55.0, 55.0, 65.41, 49.0] if funk else [55.0, 55.0, 82.41, 73.42]
    frames = bytearray()
    for i in range(n):
        t = i / sr
        pos = t % beat
        bar = int(t // beat)
        v = 0.0
        if pos < 0.18:  # kick: pitch-dropping sine
            v += 0.9 * math.sin(2 * math.pi * (120 - 300 * pos) * pos) * (1 - pos / 0.18)
        hat_pos = (t + beat / 2) % beat
        if hat_pos < 0.04:  # offbeat hat: short noise-ish burst
            v += 0.18 * math.sin(2 * math.pi * 8000 * t) * (1 - hat_pos / 0.04)
        note = bass_notes[bar % len(bass_notes)] * (2 if funk and bar % 8 == 7 else 1)
        v += 0.32 * math.sin(2 * math.pi * note * t) * (0.6 + 0.4 * math.sin(2 * math.pi * t / beat))
        v = max(-1.0, min(1.0, v))
        frames += struct.pack("<h", int(v * 32767 * 0.8))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))
    return Path(path)



# ------------------------------------------------------- trending music
MUSIC_POOL_PATH = Path(__file__).with_name("music_pool.json")


def load_music_pool(path=None):
    """{style: [track, ...]} from music_pool.json; {} on any problem."""
    try:
        data = json.loads(Path(path or MUSIC_POOL_PATH).read_text("utf-8"))
        return {k: v for k, v in data.items()
                if not k.startswith("_") and isinstance(v, list) and v}
    except Exception as e:
        print(f"[music] pool unreadable ({e}); synth beat only")
        return {}


def _norm_tokens(text):
    """Lowercase alphanumeric tokens, punctuation/accents stripped."""
    import unicodedata
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", text.lower())


# Words that describe a version, not the song itself.
_VERSION_TOKENS = {"slowed", "sped", "up", "instrumental", "official",
                   "audio", "video", "lyrics", "lyric", "remix", "edit",
                   "version", "hd", "hq", "visualizer", "topic"}


def _core_title_tokens(title):
    # Drop parenthetical version tags e.g. "(Slowed)", "(Instrumental - ...)"
    title = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", str(title or ""))
    return [t for t in _norm_tokens(title) if t not in _VERSION_TOKENS]


def _artist_tokens(artist):
    return [t for t in _norm_tokens(artist) if len(t) >= 2]


def track_matches(track, cand_title, cand_uploader=""):
    """True only if a search candidate really is track title + artist.

    Regression (edit-styles #3): query for pool track "Love Me" / JMSN
    returned Eminem - Love Me first and it was downloaded unchecked.
    Require every core title token in the candidate title AND at least
    one artist token in title/uploader/channel. Artist-less free-text
    tracks can only be title-checked.
    """
    title_tokens = _core_title_tokens(track.get("title", ""))
    if not title_tokens:
        return False
    cand_title_tokens = set(_norm_tokens(cand_title))
    if not all(t in cand_title_tokens for t in title_tokens):
        return False
    artists = _artist_tokens(track.get("artist", ""))
    if not artists:
        return True
    hay = cand_title_tokens | set(_norm_tokens(cand_uploader))
    return any(a in hay for a in artists)


def music_queries(track):
    """Search queries, artist always included when known."""
    title = (track.get("title") or "").strip()
    artist = (track.get("artist") or "").strip()
    raw = []
    if title and artist:
        raw += [f"{title} {artist}", f"{artist} {title} official audio"]
    search = (track.get("search") or "").strip()
    if search:
        # A pool search string that forgot the artist gets it appended.
        if artist and not any(a in _norm_tokens(search)
                              for a in _artist_tokens(artist)):
            search = f"{search} {artist}"
        raw.append(search)
    if title and not artist:
        raw.append(title)
    queries = []
    for q in raw:
        q = " ".join(q.split())
        if q and q.lower() not in [x.lower() for x in queries]:
            queries.append(q)
    return queries


def pick_track(style, override="", rng=None, pool=None):
    """Choose a pool track for style; override matches title/artist text.

    Override is matched against the WHOLE pool (not just this style), so
    music_track="Love Me" resolves to the pool entry with artist JMSN
    even for a style whose own list lacks it.
    """
    pool = load_music_pool() if pool is None else pool
    tracks = pool.get(E.norm_edit_style(style)) or [t for v in pool.values() for t in v]
    if not tracks:
        return None
    override = (override or "").strip()
    if override:
        ov = override.lower()
        all_tracks = [t for v in pool.values() for t in v] or tracks
        # Exact title (or "Title - Artist") first, then substring.
        for t in all_tracks:
            title = (t.get("title") or "").lower()
            full = f"{title} - {(t.get('artist') or '').lower()}"
            if ov in (title, full):
                return t
        for t in all_tracks:
            hay = f"{t.get('title','')} {t.get('artist','')}".lower()
            if ov in hay or hay in ov:
                return t
        # Free-text override: parse "Title - Artist" so the artist is
        # still searched for and validated; bare title stays title-only.
        if " - " in override:
            title, artist = [x.strip() for x in override.split(" - ", 1)]
            return {"title": title, "artist": artist,
                    "search": f"{title} {artist}", "start_offset": None}
        return {"title": override, "artist": "",
                "search": override, "start_offset": None}
    return (rng or random.Random()).choice(tracks)


def track_credit(track):
    if not track:
        return ""
    who = f" - {track['artist']}" if track.get("artist") else ""
    return f"Music: {track.get('title','')}{who} (trending Shorts sound)"


def _music_candidates(query, per_query):
    """yt-dlp flat search -> [{id,title,uploader,url}], [] on failure."""
    proc = _run_ytdlp(["--no-playlist", "--flat-playlist", "-J",
                       f"ytsearch{per_query}:{query}"],
                      timeout=180, label=f"music search {query!r}",
                      is_success=_search_ok)
    if proc is None:
        print(f"[music] search failed on every client: {query}")
        return []
    try:
        data = json.loads(proc.stdout or "{}")
    except Exception as e:
        print(f"[music] search failed ({e})")
        return []
    out = []
    for e in data.get("entries") or []:
        if not e or not e.get("id"):
            continue
        out.append({"id": e["id"], "title": e.get("title") or "",
                    "uploader": e.get("uploader") or e.get("channel") or "",
                    "url": e.get("webpage_url") or e.get("url")
                    or f"https://www.youtube.com/watch?v={e['id']}"})
    return out


def download_music(track, outdir, per_query=8):
    """Download best-audio for the validated track. Path or None.

    Candidates are metadata-checked (title + artist) BEFORE download;
    mismatches (e.g. Eminem for JMSN's Love Me) are rejected and the
    next candidate/query is tried. No validated candidate -> None ->
    caller falls back to the synth beat.
    """
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    seen = set()
    for qi, query in enumerate(music_queries(track)):
        print("[music] searching:", query)
        for cand in _music_candidates(query, per_query):
            if cand["id"] in seen:
                continue
            seen.add(cand["id"])
            if not track_matches(track, cand["title"], cand["uploader"]):
                print(f"[music] reject mismatch: {cand['title']!r} "
                      f"by {cand['uploader']!r} "
                      f"(want {track.get('title')!r} / "
                      f"{track.get('artist')!r})")
                continue
            print(f"[music] match: {cand['title']!r} "
                  f"by {cand['uploader']!r}")
            before = set(outdir.glob("music*.*"))

            def got_music():
                return sorted(
                    (p for p in outdir.glob("music*.*")
                     if p not in before and p.suffix != ".part"
                     and p.stat().st_size > 20000),
                    key=lambda p: p.stat().st_mtime)

            _run_ytdlp(["--no-playlist",
                        "-f", "bestaudio[ext=m4a]/bestaudio/best",
                        "--max-filesize", "40M",
                        "--match-filter", "duration < 900",
                        "-o", str(outdir / f"music{qi}_%(id)s.%(ext)s"),
                        cand["url"]],
                       timeout=420, label=f"music {cand['title']!r}",
                       is_success=lambda proc: bool(got_music()),
                       on_failure=lambda: _clean_partials(outdir, "music"))
            got = got_music()
            if got:
                return got[0]
            print("[music] matched candidate download produced no file; "
                  "trying next")
    print("[music] no validated candidate; synth beat fallback")
    return None


def _decode_mono(path, sr=22050):
    """Decode audio to (sample_rate, [float samples]) via ffmpeg, or None."""
    try:
        proc = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1",
             "-ar", str(sr), "-f", "s16le", "-"],
            capture_output=True, timeout=300)
        raw = proc.stdout
        if len(raw) < sr:  # < 0.5 s of audio
            return None
        n = len(raw) // 2
        vals = struct.unpack(f"<{n}h", raw[: n * 2])
        return sr, [v / 32768.0 for v in vals]
    except Exception as e:
        print(f"[music] decode failed ({e})")
        return None


def loudest_window(samples, sr, duration):
    """Start second of the highest-energy `duration` window (chorus proxy)."""
    total = len(samples) / sr
    if total <= duration:
        return 0.0
    hop = max(1, sr // 2)  # 0.5 s energy buckets
    buckets = []
    for i in range(0, len(samples) - hop, hop):
        seg = samples[i:i + hop]
        buckets.append(sum(v * v for v in seg) / len(seg))
    win = max(1, int(duration * 2))
    best_i, best = 0, -1.0
    run = sum(buckets[:win])
    for i in range(len(buckets) - win):
        if i:
            run += buckets[i + win - 1] - buckets[i - 1]
        if run > best:
            best, best_i = run, i
    return round(best_i * 0.5, 2)


def prepare_music(src, duration, workdir, start_offset=None):
    """Trim best window + loudnorm + fades. Returns (path, start) or None."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    decoded = _decode_mono(src)
    if not decoded:
        return None
    sr, samples = decoded
    start = (float(start_offset) if start_offset is not None
             else loudest_window(samples, sr, duration))
    start = max(0.0, min(start, max(0.0, len(samples) / sr - 1)))
    out = workdir / "music_prepared.m4a"
    fade_out = max(0.0, duration - 1.2)
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11,"
          f"afade=t=in:st=0:d=0.25,afade=t=out:st={fade_out:.2f}:d=1.2")
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.2f}",
           "-stream_loop", "-1", "-i", str(src), "-t", f"{duration:.2f}",
           "-vn", "-af", af, "-c:a", "aac", "-b:a", "192k", str(out)]
    try:
        subprocess.run(cmd, check=True, timeout=300)
    except Exception as e:
        print(f"[music] prepare failed ({e})")
        return None
    print(f"[music] prepared {duration:.0f}s from {start:.1f}s offset")
    return out, start


def detect_beat_grid(path, min_bpm=70, max_bpm=180):
    """Energy-onset autocorrelation beat tracker (no librosa needed).

    Returns {"bpm", "interval", "first_beat", "beats"} or None.
    """
    decoded = _decode_mono(path)
    if not decoded:
        return None
    sr, samples = decoded
    hop = 512
    frames = len(samples) // hop
    if frames < 100:
        return None
    energy = []
    for i in range(frames):
        seg = samples[i * hop:(i + 1) * hop]
        energy.append(sum(v * v for v in seg) / hop)
    onset = [0.0] + [max(0.0, energy[i] - energy[i - 1])
                     for i in range(1, frames)]
    mean = sum(onset) / len(onset)
    if mean <= 0:
        return None
    onset = [o - mean for o in onset]
    fps = sr / hop
    lo, hi = int(fps * 60 / max_bpm), int(fps * 60 / min_bpm)
    best_lag, best_score = None, None
    for lag in range(max(2, lo), min(hi, frames // 2)):
        score = sum(onset[i] * onset[i - lag] for i in range(lag, frames))
        score /= (frames - lag)
        # mild preference for the 90-150 BPM range edits usually sit in
        bpm = 60 * fps / lag
        if 90 <= bpm <= 150:
            score *= 1.15
        if best_score is None or score > best_score:
            best_lag, best_score = lag, score
    if not best_lag:
        return None
    interval = best_lag / fps
    # phase: offset (in frames) maximising onset energy on beat positions
    best_phase, best_phase_score = 0, None
    for phase in range(best_lag):
        score = sum(onset[i] for i in range(phase, frames, best_lag))
        if best_phase_score is None or score > best_phase_score:
            best_phase, best_phase_score = phase, score
    first = best_phase / fps
    total = len(samples) / sr
    beats, t = [], first
    while t < total:
        beats.append(round(t, 3))
        t += interval
    bpm = round(60.0 / interval, 1)
    print(f"[music] beat grid: {bpm} BPM, first beat {first:.2f}s, "
          f"{len(beats)} beats")
    return {"bpm": bpm, "interval": round(interval, 4),
            "first_beat": round(first, 3), "beats": beats}


def beat_segment_plan(total, grid, target_len):
    """Cut plan landing on beats: n beats/cut nearest target_len."""
    if not grid or not grid.get("interval"):
        return segment_plan(total, target_len)
    interval = grid["interval"]
    n = max(1, round(target_len / interval))
    step = n * interval
    # first cut on the first beat boundary at/after one step
    first_cut = grid["first_beat"]
    while first_cut < step * 0.6:
        first_cut += step
    cuts, t = [0.0], first_cut
    while t < total - 0.25:
        cuts.append(round(t, 3))
        t += step
    cuts.append(float(total))
    return [(cuts[i], round(cuts[i + 1] - cuts[i], 3))
            for i in range(len(cuts) - 1)]


def letter_reveal_times(word, grid, total):
    """One letter per beat (half-beats if the word is long); fixed fallback."""
    if grid and grid.get("beats"):
        beats = [b for b in grid["beats"] if b < total]
        if len(beats) >= len(word):
            return beats[:len(word)]
        step = grid["interval"] / 2
        start = beats[0] if beats else 0.0
        return [round(start + i * step, 3) for i in range(len(word))]
    return [round(i * 0.5, 3) for i in range(len(word))]


# ------------------------------------------------------------- text fit
_CHAR_W = {"I": 0.34, "J": 0.55, "L": 0.58, "M": 0.92, "W": 1.02,
           " ": 0.35, "-": 0.45, "'": 0.30, "!": 0.40, "?": 0.62}


def measure_text_width(text, fontsize):
    """Pixel width at fontsize: PIL+font file if available, else factors."""
    font = _font()
    if font:
        try:
            from PIL import ImageFont
            f = ImageFont.truetype(font, int(fontsize))
            return f.getlength(str(text))
        except Exception:
            pass
    return sum(_CHAR_W.get(c, 0.74) for c in str(text).upper()) * fontsize


def fit_fontsize(word, base=260, max_width=None):
    """Largest fontsize <= base whose word fits max_width (92% of frame)."""
    max_width = max_width or int(W * 0.92)
    size = int(base)
    while size > 40 and measure_text_width(word, size) > max_width:
        size = int(size * max_width / measure_text_width(word, size)) - 2
    return max(40, size)


def big_word_layout(word, base=260, max_width=None):
    """(fontsize, [(char, x_px), ...]) centred, guaranteed inside frame."""
    size = fit_fontsize(word, base, max_width)
    widths = [measure_text_width(c, size) for c in word]
    total_w = sum(widths)
    x = (W - total_w) / 2
    layout = []
    for ch, wpx in zip(word, widths):
        layout.append((ch, round(x, 1)))
        x += wpx
    return size, layout


def fit_wrapped_text(text, base=72, max_width=None, max_lines=3):
    """(fontsize, wrapped_text) guaranteed inside max_width (92% frame).

    Regression: hook "Your Month = Your One Piece Character" at fixed 72px
    wrapped by character count only and clipped both edges. Now lines are
    wrapped by measured pixel width and the font shrinks until every line
    fits, with safe margins.
    """
    max_width = max_width or int(W * 0.92)
    words = str(text).split()
    size = int(base)
    while size >= 36:
        lines, cur = [], ""
        for w in words:
            trial = f"{cur} {w}".strip()
            if cur and measure_text_width(trial, size) > max_width:
                lines.append(cur)
                cur = w
            else:
                cur = trial
        if cur:
            lines.append(cur)
        if len(lines) <= max_lines and all(
                measure_text_width(l, size) <= max_width for l in lines):
            return size, "\n".join(lines)
        size -= 6
    # Last resort: smallest size, hard-wrap by measured width.
    size = 36
    lines, cur = [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if cur and measure_text_width(trial, size) > max_width:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return size, "\n".join(lines[:max_lines])


# ---------------------------------------------------------------- clips
# ------------------------------------------------- yt-dlp client ladder
# Cookie-free first (Bharat: skip adding cookies). edit-styles run #7
# was bot-blocked on every download ("Sign in to confirm you're not a
# bot") with yt-dlp's default clients and flagged cookies present.
# Per yt-dlp's PO Token Guide, the recommended setup is the mweb
# client plus a GVS PO Token from a provider plugin; we use
# bgutil-ytdlp-pot-provider (pip plugin + local HTTP server on
# 127.0.0.1:4416, started by the workflow). android_vr, web_embedded
# and tv need no PO Token, so they are the cookie-free fallbacks.
# visionos is deliberately dropped. Cookies, if a file is present,
# are only the LAST attempt (mweb + cookies + POT): flagged cookies
# can make bot-checks worse, not better. Caveat: a PO Token does not
# bypass IP-based login restrictions -- datacenter IPs may still be
# bot-checked, which is exactly why the ladder tries several clients.
YTDLP_DEFAULT_CLIENTS = ("mweb", "android_vr", "web_embedded", "tv")
YTDLP_POT_CLIENTS = frozenset({"mweb", "web"})
YTDLP_DEFAULT_POT_BASE_URL = "http://127.0.0.1:4416"
_BOT_CHECK_MARKERS = ("sign in to confirm", "not a bot",
                      "login_required", "confirm you're not a bot",
                      "confirm you’re not a bot")
_DEFINITIVE_MARKERS = ("video unavailable", "private video",
                       "this video is no longer available",
                       "removed by the uploader", "account associated "
                       "with this video has been terminated")


def _cookies_file(env=None):
    env = os.environ if env is None else env
    cookies = (env.get("YOUTUBE_COOKIES_FILE") or "").strip()
    if cookies and Path(cookies).exists() \
            and Path(cookies).stat().st_size > 0:
        return cookies
    return ""


def ytdlp_attempts(env=None):
    """Ordered yt-dlp attempts: [{client, cookies, label}, ...].

    Cookie-free ladder first; a cookies attempt (mweb + POT) is
    appended last when YTDLP_USE_COOKIES=auto (default) and a cookies
    file exists, prepended when =first, and omitted when =never.
    YTDLP_CLIENTS (comma list) overrides the cookie-free clients;
    visionos is always dropped.
    """
    env = os.environ if env is None else env
    raw = (env.get("YTDLP_CLIENTS") or "").strip()
    clients = []
    for c in (raw.split(",") if raw else YTDLP_DEFAULT_CLIENTS):
        c = c.strip().lower()
        if c and c != "visionos" and c not in clients:
            clients.append(c)
    if not clients:
        clients = list(YTDLP_DEFAULT_CLIENTS)
    attempts = [{"client": c, "cookies": False, "label": c}
                for c in clients]
    mode = (env.get("YTDLP_USE_COOKIES") or "auto").strip().lower()
    if mode not in ("auto", "never", "first"):
        print(f"[yt-dlp] ignoring invalid YTDLP_USE_COOKIES={mode!r} "
              "(want auto|never|first); using auto")
        mode = "auto"
    if mode != "never" and _cookies_file(env):
        cookie_attempt = {"client": "mweb", "cookies": True,
                          "label": "mweb+cookies"}
        if mode == "first":
            attempts.insert(0, cookie_attempt)
        else:
            attempts.append(cookie_attempt)
    return attempts


def _ytdlp_args(attempt=None, env=None):
    """yt-dlp args for one ladder attempt (default: first attempt)."""
    env = os.environ if env is None else env
    if attempt is None:
        attempt = ytdlp_attempts(env)[0]
    # Hard socket timeout: a stalled download must fail fast, never hang
    # the render (movie run #27 hung 30m+ with no timeouts). Low retry
    # counts: a bot-check on one client should move to the next client
    # quickly, not burn minutes retrying the same client.
    args = ["--socket-timeout", "30", "--retries", "2",
            "--extractor-retries", "1", "--fragment-retries", "2",
            "--extractor-args",
            f"youtube:player_client={attempt['client']}"]
    if attempt["client"] in YTDLP_POT_CLIENTS:
        pot_url = (env.get("YTDLP_POT_BASE_URL")
                   or YTDLP_DEFAULT_POT_BASE_URL).strip()
        if pot_url.lower() not in ("", "none", "off"):
            args += ["--extractor-args",
                     f"youtubepot-bgutilhttp:base_url={pot_url}"]
    if attempt.get("cookies"):
        cookies = _cookies_file(env)
        if cookies:
            args += ["--cookies", cookies]
    for runtime in ("deno", "node"):
        exe = shutil.which(runtime)
        if exe:
            args += ["--js-runtimes", runtime]
            break
    return args


def _is_bot_check(text):
    text = (text or "").lower()
    return any(m in text for m in _BOT_CHECK_MARKERS)


def _is_definitive_failure(text):
    """Unavailable/private/removed: no other client will fix it."""
    text = (text or "").lower()
    return any(m in text for m in _DEFINITIVE_MARKERS)


def _search_ok(proc):
    """Flat search succeeded if it returned parseable JSON entries
    (zero entries is a real answer; a bot-check returns no JSON)."""
    if proc is None or proc.returncode != 0:
        return False
    try:
        return "entries" in json.loads(proc.stdout or "{}")
    except Exception:
        return False


def _clean_partials(outdir, prefix):
    for p in Path(outdir).glob(f"{prefix}*.part"):
        try:
            p.unlink()
        except OSError:
            pass


def _run_ytdlp(extra_args, timeout, label, is_success=None,
               on_failure=None):
    """Run yt-dlp through the client ladder for ONE candidate.

    Total attempts are capped at the ladder length (YTDLP_MAX_ATTEMPTS
    can lower it) and `timeout` is the total budget across attempts,
    so one candidate can never explode into 5 x timeout. Bot-checks
    move to the next client after a short backoff
    (YTDLP_CLIENT_BACKOFF_SECONDS, default 2, max 10). Returns the
    successful CompletedProcess, or None if every attempt failed.
    """
    attempts = ytdlp_attempts()
    try:
        cap = int(os.environ.get("YTDLP_MAX_ATTEMPTS") or 0)
    except ValueError:
        cap = 0
    if cap > 0:
        attempts = attempts[:cap]
    try:
        backoff = float(os.environ.get(
            "YTDLP_CLIENT_BACKOFF_SECONDS") or 2)
    except ValueError:
        backoff = 2.0
    backoff = min(max(backoff, 0.0), 10.0)
    deadline = time.monotonic() + timeout
    for i, attempt in enumerate(attempts, 1):
        remaining = deadline - time.monotonic()
        if remaining <= 5:
            print(f"[yt-dlp] {label}: time budget exhausted after "
                  f"{i - 1} attempt(s)")
            break
        print(f"[yt-dlp] {label}: attempt {i}/{len(attempts)} "
              f"client={attempt['label']} "
              f"cookies={'yes' if attempt['cookies'] else 'no'}")
        cmd = [sys.executable, "-m", "yt_dlp", *_ytdlp_args(attempt),
               *extra_args]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True,
                                  timeout=remaining)
        except Exception as e:
            print(f"[yt-dlp] {label}: client={attempt['label']} "
                  f"failed ({e})")
            proc = None
        if proc is not None:
            ok = (is_success(proc) if is_success is not None
                  else proc.returncode == 0)
            if ok:
                print(f"[yt-dlp] {label}: success "
                      f"client={attempt['label']} "
                      f"(attempt {i}/{len(attempts)})")
                return proc
            output = (proc.stdout or "") + (proc.stderr or "")
            for line in output.splitlines()[-2:]:
                print("[yt-dlp]", line[:200])
            if _is_definitive_failure(output):
                print(f"[yt-dlp] {label}: unavailable on "
                      f"client={attempt['label']}; not trying "
                      "other clients")
                if on_failure:
                    on_failure()
                return None
            reason = ("bot-check" if _is_bot_check(output)
                      else f"exit {proc.returncode}")
            print(f"[yt-dlp] {label}: client={attempt['label']} "
                  f"failed ({reason})")
        if on_failure:
            on_failure()
        if i < len(attempts) and backoff:
            time.sleep(backoff)
    print(f"[yt-dlp] {label}: all {len(attempts)} attempt(s) failed "
          f"(clients: {', '.join(a['label'] for a in attempts)})")
    return None


# Up to 1080p, strongly preferring >=720p sources (720p cap + full-frame
# 1080x1920 crop was the upscale blur in Bharat's anime output).
CLIP_FORMAT = ("bv*[height<=1080][height>=720][ext=mp4]/"
               "bv*[height<=1080][height>=720]/"
               "bv*[height<=1080][ext=mp4]/bv*[height<=1080]/"
               "b[height<=1080]")


def _search_candidates(query, per_query=8):
    """yt-dlp flat search -> candidate dicts (id/title/uploader/url/...)."""
    proc = _run_ytdlp(["--no-playlist", "--flat-playlist", "-J",
                       f"ytsearch{per_query}:{query}"],
                      timeout=180, label=f"clips search {query!r}",
                      is_success=_search_ok)
    if proc is None:
        print(f"[clips] search failed on every client: {query}")
        return []
    try:
        data = json.loads(proc.stdout or "{}")
    except Exception as e:
        print(f"[clips] search failed ({e}): {query}")
        return []
    out = []
    for e in data.get("entries") or []:
        if not e or not e.get("id"):
            continue
        out.append({"id": e["id"], "title": e.get("title") or "",
                    "uploader": e.get("uploader") or e.get("channel") or "",
                    "duration": e.get("duration"),
                    "height": e.get("height"),
                    "url": e.get("webpage_url") or e.get("url")
                    or f"https://www.youtube.com/watch?v={e['id']}"})
    return out


def _download_one(cand, outdir, prefix, timeout=420, with_audio=False):
    """Download one validated candidate at up to 1080p. Path or None.

    with_audio merges best audio too (dialogue hook needs original
    audio; the default bv* format is video-only).
    """
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    before = set(outdir.glob("*.mp4"))
    fmt = ("bv*[height<=1080][height>=720]+ba/bv*[height<=1080]+ba/"
           "b[height<=1080]" if with_audio else CLIP_FORMAT)

    def got_clips():
        # Prefix-filtered: bollywood downloads run 3-way parallel into
        # one outdir, so another job's file must not count as ours.
        return sorted((q for q in outdir.glob(f"{prefix}_*.mp4")
                       if q not in before and q.stat().st_size > 10000),
                      key=lambda q: q.stat().st_mtime)

    _run_ytdlp(["--no-playlist", "-f", fmt,
                "--merge-output-format", "mp4",
                "--max-filesize", "200M",
                "--match-filter", "duration < 1200",
                "-o", str(outdir / f"{prefix}_%(id)s.%(ext)s"),
                cand["url"]],
               timeout=timeout, label=f"clip {cand['title']!r}",
               is_success=lambda proc: bool(got_clips()),
               on_failure=lambda: _clean_partials(outdir, prefix))
    got = got_clips()
    return got[0] if got else None


def download_clips(queries, outdir, max_clips=3, per_query=8):
    """Search + download public clips with candidate fallback.

    Candidates are scored (HD, edit/scene titles) and subtitle-heavy
    titles are deprioritised. Returns list of Paths; raises if none.
    """
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    got, seen = [], set()
    for qi, query in enumerate(queries):
        if len(got) >= max_clips:
            break
        cands = [c for c in _search_candidates(query, per_query)
                 if c["id"] not in seen]
        cands.sort(key=candidate_score, reverse=True)
        for cand in cands:
            if len(got) >= max_clips:
                break
            seen.add(cand["id"])
            if is_subtitle_heavy(cand["title"]):
                print(f"[clips] skip subtitle-heavy: {cand['title']!r}")
                continue
            print(f"[clips] {query} -> {cand['title']!r}")
            path = _download_one(cand, outdir, f"clip{qi}")
            if path:
                got.append(path)
    if not got:
        raise RuntimeError(
            "No clips downloaded: every yt-dlp client in the cookie-free "
            "ladder (mweb+POT, android_vr, web_embedded, tv) failed -- "
            "check the POT server on 127.0.0.1:4416, or supply "
            "--source-clips.")
    return got[:max_clips]


def download_character_clips(chars, outdir, per_char=1, per_query=8):
    """One clip set PER CHARACTER for anime_ranking.

    Returns [(char, [paths]), ...] in the same rank order as `chars`
    (#5 first ... #1 last). A candidate is only used for a rank if its
    title names that character. If a character cannot be found, a
    generic search is tried and the rank is RELABELLED to whichever
    known character the downloaded clip actually names -- a label never
    sits on another character's footage. Ranks with no usable clip are
    dropped (structure renumbers) rather than mismatched.
    """
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    blocks, used_chars, seen = [], set(), set()

    def try_queries(queries, want_char, prefix):
        paths = []
        for query in queries:
            if len(paths) >= per_char:
                break
            cands = [c for c in _search_candidates(query, per_query)
                     if c["id"] not in seen]
            cands.sort(key=candidate_score, reverse=True)
            for cand in cands:
                if len(paths) >= per_char:
                    break
                if is_subtitle_heavy(cand["title"]):
                    print(f"[clips] skip subtitle-heavy: {cand['title']!r}")
                    continue
                actual = character_in_title(cand["title"])
                if want_char and actual != want_char:
                    print(f"[clips] reject for {want_char}: "
                          f"{cand['title']!r} (names {actual})")
                    continue
                if not want_char and (not actual or actual in used_chars):
                    continue
                seen.add(cand["id"])
                print(f"[clips] {want_char or actual}: {cand['title']!r}")
                path = _download_one(cand, outdir, prefix)
                if path:
                    paths.append(path)
                    if not want_char:
                        return actual, paths
        return want_char, paths

    for char in chars:
        _, paths = try_queries(character_queries(char), char,
                               f"char_{char.lower()}")
        if paths:
            blocks.append((char, paths))
            used_chars.add(char)
            continue
        print(f"[clips] no validated {char} clip; generic fallback "
              "with relabel")
        actual, paths = try_queries(
            ["One Piece edit AMV 4k", "One Piece best moments edit"],
            None, "char_fallback")
        if paths and actual:
            print(f"[clips] rank relabelled {char} -> {actual}")
            blocks.append((actual, paths))
            used_chars.add(actual)
        else:
            print(f"[clips] dropping rank for {char} (no honest clip)")
    if not blocks:
        raise RuntimeError(
            "No character clips downloaded: every yt-dlp client in the "
            "cookie-free ladder failed -- check the POT server on "
            "127.0.0.1:4416, or supply --source-clips.")
    return blocks


def download_bollywood_clips(topic, outdir, max_montage=3, per_query=8):
    """Dialogue hook clip + montage clips for bollywood_romance.

    Every candidate title must name the film (BR.title_matches_film);
    subtitle-heavy titles are skipped. Downloads run bounded-parallel
    (3 workers) with per-download timeouts. Returns
    (dialogue_clip_or_None, [montage_clips]); raises if no montage clip
    could be downloaded. A missing dialogue clip is not fatal -- the
    edit becomes montage-only, like some reference reels.
    """
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    entry = topic.get("entry") or {"film": topic.get("film", "")}

    def validated(query):
        cands = [c for c in _search_candidates(query, per_query)
                 if BR.title_matches_film(entry, c["title"])
                 and not is_subtitle_heavy(c["title"])]
        cands.sort(key=candidate_score, reverse=True)
        return cands

    # Collect download jobs first (searches are sequential + bounded),
    # then download in parallel. Dialogue first so it wins dedupe.
    jobs, seen = [], set()
    dialogue_cands = validated(topic.get("dialogue_query", ""))
    if dialogue_cands:
        cand = dialogue_cands[0]
        seen.add(cand["id"])
        jobs.append(("dialogue", cand))
        print(f"[bollywood] dialogue: {cand['title']!r}")
    else:
        print("[bollywood] no validated dialogue clip; montage only")
    montage = 0
    for query in topic.get("queries", []):
        if montage >= max_montage:
            break
        for cand in validated(query):
            if montage >= max_montage:
                break
            if cand["id"] in seen:
                continue
            seen.add(cand["id"])
            jobs.append((f"montage{montage}", cand))
            print(f"[bollywood] montage: {cand['title']!r}")
            montage += 1
    if not any(name.startswith("montage") for name, _ in jobs):
        raise RuntimeError(
            f"No validated clips for {entry.get('film')!r} "
            "(YouTube bot-check on every ladder client, or title "
            "mismatch?). Check the POT server on 127.0.0.1:4416, or "
            "supply --source-clips.")
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(_download_one, cand, outdir, name, 420,
                          name == "dialogue"): name
                for name, cand in jobs}
        for fut in concurrent.futures.as_completed(futs):
            try:
                results[futs[fut]] = fut.result()
            except Exception as e:
                print(f"[bollywood] download error ({e})")
                results[futs[fut]] = None
    dialogue = results.get("dialogue")
    clips = [results[name] for name, _ in jobs
             if name.startswith("montage") and results.get(name)]
    if not clips and dialogue:  # montage failed; dialogue clip carries it
        clips = [dialogue]
    if not clips:
        raise RuntimeError(
            f"Clip downloads failed for {entry.get('film')!r}: every "
            "yt-dlp client in the cookie-free ladder failed (check "
            "the POT server on 127.0.0.1:4416).")
    return dialogue, clips


# ------------------------------------------------- Pixabay stock fallback
STOCK_STYLES = ("bollywood_romance", "anime_ranking",
                "positive_villain", "marvel_beatsync", "taarak_mehta",
                "anime_fight_vs")
STOCK_QUERIES = SC.STYLE_QUERIES
# Generic on-screen labels for stock anime ranks (#5 first): stock
# animation must never be labelled with a character who is not in it.
STOCK_RANK_LABELS = ["Neon Nights", "City Lights", "Animation",
                     "Dream World", "Top Pick"]


def clip_source(env=None):
    """CLIP_SOURCE=auto|youtube|stock (default auto; invalid -> auto)."""
    env = os.environ if env is None else env
    mode = (env.get("CLIP_SOURCE") or "auto").strip().lower()
    if mode not in ("auto", "youtube", "stock"):
        print(f"[clips] ignoring invalid CLIP_SOURCE={mode!r}; using auto")
        return "auto"
    return mode


def resolve_clips(style, youtube_fn, outdir, count=3, env=None,
                  stock_fn=None):
    """Run the clip source ladder for one style.

    Returns (result, stock_used, attributions). `result` is whatever
    youtube_fn() returns (clips / rank blocks / (dialogue, clips))
    when YouTube wins, or a list of stock clip Paths when stock wins;
    the caller shapes it. auto = YouTube first, stock only on
    failure; stock = stock only; youtube = no fallback. Raises if
    every allowed source fails, naming both failures.
    """
    mode = clip_source(env)
    if style not in STOCK_STYLES or mode == "youtube":
        return youtube_fn(), False, []

    def stock():
        if stock_fn is not None:
            return stock_fn(style, outdir, count)
        return SC.fetch_stock_clips_detailed(style, outdir, count=count)

    if mode == "stock":
        print(f"[stock] CLIP_SOURCE=stock: Pixabay stock only for {style}")
        paths, attributions = stock()
        if not paths:
            raise RuntimeError(
                f"CLIP_SOURCE=stock but no Pixabay stock clips for "
                f"{style} (is the PIXABAY_API_KEY secret set?)")
        return paths, True, attributions
    try:
        return youtube_fn(), False, []
    except Exception as yt_error:
        print(f"[stock] YouTube clip download failed for {style} "
              f"({yt_error}); falling back to Pixabay stock footage")
        paths, attributions = stock()
        if not paths:
            raise RuntimeError(
                f"YouTube clips failed for {style} ({yt_error}) and "
                "Pixabay stock fallback found nothing (is the "
                "PIXABAY_API_KEY secret set?)") from yt_error
        print(f"[stock] FALLBACK ACTIVE for {style}: "
              f"{len(paths)} Pixabay stock clip(s), not YouTube footage")
        return paths, True, attributions


def apply_stock_note(topic, attributions):
    """Copy of topic whose description/caption disclose stock use."""
    note = ("Stock footage: Pixabay (original edit, no show clips)."
            if topic.get("style") == "taarak_mehta" else
            "Stock footage: Pixabay (YouTube clips unavailable).")
    if attributions:
        note += " " + "; ".join(attributions)
    topic = dict(topic)
    topic["description"] = (topic.get("description", "").rstrip()
                            + "\n" + note).strip()
    caption = (topic.get("caption") or "").rstrip()
    topic["caption"] = (caption + "\n" + note).strip() if caption else note
    return topic


def probe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def _font():
    for f in FONT_CANDIDATES:
        if Path(f).exists():
            return f
    return None


def _drawtext(text, size, y, color="white", enable=None, x="(w-text_w)/2",
              box=True):
    """One drawtext per line (escape_drawtext flattens newlines, which
    turned wrapped hooks back into one clipped line). Lines stack
    downward from y, each centred independently."""
    font = _font()
    lines = str(text).split("\n") or [""]
    filters = []
    for i, line in enumerate(lines):
        if i == 0:
            ly = str(y)
        elif str(y).replace(".", "", 1).isdigit():
            ly = f"{float(y) + i * size * 1.3:.0f}"
        else:
            ly = f"({y})+{i * size * 1.3:.0f}"
        parts = [f"text='{escape_drawtext(line)}'", f"fontsize={size}",
                 f"fontcolor={color}", f"x={x}", f"y={ly}",
                 "borderw=4", "bordercolor=black@0.85"]
        if font:
            parts.append(f"fontfile={font}")
        if box:
            parts += ["box=1", "boxcolor=black@0.45", "boxborderw=18"]
        if enable:
            parts.append(f"enable='{enable}'")
        filters.append("drawtext=" + ":".join(parts))
    return ",".join(filters)


def anime_segment_plan(total, n_ranks, beat_grid=None, hook_seconds=2.0,
                       target_cut=2.0):
    """[(start, length, rank_idx)] hook first, then #5..#1 blocks.

    rank_idx -1 is the hook (no rank label); 0..n-1 are the rank blocks
    in order, each shown exactly once (old code cycled ranks per segment:
    #5 #4 #3 #2 #1 #5...). Cuts inside a block snap to the beat grid
    when available; block boundaries stay fixed.
    """
    total = float(total)
    hook = min(hook_seconds, total * 0.2)
    block_len = (total - hook) / max(1, n_ranks)
    bounds = [0.0, hook] + [hook + block_len * (i + 1)
                            for i in range(n_ranks)]
    bounds[-1] = total
    beats = (beat_grid or {}).get("beats") or []
    plan = []
    for bi in range(len(bounds) - 1):
        a, b = bounds[bi], bounds[bi + 1]
        rank_idx = bi - 1
        cuts = [a]
        if bi == 0:
            cuts = [a, b]  # hook is one held shot
        else:
            t = a + target_cut
            while t < b - 0.4:
                cut = t
                if beats:  # snap to nearest beat inside the block
                    near = min(beats, key=lambda x: abs(x - t))
                    if a + 0.4 < near < b - 0.4:
                        cut = near
                if cut > cuts[-1] + 0.3:
                    cuts.append(round(cut, 3))
                t = cut + target_cut
            cuts.append(b)
        for x, y in zip(cuts, cuts[1:]):
            if y - x > 0.05:
                plan.append((round(x, 3), round(y - x, 3), rank_idx))
    return plan


def _segment_filter(style, topic, seg_index, seg_start, seg_len, total,
                    rank_char=None, rank_number=None, show_hook=False):
    """ffmpeg -vf chain for one segment."""
    style = E.norm_edit_style(style)
    default_wm = BR.WATERMARK if style == "bollywood_romance" else "AutoShorts"
    watermark = os.environ.get("EDIT_WATERMARK", default_wm)
    wm_size = 36 if style == "bollywood_romance" else 44
    wm = _drawtext(watermark, wm_size, "h-110", color="white@0.75",
                   box=False, x="w-text_w-40")
    if style == "bollywood_romance":
        # Full-frame warm grade, small lowercase text (reference style):
        # Roman-Hindi dialogue caption during the dialogue hook, then
        # the emotional hook line for the montage. Auto-fit, no box.
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase:"
              f"flags=lanczos,crop={W}:{H},"
              f"eq=saturation=1.12:contrast=1.02:gamma=1.05,"
              f"colorbalance=rs=0.06:gs=0.02:bs=-0.06,"
              f"unsharp=5:5:0.5:5:5:0.0,fps=30,format=yuv420p")
        dialogue_cap, hook_line = BR.overlay_lines(topic)
        dialogue_end = float(topic.get("_dialogue_seconds") or 0)
        in_dialogue = dialogue_end > 0 and seg_start < dialogue_end
        text = dialogue_cap if (in_dialogue and dialogue_cap) else hook_line
        if text:
            size, wrapped = fit_wrapped_text(text, base=46, max_lines=2)
            vf += "," + _drawtext(wrapped, size, "h-360",
                                  color="white@0.95", box=False)
        return vf + "," + wm
    if style == "taarak_mehta":
        # Full-frame warm society grade; hook banner top, character
        # label chip, meme caption bottom (punchline = big yellow).
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase:"
              f"flags=lanczos,crop={W}:{H},"
              f"eq=saturation=1.18:contrast=1.04,"
              f"unsharp=5:5:0.5:5:5:0.0,fps=30,format=yuv420p")
        hook, label, caption, is_punch = TM.overlay_for(
            topic, seg_start, total)
        if hook:
            size, wrapped = fit_wrapped_text(hook, base=64, max_lines=3)
            vf += "," + _drawtext(wrapped, size, "120", color="yellow")
        if label:
            size, wrapped = fit_wrapped_text(label, base=52, max_lines=1)
            vf += "," + _drawtext(wrapped, size, "470", color="white")
        if caption:
            size, wrapped = fit_wrapped_text(
                caption, base=84 if is_punch else 68, max_lines=3)
            vf += "," + _drawtext(
                wrapped, size, "h-430",
                color="yellow" if is_punch else "white")
        return vf + "," + wm
    if style == "anime_ranking":
        # Gentle grade only: saturation 1.45 blew out colours in the real
        # output. Lanczos scale + mild unsharp counters upscale softness.
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase:"
              f"flags=lanczos,crop={W}:{H},"
              f"eq=saturation=1.15:contrast=1.03,"
              f"unsharp=5:5:0.6:5:5:0.0,fps=30,format=yuv420p")
        if show_hook:
            size, hook = fit_wrapped_text(topic["hook"], base=76)
            vf += "," + _drawtext(hook, size, "140")
        if rank_char and rank_number:
            label = f"#{rank_number}  {rank_char}"
            size, label = fit_wrapped_text(label, base=88, max_lines=1)
            vf += "," + _drawtext(label, size, "h-320", color="yellow")
        return vf + "," + wm
    # letterboxed styles
    vf = (f"scale={W}:-2:force_original_aspect_ratio=decrease:"
          f"flags=lanczos,"
          f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black,"
          f"eq=saturation=1.05:contrast=1.02,unsharp=5:5:0.4:5:5:0.0,"
          f"fps=30,format=yuv420p")
    if style == "marvel_beatsync":
        word = topic.get("word", "HERO")
        # letters appear one per beat; font auto-fits 92% of frame width
        # (fixed 260px clipped WAKANDA's W at the left edge)
        reveals = topic.get("_reveal_times") or letter_reveal_times(
            word, topic.get("_beat_grid"), total)
        size, layout = big_word_layout(word)
        for li, (ch, x_px) in enumerate(layout):
            appear = reveals[li] if li < len(reveals) else li * 0.5
            vf += "," + _drawtext(
                ch, size, "(h-text_h)/2-560", color="white", box=False,
                x=f"{x_px:.0f}",
                enable=f"gte(t+{seg_start:.2f}\\,{appear:.2f})")
        nsize, ntext = fit_wrapped_text(topic.get("name", ""), base=64,
                                        max_lines=1)
        vf += "," + _drawtext(ntext, nsize, "h-260", color="yellow")
    elif style == "positive_villain":
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+",
                                                 topic.get("narration", "")) if s.strip()]
        if sentences:
            per = total / len(sentences)
            for si, sent in enumerate(sentences):
                a, b = si * per, (si + 1) * per
                if b <= seg_start or a >= seg_start + seg_len:
                    continue
                csize, ctext = fit_wrapped_text(sent, base=58)
                vf += "," + _drawtext(
                    ctext, csize, "h-430",
                    enable=(f"between(t+{seg_start:.2f}\\,{a:.2f}\\,{b:.2f})"))
        tsize, ttext = fit_wrapped_text(topic.get("title", ""), base=66)
        vf += "," + _drawtext(ttext, tsize, "110", color="yellow")
    return vf + "," + wm


def compose(style, topic, clips, out_path, workdir, music_path=None,
            narration_path=None, duration=None, beat_grid=None,
            music_mode="synth", rank_blocks=None, dialogue_clip=None):
    """Render the final 1080x1920 mp4. Returns Path(out_path)."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    total = float(duration or topic.get("duration") or 30)
    style = E.norm_edit_style(style)
    if style == "random":
        style = "marvel_beatsync"
    seg_len = {"marvel_beatsync": 0.75, "anime_ranking": 2.0,
               "positive_villain": 4.0,
               "bollywood_romance": 1.6, "taarak_mehta": 1.2}.get(style, 2.0)
    dialogue_seconds = 0.0
    if style == "bollywood_romance":
        dialogue_seconds = BR.dialogue_window(
            total, topic.get("dialogue_seconds", BR.DIALOGUE_SECONDS),
            has_dialogue_clip=bool(dialogue_clip))
        topic = dict(topic, _dialogue_seconds=dialogue_seconds)
        print(f"[compose] bollywood dialogue hook: {dialogue_seconds}s "
              f"original audio, then montage")
    # Normalise every plan entry to (start, length, rank_idx|None).
    blocks = None
    if style == "anime_ranking":
        blocks = rank_blocks or [(c, clips) for c in topic.get("chars", [])]
        if not blocks:
            blocks = [("One Piece", clips)]
        plan = anime_segment_plan(total, len(blocks), beat_grid,
                                  target_cut=seg_len)
        print(f"[compose] anime structure: hook + "
              f"{[f'#{len(blocks)-i} {c}' for i, (c, _) in enumerate(blocks)]}"
              f" ({len(plan)} segments)")
    elif beat_grid and style in ("marvel_beatsync", "bollywood_romance",
                                  "taarak_mehta"):
        plan = [(a, b, None)
                for a, b in beat_segment_plan(total, beat_grid, seg_len)]
        topic = dict(topic, _beat_grid=beat_grid,
                     _reveal_times=letter_reveal_times(
                         topic.get("word", ""), beat_grid, total))
        print(f"[compose] cuts on beat grid ({beat_grid['bpm']} BPM): "
              f"{len(plan)} segments")
    else:
        plan = [(a, b, None) for a, b in segment_plan(total, seg_len)]
    # Clip pool per segment: anime segments only ever see their own
    # rank block's clips (hook borrows the #5 block, unlabelled).
    def seg_clips(rank_idx):
        if blocks is None:
            return clips
        return blocks[max(0, rank_idx)][1] or clips
    all_clips = []
    for _, _, r in plan:
        for c in seg_clips(r):
            if c not in all_clips:
                all_clips.append(c)
    durations = {c: probe_duration(c) for c in all_clips}
    usage = {}
    for _, _, r in plan:
        for c in seg_clips(r):
            usage[c] = usage.get(c, 0) + 1
    offsets = {c: spread_offsets(durations[c], max(1, usage.get(c, 1)),
                                 seg_len) for c in all_clips}
    assignments, _use = [], {}
    for i, (seg_start, _, r) in enumerate(plan):
        if dialogue_clip and seg_start < dialogue_seconds:
            # Dialogue hook: one continuous piece of the dialogue clip
            # (offset advances with segment start, audio stays in sync).
            base = min(4.0, max(0.0, probe_duration(dialogue_clip)
                                - dialogue_seconds - 2.0))
            assignments.append((dialogue_clip, round(base + seg_start, 3)))
            continue
        pool = seg_clips(r)
        clip = pool[i % len(pool)]
        use = _use.get(clip, 0)
        _use[clip] = use + 1
        assignments.append((clip, offsets[clip][use % len(offsets[clip])]))
    # Segments are independent ffmpeg encodes; render them in parallel
    # (subprocess waits release the GIL). EDIT_WORKERS overrides the worker
    # count; x264 threads are split across workers so they do not oversubscribe
    # the runner's cores. Order of seg_files stays plan order regardless of
    # completion order.
    cpu = os.cpu_count() or 1
    workers = max(1, int(os.environ.get("EDIT_WORKERS") or min(4, cpu)))
    threads = max(1, cpu // workers)
    # Quality encode: segments render in parallel, so medium/crf17 is
    # still fast and visibly cleaner than veryfast/crf20.
    preset = os.environ.get("EDIT_X264_PRESET", "medium")
    crf = os.environ.get("EDIT_X264_CRF", "17")

    def render_segment(i_start_length):
        i, (start, length, rank_idx) = i_start_length
        clip, off = assignments[i]
        seg = workdir / f"seg{i:03d}.mp4"
        rank_char = rank_number = None
        if blocks is not None and rank_idx is not None and rank_idx >= 0:
            rank_char = blocks[rank_idx][0]
            rank_number = len(blocks) - rank_idx
        vf = _segment_filter(style, topic, i, start, length, total,
                             rank_char=rank_char, rank_number=rank_number,
                             show_hook=(rank_idx == -1))
        vf += f",tpad=stop_mode=clone:stop_duration={length:.2f}"
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{off:.2f}",
               "-stream_loop", "-1", "-i", str(clip)]
        if style == "bollywood_romance" and start >= dialogue_seconds:
            cmd += ["-f", "lavfi", "-i",
                    "anullsrc=channel_layout=stereo:sample_rate=44100"]
        cmd += ["-t", f"{length:.2f}", "-vf", vf]
        if style == "bollywood_romance":
            # Every segment carries an AAC track so concat-copy works:
            # original dialogue audio inside the hook window, silence
            # after it (music is mixed over the whole video later).
            if start < dialogue_seconds:
                cmd += ["-af", "loudnorm=I=-16:TP=-1.5:LRA=11,apad",
                        "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
                        "-ac", "2"]
            else:
                cmd += ["-map", "0:v", "-map", "1:a",
                        "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
                        "-ac", "2", "-shortest"]
        else:
            cmd += ["-an"]
        cmd += ["-c:v", "libx264", "-preset", preset, "-crf", crf,
                "-threads", str(threads), str(seg)]
        subprocess.run(cmd, check=True, timeout=600)
        return seg

    t0 = time.time()
    if workers == 1 or len(plan) == 1:
        seg_files = [render_segment(x) for x in enumerate(plan)]
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            seg_files = list(ex.map(render_segment, enumerate(plan)))
    print(f"[compose] {len(plan)} segments, {workers} workers, "
          f"{time.time() - t0:.1f}s")
    concat_list = workdir / "concat.txt"
    concat_list.write_text("".join(f"file '{p.resolve()}'\n" for p in seg_files))
    silent = workdir / "silent.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(concat_list), "-c", "copy", str(silent)], check=True)

    # audio: prepared trending/local music > synth beat > off;
    # narration mixed on top if present (music ducked under voice)
    if music_mode == "off" and not (music_path and Path(music_path).exists()):
        music_input = ["-f", "lavfi", "-i",
                       "anullsrc=channel_layout=stereo:sample_rate=44100"]
    elif music_path and Path(music_path).exists():
        music_input = ["-stream_loop", "-1", "-i", str(music_path)]
    else:
        music = synth_beat(workdir / "beat.wav", total,
                           bpm=128 if style == "marvel_beatsync" else 100,
                           funk=(style == "anime_ranking"))
        music_input = ["-i", str(music)]
    if style == "bollywood_romance":
        # Dialogue (in silent.mp4's audio track) + romantic song ducked
        # under the dialogue hook, full level for the montage.
        duck = (f"volume=0.18:enable='lt(t,{dialogue_seconds:.2f})',"
                f"volume=1.0:enable='gte(t,{dialogue_seconds:.2f})'")
        cmd = ["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1",
               "-i", str(silent),
               *music_input,
               "-filter_complex",
               f"[1:a]{duck},apad[m];[0:a]volume=1.0,apad[d];"
               "[m][d]amix=inputs=2:duration=longest:dropout_transition=0[a]",
               "-map", "0:v", "-map", "[a]", "-t", f"{total:.2f}",
               "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", str(out_path)]
    elif narration_path and Path(narration_path).exists():
        cmd = ["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1",
               "-i", str(silent),
               *music_input, "-i", str(narration_path),
               "-filter_complex",
               "[1:a]volume=0.25,apad[m];[2:a]volume=1.0,apad[n];"
               "[m][n]amix=inputs=2:duration=longest:dropout_transition=0[a]",
               "-map", "0:v", "-map", "[a]", "-t", f"{total:.2f}",
               "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", str(out_path)]
    else:
        cmd = ["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1",
               "-i", str(silent),
               *music_input, "-map", "0:v", "-map", "1:a",
               "-t", f"{total:.2f}", "-c:v", "copy",
               "-c:a", "aac", "-b:a", "160k", str(out_path)]
    subprocess.run(cmd, check=True)
    return Path(out_path)


def make_narration(text, out_path, voice="en-US-ChristopherNeural"):
    """edge-tts narration; raises if unavailable."""
    cmd = [sys.executable, "-m", "edge_tts", "--voice", voice,
           "--text", text, "--write-media", str(out_path)]
    subprocess.run(cmd, check=True, timeout=300)
    return Path(out_path)


def synthetic_clips(outdir, count=2, seconds=30):
    """Generated testsrc clips for local/sample renders (no downloads)."""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    clips = []
    for i in range(count):
        p = outdir / f"synthetic{i}.mp4"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
             "-i", f"testsrc2=size=1280x720:rate=30:duration={seconds}",
             "-f", "lavfi", "-i",
             f"sine=frequency={330 + i * 110}:duration={seconds}",
             "-vf", f"hue=h={i * 70}", "-c:v", "libx264",
             "-preset", "veryfast", "-c:a", "aac", "-shortest",
             str(p)], check=True)
        clips.append(p)
    return clips


def villain_duration(narration_seconds=None, narration_text="",
                     override=None):
    """positive_villain runtime: narration-driven, clamped 35-55s.

    Live bug: ~35-word scripts gave ~14s of TTS and a collapsed video.
    Scripts are now ~120 words; even if TTS fails or returns a stub,
    the estimate from word count keeps the render at 35-55s.
    """
    if override:
        return float(override)
    est = len(str(narration_text).split()) / 2.5  # ~150 wpm
    spoken = float(narration_seconds or 0)
    # A TTS file far shorter than the script estimate is a stub/failure.
    base = spoken if spoken >= max(20.0, est * 0.6) else est
    return round(min(55.0, max(35.0, base + 2.0)), 2)



def _build_meme_cartoon(topic, out_path, script_path, workdir,
                        music_path=None, rng=None):
    """Meme-cartoon render: own 2D renderer, no clip downloads.

    Background meme sound: EDIT_MUSIC=trending tries the validated
    music-pool download (Content ID / mute risk, Bharat's Publish tap is
    the gate); any failure or EDIT_MUSIC=synth uses the synthesised
    funny loop + meme SFX inside meme_cartoon (zero-claim).
    """
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    mode = E.norm_edit_music(os.environ.get("EDIT_MUSIC", "trending"))
    local_file = music_path or os.environ.get("EDIT_MUSIC_FILE", "").strip()
    music, track = None, None
    if mode != "off":
        try:
            if local_file and Path(local_file).exists():
                music = Path(local_file)
                track = {"title": Path(local_file).stem, "artist": ""}
            elif mode == "trending":
                track = pick_track(
                    "hindi_meme_cartoon",
                    os.environ.get("EDIT_MUSIC_TRACK", ""), rng)
                if track:
                    print(f"[music] track: {track_credit(track)}")
                    music = download_music(track, workdir / "music")
            if not music:
                print("[music] meme sound unavailable; synth SFX fallback")
                track = None
        except Exception as e:  # music must never kill the render
            print(f"[music] failed ({e}); synth SFX fallback")
            music, track = None, None
    MC.render(topic["scenario"], out_path, workdir / "meme",
              music_path=music)
    description = topic["description"]
    if track and music:
        description += "\n" + track_credit(track)
    script = {"title": topic["title"], "description": description,
              "caption": topic.get("caption", ""), "tags": topic["tags"],
              "style": "hindi_meme_cartoon", "ranks": [],
              "music": (track_credit(track) if track and music else mode)}
    Path(script_path).write_text(
        json.dumps(script, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"[done] hindi_meme_cartoon: {out_path} "
          f"({Path(out_path).stat().st_size} bytes) "
          f"title={topic['title']!r}")
    return script


def _build_anime_fight(topic, out_path, script_path, workdir,
                       source_clips=None, synthetic=False, duration=None):
    """Original fight render; Pixabay plates optional, synth audio.

    Never downloads anime/show clips. Stock plates (when the
    PIXABAY_API_KEY secret is present) blend into the arena and are
    disclosed; without them the procedural arena renders alone.
    """
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    clips, attributions = [], []
    if source_clips:
        clips = [Path(c) for c in source_clips]
    elif not synthetic:
        try:
            clips, attributions = SC.fetch_stock_clips_detailed(
                "anime_fight_vs", workdir / "clips", count=3,
                queries=topic.get("stock_queries"))
        except Exception as e:  # plates are optional, never fatal
            print(f"[anime_fight] stock plates unavailable ({e}); "
                  "procedural arena only")
            clips, attributions = [], []
    stock_used = bool(clips and attributions)
    if stock_used:
        topic = apply_stock_note(topic, attributions)
        print(f"[stock] anime_fight_vs arena plates: Pixabay "
              f"({len(clips)} clip(s)); caption discloses it")
    total = float(duration or topic.get("duration") or AF.DURATION)
    AF.render(topic, out_path, workdir / "fight",
              stock_clips=clips, duration=total)
    script = {"title": topic["title"], "description": topic["description"],
              "caption": topic.get("caption", ""), "tags": topic["tags"],
              "style": "anime_fight_vs", "ranks": [],
              "music": "synth (original beat + SFX)",
              "clip_source": ("stock (Pixabay) arena plates"
                              if stock_used else
                              "original code-drawn animation"),
              "stock_attributions": attributions}
    Path(script_path).write_text(
        json.dumps(script, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"[done] anime_fight_vs: {out_path} "
          f"({Path(out_path).stat().st_size} bytes) "
          f"title={topic['title']!r}")
    return script


def build(style, topic_override="", out_path="out.mp4", script_path="script.json",
          workdir="edit_work", source_clips=None, synthetic=False,
          music_path=None, duration=None, seed=None):
    """Full build: topic -> clips -> render -> script.json. Returns dict."""
    rng = random.Random(seed)
    style = resolve_style(style, rng)
    topic = pick_topic(style, topic_override, rng)
    workdir = Path(workdir)
    if style == "hindi_meme_cartoon":
        return _build_meme_cartoon(topic, out_path, script_path, workdir,
                                   music_path, rng)
    if style == "anime_fight_vs":
        return _build_anime_fight(topic, out_path, script_path, workdir,
                                  source_clips=source_clips,
                                  synthetic=synthetic, duration=duration)
    rank_blocks = None
    dialogue_clip = None
    stock_used, stock_attributions = False, []
    if style == "taarak_mehta" and not source_clips and not synthetic:
        # Copyright-safe by construction: stock ONLY, never a YouTube
        # show-clip download, whatever CLIP_SOURCE says. youtube_fn
        # raises if ever reached (it is not, mode is forced stock).
        def _no_youtube():
            raise RuntimeError("taarak_mehta never downloads show clips")
        result, stock_used, stock_attributions = resolve_clips(
            style, _no_youtube, workdir / "clips", count=4,
            env={**os.environ, "CLIP_SOURCE": "stock"},
            stock_fn=lambda s, outdir, count: SC.fetch_stock_clips_detailed(
                s, outdir, count=count,
                queries=topic.get("stock_queries")))
        clips = result
    elif style == "bollywood_romance" and not source_clips and not synthetic:
        result, stock_used, stock_attributions = resolve_clips(
            style, lambda: download_bollywood_clips(topic, workdir / "clips"),
            workdir / "clips", count=3)
        if stock_used:
            # No dialogue hook in stock: montage-only romantic edit.
            dialogue_clip, clips = None, result
        else:
            dialogue_clip, clips = result
    elif style == "anime_ranking" and not source_clips and not synthetic:
        # Per-character validated clips; labels always match footage.
        result, stock_used, stock_attributions = resolve_clips(
            style,
            lambda: download_character_clips(topic["chars"],
                                             workdir / "clips"),
            workdir / "clips", count=5)
        if stock_used:
            clips = result
            labels = STOCK_RANK_LABELS[-len(clips):]
            rank_blocks = [(label, [path])
                           for label, path in zip(labels, clips)]
            topic = dict(topic, chars=labels,
                         hook="Top 5 Stock Animation Moments",
                         title="Top 5 Stock Animation Moments")
        else:
            rank_blocks = result
            topic = dict(topic, chars=[c for c, _ in rank_blocks])
            clips = [path for _, paths in rank_blocks for path in paths]
    elif source_clips:
        clips = [Path(c) for c in source_clips]
        if style == "anime_ranking":
            # Supplied clips are taken as per-rank, in #5..#1 order.
            rank_blocks = [(topic["chars"][i], [clips[i % len(clips)]])
                           for i in range(len(topic["chars"]))]
    elif synthetic:
        clips = synthetic_clips(workdir / "clips",
                                count=5 if style == "anime_ranking" else 2)
        if style == "anime_ranking":
            rank_blocks = [(c, [clips[i]])
                           for i, c in enumerate(topic["chars"])]
    else:
        # marvel_beatsync / positive_villain (meme cartoon returned
        # above; supplied/synthetic clips took the branches above).
        clips, stock_used, stock_attributions = resolve_clips(
            style, lambda: download_clips(topic["queries"],
                                          workdir / "clips"),
            workdir / "clips", count=3)
    if stock_used:
        topic = apply_stock_note(topic, stock_attributions)
        if style == "marvel_beatsync":
            # Generic stock city/action footage is not the named
            # character; do not burn his name over it.
            topic = dict(topic, name="HERO")
        print(f"[stock] {style} rendered from Pixabay stock footage; "
              "caption/description disclose it")
    narration = None
    total = duration or topic["duration"]
    if style == "positive_villain":
        narration = workdir / "narration.mp3"
        spoken = None
        for attempt in (1, 2):  # one retry; TTS is flaky
            try:
                make_narration(topic["narration"], narration)
                spoken = probe_duration(narration)
                break
            except Exception as e:
                print(f"[warn] narration attempt {attempt} failed ({e})")
        if spoken is None:
            print("[warn] narration unavailable; captions-only fallback")
            narration = None
        total = villain_duration(spoken, topic["narration"], duration)
        print(f"[villain] narration={spoken}s "
              f"words={len(topic['narration'].split())} total={total}s")
    # ---- music: trending pool > local file > synth beat (never fatal)
    mode = E.norm_edit_music(os.environ.get("EDIT_MUSIC", "trending"))
    local_file = music_path or os.environ.get("EDIT_MUSIC_FILE", "").strip()
    music, beat_grid, track = None, None, None
    if mode != "off":
        try:
            src = None
            if local_file and Path(local_file).exists():
                src = Path(local_file)
                track = {"title": Path(local_file).stem, "artist": ""}
            elif mode == "trending":
                track = pick_track(
                    style, os.environ.get("EDIT_MUSIC_TRACK", ""), rng)
                if track:
                    print(f"[music] track: {track_credit(track)}")
                    src = download_music(track, workdir / "music")
            if src:
                prepared = prepare_music(
                    src, float(total), workdir / "music",
                    start_offset=(track or {}).get("start_offset"))
                if prepared:
                    music = prepared[0]
                    beat_grid = detect_beat_grid(music)
            if not music:
                print("[music] trending unavailable; synth beat fallback")
                track = None
        except Exception as e:  # music must never kill the render
            print(f"[music] failed ({e}); synth beat fallback")
            music, beat_grid, track = None, None, None
    if style == "bollywood_romance" and (source_clips or synthetic):
        # Supplied/synthetic clips: first clip doubles as dialogue hook
        # so the original-audio path is exercised in local renders.
        dialogue_clip = clips[0] if clips else None
    compose(style, topic, clips, out_path, workdir / "render",
            music_path=music, narration_path=narration, duration=total,
            beat_grid=beat_grid, music_mode=mode, rank_blocks=rank_blocks,
            dialogue_clip=dialogue_clip)
    description = topic["description"]
    if track and music:
        description += "\n" + track_credit(track)
    script = {"title": topic["title"], "description": description,
              "caption": topic.get("caption", ""),
              "tags": topic["tags"], "style": style,
              "ranks": ([f"#{len(rank_blocks)-i} {c}"
                         for i, (c, _) in enumerate(rank_blocks)]
                        if rank_blocks else []),
              "music": (track_credit(track) if track and music else mode),
              "clip_source": ("stock (Pixabay)" if stock_used
                              else "youtube" if not (source_clips
                                                     or synthetic)
                              else "supplied/synthetic"),
              "stock_attributions": stock_attributions}
    Path(script_path).write_text(json.dumps(script, indent=1, ensure_ascii=False),
                                 encoding="utf-8")
    print(f"[done] {style}: {out_path} ({Path(out_path).stat().st_size} bytes) "
          f"title={topic['title']!r}")
    return script
