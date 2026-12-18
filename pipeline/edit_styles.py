"""Three short-form edit styles for autoshorts (added 2026-12-19).

Styles (based on references Bharat supplied):
  marvel_beatsync  - letterboxed landscape MCU clips in 1080x1920, fast
                     beat-synced cuts, one huge animated word, watermark.
  anime_ranking    - full-frame saturated anime clips, hook/ranking text
                     overlay, hard cuts, watermark.
  positive_villain - letterboxed MCU villain clips, ironic positive
                     AI narration (edge-tts) with captions.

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
import enums as E

W, H = 1080, 1920
STYLES = ("marvel_beatsync", "anime_ranking", "positive_villain")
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
     "farm in peace. What a caring guy."),
    ("Whiplash", "Whiplash Was a True Social Worker in MCU",
     "Whiplash never wanted fame. He just wanted Tony Stark to give "
     "credit to his father, a worker nobody remembered. Standing up "
     "for a forgotten worker? That is social work."),
    ("Loki", "Loki Was Just Protecting His Brother All Along",
     "Loki looks like chaos. But every trick pushed Thor to become "
     "worthy. Without Loki, there is no hero. Best brother ever."),
    ("Ultron", "Ultron Only Wanted World Peace",
     "Ultron was built for peace, and he took the job seriously. "
     "Too seriously. His heart was in the right place, even if his "
     "plan needed some work."),
    ("Killmonger", "Killmonger Had a Point and You Know It",
     "Killmonger wanted Wakanda to help people who had nothing. "
     "Wrong methods, maybe. But his heart was fighting for the "
     "forgotten. Respect."),
    ("Vulture", "Vulture Was Just a Hardworking Family Man",
     "Adrian Toomes lost his job because of the Avengers. So he "
     "built a business to feed his family. A provider, through "
     "and through."),
]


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
        chars = rng.sample(ANIME_CHARS, 5)
        title = hook[:95]
        queries = [f"one piece {c} best moment official clip" for c in chars[:3]]
        return {"style": style, "hook": hook, "chars": chars, "title": title,
                "queries": queries, "duration": 40,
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
                             "trying to help. What a positive guy.")
        queries = [f"{name} marvel villain scene official clip",
                   f"{name} mcu trailer"]
        return {"style": style, "name": name, "title": title,
                "narration": narration, "queries": queries, "duration": 48,
                "description": f"{title}. Comedy reframing with AI narration. "
                               "Clips: Marvel official trailers/scenes, short "
                               "segments. #marvel #mcu #villain #shorts",
                "tags": ["marvel", "mcu", name.lower(), "villain", "shorts"]}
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
    cmd = [sys.executable, "-m", "yt_dlp", *_ytdlp_args(),
           "--no-playlist", "--flat-playlist", "-J",
           f"ytsearch{per_query}:{query}"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=180)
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
            cmd = [sys.executable, "-m", "yt_dlp", *_ytdlp_args(),
                   "--no-playlist",
                   "-f", "bestaudio[ext=m4a]/bestaudio/best",
                   "--max-filesize", "40M",
                   "--match-filter", "duration < 900",
                   "-o", str(outdir / f"music{qi}_%(id)s.%(ext)s"),
                   cand["url"]]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True,
                                      timeout=420)
            except Exception as e:
                print(f"[music] yt-dlp failed ({e})")
                continue
            for line in (proc.stdout + proc.stderr).splitlines()[-3:]:
                print("[yt-dlp]", line[:200])
            got = sorted((p for p in outdir.glob("music*.*")
                          if p not in before and p.stat().st_size > 20000),
                         key=lambda p: p.stat().st_mtime)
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


# ---------------------------------------------------------------- clips
def _ytdlp_args():
    args = []
    cookies = os.environ.get("YOUTUBE_COOKIES_FILE", "").strip()
    if cookies and Path(cookies).exists() and Path(cookies).stat().st_size > 0:
        args += ["--cookies", cookies]
    for runtime in ("deno", "node"):
        exe = shutil.which(runtime)
        if exe:
            args += ["--js-runtimes", runtime]
            break
    return args


def download_clips(queries, outdir, max_clips=3, per_query=5):
    """Search + download public clips with candidate fallback.

    Returns list of Paths. Raises RuntimeError if nothing downloaded.
    """
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    got = []
    for qi, query in enumerate(queries):
        if len(got) >= max_clips:
            break
        cmd = [sys.executable, "-m", "yt_dlp", *_ytdlp_args(),
               "--no-playlist", "--max-downloads", str(per_query),
               "-f", "bv*[height<=720][ext=mp4]/bv*[height<=720]/b[height<=720]",
               "--merge-output-format", "mp4",
               "--max-filesize", "120M",
               "-o", str(outdir / f"clip{qi}_%(id)s.%(ext)s"),
               f"ytsearch{per_query}:{query}"]
        print("[clips]", " ".join(cmd[:6]), "...", query)
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        for line in (proc.stdout + proc.stderr).splitlines()[-5:]:
            print("[yt-dlp]", line[:200])
        got = sorted(p for p in outdir.glob("clip*.mp4") if p.stat().st_size > 10000)
    if not got:
        raise RuntimeError(
            "No clips downloaded (YouTube bot-check?). Set YOUTUBE_COOKIES_FILE "
            "to a fresh Netscape cookies.txt, or supply --source-clips.")
    return got[:max_clips]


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
    font = _font()
    parts = [f"text='{escape_drawtext(text)}'", f"fontsize={size}",
             f"fontcolor={color}", f"x={x}", f"y={y}",
             "borderw=4", "bordercolor=black@0.85"]
    if font:
        parts.append(f"fontfile={font}")
    if box:
        parts += ["box=1", "boxcolor=black@0.45", "boxborderw=18"]
    if enable:
        parts.append(f"enable='{enable}'")
    return "drawtext=" + ":".join(parts)


def _segment_filter(style, topic, seg_index, seg_start, seg_len, total):
    """ffmpeg -vf chain for one segment."""
    style = E.norm_edit_style(style)
    watermark = os.environ.get("EDIT_WATERMARK", "AutoShorts")
    wm = _drawtext(watermark, 44, "h-110", color="white@0.75", box=False,
                   x="w-text_w-40")
    if style == "anime_ranking":
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
              f"crop={W}:{H},eq=saturation=1.45:contrast=1.08,"
              f"fps=30,format=yuv420p")
        hook = wrap_text(topic["hook"], 20)
        vf += "," + _drawtext(hook, 72, "120")
        chars = topic.get("chars") or []
        if chars:
            rank = seg_index % len(chars)
            label = f"#{len(chars) - rank}  {chars[rank]}"
            vf += "," + _drawtext(label, 84, "h-300", color="yellow")
        return vf + "," + wm
    # letterboxed styles
    vf = (f"scale={W}:-2:force_original_aspect_ratio=decrease,"
          f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black,"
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
        vf += "," + _drawtext(topic.get("name", ""), 64, "h-260",
                              color="yellow")
    elif style == "positive_villain":
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+",
                                                 topic.get("narration", "")) if s.strip()]
        if sentences:
            per = total / len(sentences)
            for si, sent in enumerate(sentences):
                a, b = si * per, (si + 1) * per
                if b <= seg_start or a >= seg_start + seg_len:
                    continue
                vf += "," + _drawtext(
                    wrap_text(sent, 26), 58, "h-430",
                    enable=(f"between(t+{seg_start:.2f}\\,{a:.2f}\\,{b:.2f})"))
        vf += "," + _drawtext(wrap_text(topic.get("title", ""), 24), 66, "110",
                              color="yellow")
    return vf + "," + wm


def compose(style, topic, clips, out_path, workdir, music_path=None,
            narration_path=None, duration=None, beat_grid=None,
            music_mode="synth"):
    """Render the final 1080x1920 mp4. Returns Path(out_path)."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    total = float(duration or topic.get("duration") or 30)
    style = E.norm_edit_style(style)
    if style == "random":
        style = "marvel_beatsync"
    seg_len = {"marvel_beatsync": 0.75, "anime_ranking": 2.0,
               "positive_villain": 4.0}.get(style, 2.0)
    if beat_grid and style in ("marvel_beatsync", "anime_ranking"):
        plan = beat_segment_plan(total, beat_grid, seg_len)
        topic = dict(topic, _beat_grid=beat_grid,
                     _reveal_times=letter_reveal_times(
                         topic.get("word", ""), beat_grid, total))
        print(f"[compose] cuts on beat grid ({beat_grid['bpm']} BPM): "
              f"{len(plan)} segments")
    else:
        plan = segment_plan(total, seg_len)
    durations = [probe_duration(c) for c in clips]
    offsets = [spread_offsets(d, max(1, len(plan) // max(1, len(clips)) + 1),
                              seg_len) for d in durations]
    # Segments are independent ffmpeg encodes; render them in parallel
    # (subprocess waits release the GIL). EDIT_WORKERS overrides the worker
    # count; x264 threads are split across workers so they do not oversubscribe
    # the runner's cores. Order of seg_files stays plan order regardless of
    # completion order.
    cpu = os.cpu_count() or 1
    workers = max(1, int(os.environ.get("EDIT_WORKERS") or min(4, cpu)))
    threads = max(1, cpu // workers)
    preset = os.environ.get("EDIT_X264_PRESET", "veryfast")

    def render_segment(i_start_length):
        i, (start, length) = i_start_length
        ci = i % len(clips)
        off = offsets[ci][(i // len(clips)) % len(offsets[ci])]
        seg = workdir / f"seg{i:03d}.mp4"
        vf = _segment_filter(style, topic, i, start, length, total)
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{off:.2f}",
               "-stream_loop", "-1", "-i", str(clips[ci]),
               "-t", f"{length:.2f}", "-vf", vf, "-an",
               "-c:v", "libx264", "-preset", preset, "-crf", "20",
               "-threads", str(threads), str(seg)]
        subprocess.run(cmd, check=True)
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
    if narration_path and Path(narration_path).exists():
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(silent),
               *music_input, "-i", str(narration_path),
               "-filter_complex",
               "[1:a]volume=0.25[m];[2:a]volume=1.0[n];"
               "[m][n]amix=inputs=2:duration=first:dropout_transition=0[a]",
               "-map", "0:v", "-map", "[a]", "-t", f"{total:.2f}",
               "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", str(out_path)]
    else:
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(silent),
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
             "-vf", f"hue=h={i * 70}", "-c:v", "libx264",
             "-preset", "veryfast", str(p)], check=True)
        clips.append(p)
    return clips


def build(style, topic_override="", out_path="out.mp4", script_path="script.json",
          workdir="edit_work", source_clips=None, synthetic=False,
          music_path=None, duration=None, seed=None):
    """Full build: topic -> clips -> render -> script.json. Returns dict."""
    rng = random.Random(seed)
    style = resolve_style(style, rng)
    topic = pick_topic(style, topic_override, rng)
    workdir = Path(workdir)
    if source_clips:
        clips = [Path(c) for c in source_clips]
    elif synthetic:
        clips = synthetic_clips(workdir / "clips")
    else:
        clips = download_clips(topic["queries"], workdir / "clips")
    narration = None
    total = duration or topic["duration"]
    if style == "positive_villain":
        narration = workdir / "narration.mp3"
        try:
            make_narration(topic["narration"], narration)
            total = duration or min(58, max(30, probe_duration(narration) + 2))
        except Exception as e:  # keep render alive; captions still show
            print(f"[warn] narration failed ({e}); rendering without voice")
            narration = None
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
    compose(style, topic, clips, out_path, workdir / "render",
            music_path=music, narration_path=narration, duration=total,
            beat_grid=beat_grid, music_mode=mode)
    description = topic["description"]
    if track and music:
        description += "\n" + track_credit(track)
    script = {"title": topic["title"], "description": description,
              "tags": topic["tags"], "style": style,
              "music": (track_credit(track) if track and music else mode)}
    Path(script_path).write_text(json.dumps(script, indent=1, ensure_ascii=False),
                                 encoding="utf-8")
    print(f"[done] {style}: {out_path} ({Path(out_path).stat().st_size} bytes) "
          f"title={topic['title']!r}")
    return script
