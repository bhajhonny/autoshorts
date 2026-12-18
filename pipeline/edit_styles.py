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

Music: no copyrighted songs are bundled. By default an original beat is
synthesised locally. To use a licensed/trending track instead, set
EDIT_MUSIC_FILE to an audio file path (in Actions: commit the file or
download it in a workflow step and point the env var at it). Using
commercial music / film & anime clips can trigger Content ID claims,
blocks or demonetisation on YouTube/Facebook/Instagram -- short segments,
attribution in the description and Bharat's approval tap mitigate but do
not remove that risk.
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
    raise ValueError(f"unknown style {style!r}; choose from {STYLES} or 'random'")


def resolve_style(style, rng=None):
    style = (style or "random").strip().lower()
    if style in ("", "random"):
        return (rng or random.Random()).choice(STYLES)
    if style not in STYLES:
        raise ValueError(f"unknown style {style!r}; choose from {STYLES} or 'random'")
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
        # letters appear one per beat across the whole video
        beat = 60.0 / 120
        for li, ch in enumerate(word):
            appear = li * beat
            # centre the word: approximate letter width at fontsize 260
            x = f"(w-{len(word) * 170})/2+{li * 170}"
            vf += "," + _drawtext(
                ch, 260, "(h-text_h)/2-560", color="white", box=False, x=x,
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
            narration_path=None, duration=None):
    """Render the final 1080x1920 mp4. Returns Path(out_path)."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    total = float(duration or topic.get("duration") or 30)
    seg_len = {"marvel_beatsync": 0.75, "anime_ranking": 2.0,
               "positive_villain": 4.0}[style]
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

    # audio: supplied music > synth beat; narration mixed on top if present
    if music_path and Path(music_path).exists():
        music = Path(music_path)
        music_input = ["-stream_loop", "-1", "-i", str(music)]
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
    music = music_path or os.environ.get("EDIT_MUSIC_FILE", "").strip() or None
    compose(style, topic, clips, out_path, workdir / "render",
            music_path=music, narration_path=narration, duration=total)
    script = {"title": topic["title"], "description": topic["description"],
              "tags": topic["tags"], "style": style}
    Path(script_path).write_text(json.dumps(script, indent=1, ensure_ascii=False),
                                 encoding="utf-8")
    print(f"[done] {style}: {out_path} ({Path(out_path).stat().st_size} bytes) "
          f"title={topic['title']!r}")
    return script
