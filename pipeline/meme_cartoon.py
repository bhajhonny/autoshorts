"""hindi_meme_cartoon: @wag_guy-format flat 2D Hindi meme skits.

Format replicated (see ~/workspace/wag-guy-analysis/ANALYSIS.md): one
relatable Indian household/school scenario, top banner hook text in
Roman Hinglish, 3-5 short dialogue beats acted by a recurring flat
cartoon cast (yellow-shirt hero, mummy, papa, dost, behan, teacher),
exaggerated expressions, meme SFX on the punchline, 12-20s vertical,
short Hinglish caption + skull emoji.

Originality: scenarios/lines in meme_scenarios.json are original jokes;
characters are original flat designs drawn with PIL. No wag_guy videos,
artwork, watermark or ripped meme audio are used. Dialogue is voiced by
edge-tts Hindi character voices (the borrowed film-dialogue audio of the
reference cannot be reproduced legally/automatically); meme-sound
equivalents come from the music pool (validated download, Content ID /
mute risk) or the synthesised SFX + funny loop here (zero-claim).
"""
import json
import math
import os
import random
import struct
import subprocess
import sys
import wave
from pathlib import Path

W, H, FPS = 720, 1280, 24
POOL_PATH = Path(__file__).with_name("meme_scenarios.json")
WATERMARK = "@joshi____bharat"
SETS = {"living_room", "bedroom", "kitchen", "classroom", "street",
        "rooftop"}
EXPRS = {"normal", "shock", "grin", "cry", "angry", "smug", "sleepy",
         "love"}
ACTIONS = {"idle", "point", "shake", "jump", "fall", "dance", "run",
           "phone", "book"}
SFX = {"none", "boom", "scratch", "trombone", "pop", "bell", "slap",
       "drum"}
# name -> (shirt, skin, hair style, voice, pitch, rate)
CAST = {
    "hero":    ((255, 200, 40), (246, 198, 150), "spiky",
                "hi-IN-MadhurNeural", "+25Hz", "+12%"),
    "mummy":   ((214, 64, 110), (240, 190, 145), "bun",
                "hi-IN-SwaraNeural", "+8Hz", "+6%"),
    "papa":    ((196, 178, 140), (238, 186, 140), "bald_mustache",
                "hi-IN-MadhurNeural", "-22Hz", "-4%"),
    "dost":    ((64, 170, 90), (242, 194, 148), "spiky",
                "hi-IN-MadhurNeural", "+45Hz", "+14%"),
    "behan":   ((140, 90, 200), (246, 200, 155), "long",
                "hi-IN-SwaraNeural", "+32Hz", "+10%"),
    "teacher": ((70, 110, 190), (236, 184, 138), "glasses",
                "hi-IN-MadhurNeural", "-10Hz", "+0%"),
}
FONT_BOLD = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
FONT_DEVA = ["/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
             "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"]


def _pick(value, allowed, default):
    v = str(value or "").strip().lower().replace("-", "_").replace(" ", "_")
    return v if v in allowed else default


def load_pool(path=None):
    """Validated scenarios; bad entries dropped, never raises."""
    try:
        data = json.loads(Path(path or POOL_PATH).read_text("utf-8"))
        raw = data.get("scenarios", []) if isinstance(data, dict) else []
    except Exception:
        return []
    out = []
    for s in raw:
        if not isinstance(s, dict) or not s.get("banner"):
            continue
        beats = []
        for b in s.get("beats", []):
            if not isinstance(b, dict) or not b.get("line"):
                continue
            beats.append({
                "who": _pick(b.get("who"), set(CAST), "hero"),
                "line": str(b["line"]).strip(),
                "expr": _pick(b.get("expr"), EXPRS, "normal"),
                "action": _pick(b.get("action"), ACTIONS, "idle"),
                "sfx": _pick(b.get("sfx"), SFX, "none"),
            })
        if len(beats) < 2:
            continue
        out.append({
            "id": str(s.get("id") or f"scenario{len(out)}"),
            "set": _pick(s.get("set"), SETS, "living_room"),
            "banner": str(s["banner"]).strip(),
            "caption": str(s.get("caption") or s["banner"]).strip(),
            "beats": beats[:5],
        })
    return out


def pick_scenario(topic_override="", rng=None, pool=None):
    pool = load_pool() if pool is None else pool
    if not pool:
        return None
    rng = rng or random.Random()
    t = (topic_override or "").strip().lower()
    if t:
        for s in pool:
            hay = f"{s['id']} {s['banner']} {s['caption']}".lower()
            if t in hay or any(w in hay for w in t.split() if len(w) > 3):
                return s
    return rng.choice(pool)


def topic_for(scenario):
    tags = ["animation", "hindimemes", "humor", "cartoon", "shorts"]
    caption = scenario["caption"]
    return {
        "style": "hindi_meme_cartoon",
        "name": scenario["id"],
        "scenario": scenario,
        "title": caption[:95],
        "caption": caption,
        "queries": [],
        "duration": 16,
        "description": caption + "\n.\n.\n.\n#animation #hindimemes "
                       "#connectwithcommunity #humor #cartoon",
        "tags": tags,
    }


def estimate_beat_seconds(line):
    return round(min(4.2, max(1.7, len(line) / 13.0)), 2)


# ------------------------------------------------------------------ audio
def _write_wav(path, samples, rate=22050):
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(b"".join(
            struct.pack("<h", int(max(-1, min(1, s)) * 32767))
            for s in samples))
    return Path(path)


def synth_sfx(kind, path, rate=22050):
    """Meme SFX equivalents, synthesised (zero-claim)."""
    kind = _pick(kind, SFX, "none")
    dur = {"boom": 0.9, "scratch": 0.5, "trombone": 1.1, "pop": 0.18,
           "bell": 0.7, "slap": 0.25, "drum": 0.8}.get(kind, 0.1)
    n = int(dur * rate)
    rng = random.Random(7)
    out = []
    for i in range(n):
        t = i / rate
        env = math.exp(-3.2 * t / dur)
        if kind == "boom":      # vine-boom style pitch drop
            f = 160 * math.exp(-3.5 * t) + 38
            s = math.sin(2 * math.pi * f * t) * env
        elif kind == "scratch":  # record scratch noise sweep
            s = (rng.random() * 2 - 1) * env * math.sin(2 * math.pi * 9 * t)
        elif kind == "trombone":  # sad descending wah-wah
            f = [392, 370, 349, 311][min(3, int(t / dur * 4))]
            s = (math.sin(2 * math.pi * f * t)
                 + 0.4 * math.sin(4 * math.pi * f * t)) * 0.6 * env
        elif kind == "pop":
            s = math.sin(2 * math.pi * (500 + 900 * t) * t) * env
        elif kind == "bell":
            s = (math.sin(2 * math.pi * 1568 * t)
                 + 0.5 * math.sin(2 * math.pi * 2093 * t)) * 0.5 * env
        elif kind == "slap":
            s = (rng.random() * 2 - 1) * math.exp(-28 * t)
        elif kind == "drum":    # comic drumroll -> hit
            s = ((rng.random() * 2 - 1) * 0.35 if t < dur * 0.75
                 else math.sin(2 * math.pi * 90 * t) * env)
        else:
            s = 0.0
        out.append(max(-0.95, min(0.95, s)))
    return _write_wav(path, out, rate)


def synth_funny_loop(path, seconds, rate=22050):
    """Light plucked funny background loop (zero-claim fallback)."""
    notes = [523, 587, 659, 587, 784, 659, 587, 440]
    step = 0.32
    n = int(seconds * rate)
    out = [0.0] * n
    for k in range(int(seconds / step) + 1):
        f = notes[k % len(notes)]
        start = int(k * step * rate)
        for i in range(int(step * rate)):
            if start + i >= n:
                break
            t = i / rate
            out[start + i] += (math.sin(2 * math.pi * f * t)
                               + 0.3 * math.sin(4 * math.pi * f * t)) \
                * 0.16 * math.exp(-6 * t)
    return _write_wav(path, out, rate)


def _tts_line(line, who, out_mp3):
    _, _, _, voice, pitch, rate = CAST[who]
    cmd = [sys.executable, "-m", "edge_tts", "--voice", voice,
           f"--pitch={pitch}", f"--rate={rate}", "--text", line,
           "--write-media", str(out_mp3)]
    subprocess.run(cmd, check=True, timeout=90,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return Path(out_mp3)


def _to_wav(src, dst, rate=22050):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src),
                    "-ar", str(rate), "-ac", "1", str(dst)], check=True,
                   timeout=60)
    return Path(dst)


def _wav_seconds(path):
    try:
        with wave.open(str(path), "rb") as wf:
            return wf.getnframes() / wf.getframerate()
    except Exception:
        return 0.0


def build_audio(scenario, workdir, music_path=None):
    """Dialogue + SFX + background. Returns (wav_path, beat_seconds)."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    rate = 22050
    tracks, beat_seconds = [], []
    cursor = 0.35  # banner hook beat before first line
    for i, beat in enumerate(scenario["beats"]):
        wav = workdir / f"line{i}.wav"
        secs = 0.0
        try:
            _to_wav(_tts_line(beat["line"], beat["who"],
                              workdir / f"line{i}.mp3"), wav)
            secs = _wav_seconds(wav)
        except Exception as e:
            print(f"[meme] TTS failed beat {i} ({e}); silent beat")
        if secs < 0.4:  # TTS unavailable/stub: keep timing, stay silent
            secs = estimate_beat_seconds(beat["line"])
            _write_wav(wav, [0.0] * int(secs * rate), rate)
        secs = min(4.6, max(1.6, secs))
        tracks.append((cursor, wav, 1.0))
        if beat["sfx"] != "none":
            sfx = synth_sfx(beat["sfx"], workdir / f"sfx{i}.wav", rate)
            tracks.append((cursor + max(0.1, secs - 0.55), sfx, 0.9))
        beat_seconds.append(round(secs + 0.3, 2))
        cursor += secs + 0.3
    total = cursor + 0.5
    bg = None
    if music_path and Path(music_path).exists():
        try:
            bg = _to_wav(music_path, workdir / "bg.wav", rate)
        except Exception:
            bg = None
    if bg is None:
        bg = synth_funny_loop(workdir / "bg.wav", total, rate)
    tracks.append((0.0, bg, 0.35 if music_path else 0.8))
    # mix with ffmpeg adelay+amix, loudnorm to -14 LUFS
    inputs, filters = [], []
    for j, (at, path, vol) in enumerate(tracks):
        inputs += ["-i", str(path)]
        filters.append(f"[{j}:a]adelay={int(at*1000)}:all=1,"
                       f"volume={vol}[a{j}]")
    mix = "".join(f"[a{j}]" for j in range(len(tracks)))
    filters.append(f"{mix}amix=inputs={len(tracks)}:normalize=0,"
                   f"atrim=0:{total:.2f},loudnorm=I=-14:TP=-1.5[a]")
    out = workdir / "audio.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs,
                    "-filter_complex", ";".join(filters),
                    "-map", "[a]", "-ar", str(rate), str(out)],
                   check=True, timeout=180)
    return out, beat_seconds, round(total, 2)


# ---------------------------------------------------------------- drawing
def _font(size, deva=False):
    from PIL import ImageFont
    for p in (FONT_DEVA if deva else FONT_BOLD):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def wrap_fit(draw, text, max_w, start=54, min_size=30, deva=False):
    """Wrap + shrink until every line fits max_w. Returns (font, lines)."""
    size = start
    while size >= min_size:
        font = _font(size, deva)
        lines, cur = [], ""
        for word in text.split():
            trial = f"{cur} {word}".strip()
            if draw.textlength(trial, font=font) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        if all(draw.textlength(ln, font=font) <= max_w for ln in lines):
            return font, lines
        size -= 4
    return _font(min_size, deva), lines


_SET_COLOURS = {
    "living_room": ((250, 225, 190), (190, 140, 95)),
    "bedroom": ((205, 190, 235), (140, 115, 180)),
    "kitchen": ((210, 240, 220), (120, 175, 140)),
    "classroom": ((215, 235, 250), (130, 165, 200)),
    "street": ((170, 220, 250), (120, 120, 125)),
    "rooftop": ((255, 205, 160), (165, 120, 95)),
}


def _draw_set(d, name, t):
    wall, floor = _SET_COLOURS.get(name, _SET_COLOURS["living_room"])
    d.rectangle([0, 0, W, H], fill=wall)
    d.rectangle([0, int(H * 0.78), W, H], fill=floor)
    d.line([0, int(H * 0.78), W, int(H * 0.78)], fill=(90, 70, 50), width=6)
    if name in ("living_room", "bedroom"):
        d.rounded_rectangle([60, 300, 300, 560], 18, fill=(170, 210, 240),
                            outline=(110, 90, 70), width=8)  # window
        d.line([180, 300, 180, 560], fill=(110, 90, 70), width=6)
        d.ellipse([560, 290, 660, 390], fill=(255, 250, 235),
                  outline=(110, 90, 70), width=6)  # clock
        d.line([610, 340, 610, 310], fill=(60, 60, 60), width=6)
        d.line([610, 340, 635, 350], fill=(60, 60, 60), width=6)
        if name == "living_room":
            d.rounded_rectangle([70, 860, 650, 1010], 40,
                                fill=(90, 150, 200))  # sofa
            d.rounded_rectangle([70, 800, 650, 900], 40, fill=(70, 130, 185))
        else:
            d.rounded_rectangle([60, 880, 660, 1010], 30,
                                fill=(230, 140, 170))  # bed
            d.rounded_rectangle([80, 850, 260, 930], 24, fill=(255, 255, 255))
    elif name == "kitchen":
        d.rectangle([40, 620, 680, 1010], fill=(240, 240, 235),
                    outline=(150, 150, 145), width=6)
        for x in (120, 300, 480):
            d.rectangle([x, 330, x + 130, 540], fill=(255, 205, 120),
                        outline=(170, 130, 70), width=6)
        d.ellipse([520, 700, 640, 790], fill=(90, 90, 95))  # cooker
        d.rectangle([545, 660, 615, 705], fill=(70, 70, 75))
    elif name == "classroom":
        d.rounded_rectangle([70, 300, 650, 620], 16, fill=(45, 95, 70),
                            outline=(110, 80, 50), width=10)
        d.text((110, 350), "2 + 2 = 5 ?", font=_font(64),
               fill=(255, 255, 255))
        d.text((110, 450), "Homework!", font=_font(56),
               fill=(255, 240, 180))
    elif name in ("street", "rooftop"):
        d.ellipse([560, 280, 670, 390], fill=(255, 215, 70))  # sun
        for x, hgt, col in ((30, 380, (235, 180, 150)),
                            (480, 300, (190, 205, 235))):
            d.rectangle([x, 1000 - hgt, x + 190, 1000], fill=col,
                        outline=(120, 110, 100), width=5)
            for wy in range(1000 - hgt + 40, 960, 90):
                d.rectangle([x + 30, wy, x + 80, wy + 55],
                            fill=(255, 245, 200))
                d.rectangle([x + 110, wy, x + 160, wy + 55],
                            fill=(255, 245, 200))


def _draw_character(d, who, cx, base_y, scale, expr, action, t, speaking):
    shirt, skin, hair, *_ = CAST[who]
    bob = math.sin(t * 6) * 6 * scale
    x, y = cx, base_y + bob
    if action == "jump":
        y -= abs(math.sin(t * 7)) * 70 * scale
    elif action == "shake":
        x += math.sin(t * 40) * 10 * scale
    elif action == "dance":
        x += math.sin(t * 8) * 26 * scale
        y -= abs(math.sin(t * 8)) * 26 * scale
    elif action == "run":
        x += math.sin(t * 5) * 60 * scale
    elif action == "fall":
        y += 46 * scale
    s = scale
    # legs + shoes
    run_swing = math.sin(t * 12) * 26 * s if action == "run" else 0
    for dx, sw in ((-34, run_swing), (34, -run_swing)):
        d.line([x + dx * s, y - 150 * s, x + (dx + sw) * s, y - 18 * s],
               fill=(60, 60, 90), width=int(30 * s))
        d.ellipse([x + (dx + sw - 26) * s, y - 30 * s,
                   x + (dx + sw + 34) * s, y], fill=(40, 40, 45))
    # body
    d.rounded_rectangle([x - 78 * s, y - 330 * s, x + 78 * s, y - 140 * s],
                        int(46 * s), fill=shirt, outline=(70, 55, 40),
                        width=max(3, int(5 * s)))
    if hair == "bun":  # sari drape
        d.polygon([(x - 78 * s, y - 330 * s), (x + 78 * s, y - 200 * s),
                   (x + 78 * s, y - 140 * s), (x - 78 * s, y - 260 * s)],
                  fill=(240, 170, 60))
    # arms
    arm = {"point": (-120, -300, 150, -350), "jump": (-140, -420, 140, -420),
           "dance": (-150, -400, 150, -260), "fall": (-150, -220, 150, -220),
           "phone": (-110, -200, 60, -300), "book": (-70, -210, 70, -210),
           "shake": (-140, -380, 140, -380)}.get(
               action, (-125, -190, 125, -190))
    wave = math.sin(t * 9) * 16 * s if action in ("dance", "jump") else 0
    d.line([x - 70 * s, y - 300 * s, x + arm[0] * s, y + (arm[1]) * s + wave],
           fill=skin, width=int(26 * s))
    d.line([x + 70 * s, y - 300 * s, x + arm[2] * s, y + (arm[3]) * s - wave],
           fill=skin, width=int(26 * s))
    if action == "phone":
        d.rounded_rectangle([x + 30 * s, y - 360 * s, x + 95 * s, y - 250 * s],
                            int(12 * s), fill=(35, 35, 40))
        d.rectangle([x + 40 * s, y - 345 * s, x + 85 * s, y - 270 * s],
                    fill=(170, 225, 255))
    if action == "book":
        d.polygon([(x - 85 * s, y - 250 * s), (x, y - 225 * s),
                   (x, y - 140 * s), (x - 85 * s, y - 165 * s)],
                  fill=(255, 255, 255), outline=(120, 120, 120))
        d.polygon([(x + 85 * s, y - 250 * s), (x, y - 225 * s),
                   (x, y - 140 * s), (x + 85 * s, y - 165 * s)],
                  fill=(250, 250, 245), outline=(120, 120, 120))
    # head
    hy = y - 430 * s
    if hair == "long":
        d.rounded_rectangle([x - 95 * s, hy - 95 * s, x + 95 * s, hy + 150 * s],
                            int(60 * s), fill=(45, 32, 25))
    d.ellipse([x - 82 * s, hy - 88 * s, x + 82 * s, hy + 88 * s], fill=skin,
              outline=(70, 55, 40), width=max(3, int(5 * s)))
    if hair == "spiky":
        for dx in (-60, -30, 0, 30, 60):
            d.polygon([(x + (dx - 22) * s, hy - 62 * s),
                       (x + dx * s, hy - 135 * s),
                       (x + (dx + 22) * s, hy - 62 * s)], fill=(40, 30, 22))
    elif hair == "bun":
        d.ellipse([x - 34 * s, hy - 140 * s, x + 34 * s, hy - 78 * s],
                  fill=(45, 32, 25))
        d.chord([x - 82 * s, hy - 92 * s, x + 82 * s, hy + 40 * s], 180, 360,
                fill=(45, 32, 25))
    elif hair == "long":
        d.chord([x - 82 * s, hy - 92 * s, x + 82 * s, hy + 30 * s], 180, 360,
                fill=(45, 32, 25))
    elif hair in ("bald_mustache", "glasses"):
        d.chord([x - 82 * s, hy - 92 * s, x + 82 * s, hy - 10 * s], 200, 340,
                fill=(70, 60, 55))
    # face
    ey, ex = hy - 12 * s, 34 * s
    if expr == "love":
        for dx in (-ex, ex):
            d.polygon([(x + dx, ey + 16 * s), (x + dx - 20 * s, ey - 8 * s),
                       (x + dx - 6 * s, ey - 22 * s), (x + dx, ey - 10 * s),
                       (x + dx + 6 * s, ey - 22 * s),
                       (x + dx + 20 * s, ey - 8 * s)], fill=(230, 50, 80))
    elif expr in ("cry", "sleepy"):
        for dx in (-ex, ex):
            d.arc([x + dx - 18 * s, ey - 14 * s, x + dx + 18 * s, ey + 16 * s],
                  0, 180, fill=(50, 40, 35), width=max(3, int(6 * s)))
        if expr == "cry":
            for dx in (-ex - 22 * s, ex + 22 * s):
                drop = (t * 260) % 90
                d.ellipse([x + dx - 9 * s, ey + 24 * s + drop * s,
                           x + dx + 9 * s, ey + 52 * s + drop * s],
                          fill=(90, 180, 255))
    else:
        r = 17 * s if expr == "shock" else 12 * s
        for dx in (-ex, ex):
            d.ellipse([x + dx - r, ey - r, x + dx + r, ey + r],
                      fill=(255, 255, 255), outline=(50, 40, 35), width=3)
            d.ellipse([x + dx - 6 * s, ey - 6 * s, x + dx + 6 * s, ey + 6 * s],
                      fill=(35, 28, 24))
    if expr == "angry":
        d.line([x - 55 * s, ey - 42 * s, x - 14 * s, ey - 24 * s],
               fill=(50, 40, 35), width=max(3, int(8 * s)))
        d.line([x + 55 * s, ey - 42 * s, x + 14 * s, ey - 24 * s],
               fill=(50, 40, 35), width=max(3, int(8 * s)))
    if hair == "glasses":
        for dx in (-ex, ex):
            d.ellipse([x + dx - 30 * s, ey - 30 * s, x + dx + 30 * s,
                       ey + 30 * s], outline=(40, 40, 45), width=5)
        d.line([x - 6 * s, ey, x + 6 * s, ey], fill=(40, 40, 45), width=5)
    my = hy + 44 * s
    flap = (10 + 12 * abs(math.sin(t * 14))) * s if speaking else 0
    if expr == "grin" or (speaking and expr in ("normal", "love")):
        d.pieslice([x - 36 * s, my - 22 * s, x + 36 * s, my + 30 * s + flap],
                   0, 180, fill=(120, 45, 45))
        d.rectangle([x - 36 * s, my - 4 * s, x + 36 * s, my + 8 * s],
                    fill=(255, 255, 255))
    elif expr in ("shock", "cry"):
        d.ellipse([x - 20 * s, my - 12 * s, x + 20 * s, my + 30 * s + flap],
                  fill=(120, 45, 45))
    elif expr == "angry":
        d.arc([x - 34 * s, my - 6 * s, x + 34 * s, my + 44 * s], 200, 340,
              fill=(90, 40, 35), width=max(3, int(7 * s)))
    elif expr == "smug":
        d.arc([x - 10 * s, my - 18 * s, x + 44 * s, my + 26 * s], 20, 140,
              fill=(90, 40, 35), width=max(3, int(7 * s)))
    else:
        d.arc([x - 30 * s, my - 20 * s, x + 30 * s, my + 24 * s], 15, 165,
              fill=(90, 40, 35), width=max(3, int(6 * s)))
    if hair == "bald_mustache":
        d.rounded_rectangle([x - 42 * s, my - 26 * s, x + 42 * s, my - 6 * s],
                            int(12 * s), fill=(60, 48, 40))


def render_frame(scenario, beat_idx, t_in_beat, t_total):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (W, H), (250, 225, 190))
    d = ImageDraw.Draw(img)
    _draw_set(d, scenario["set"], t_total)
    beats = scenario["beats"]
    beat = beats[min(beat_idx, len(beats) - 1)]
    cast = []
    for b in beats:
        if b["who"] not in cast:
            cast.append(b["who"])
    cast = cast[:3]
    if beat["who"] not in cast:
        cast[-1] = beat["who"]
    slots = {1: [360], 2: [215, 505], 3: [150, 360, 570]}[len(cast)]
    punch = beat_idx == len(beats) - 1
    for who, cx in zip(cast, slots):
        speaking = who == beat["who"]
        expr = beat["expr"] if speaking else (
            "shock" if punch else "normal")
        action = beat["action"] if speaking else "idle"
        scale = 1.06 if speaking else 0.94
        _draw_character(d, who, cx, 1085, scale, expr, action,
                        t_total + cx / 100.0, speaking)
    # top banner hook (wag_guy signature)
    banner = "".join(c for c in scenario["banner"]
                     if ord(c) < 0x2500).strip()  # DejaVu has no emoji
    font, lines = wrap_fit(d, banner, W - 110, start=52)
    bh = len(lines) * int(font.size * 1.25) + 36
    d.rounded_rectangle([28, 34, W - 28, 34 + bh], 26, fill=(255, 214, 64),
                        outline=(60, 45, 20), width=5)
    y = 52
    for ln in lines:
        tw = d.textlength(ln, font=font)
        d.text(((W - tw) / 2, y), ln, font=font, fill=(35, 28, 15))
        y += int(font.size * 1.25)
    # dialogue subtitle pill
    sfont, slines = wrap_fit(d, beat["line"], W - 130, start=42,
                             min_size=28, deva=True)
    sh = len(slines) * int(sfont.size * 1.3) + 28
    d.rounded_rectangle([34, H - 64 - sh, W - 34, H - 64], 22,
                        fill=(25, 22, 30))
    y = H - 64 - sh + 14
    for ln in slines:
        tw = d.textlength(ln, font=sfont)
        d.text(((W - tw) / 2, y), ln, font=sfont, fill=(255, 255, 255))
        y += int(sfont.size * 1.3)
    wm = os.environ.get("EDIT_WATERMARK", WATERMARK)
    wf = _font(30)
    d.text((W - d.textlength(wf and wm, font=wf) - 22, H - 48), wm,
           font=wf, fill=(255, 255, 255), stroke_width=2,
           stroke_fill=(40, 35, 30))
    return img


def render(scenario, out_path, workdir, music_path=None):
    """Full render: audio + frames -> 720x1280 mp4. Returns seconds."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    audio, beat_seconds, total = build_audio(scenario, workdir, music_path)
    starts, acc = [], 0.35
    for secs in beat_seconds:
        starts.append(acc)
        acc += secs
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", str(audio), "-t", f"{total:.2f}",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
           "-shortest", str(out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for frame in range(int(total * FPS)):
            t = frame / FPS
            idx = 0
            for i, st in enumerate(starts):
                if t >= st:
                    idx = i
            img = render_frame(scenario, idx, t - starts[idx], t)
            proc.stdin.write(img.tobytes())
        proc.stdin.close()
        proc.wait(timeout=300)
    except Exception:
        proc.kill()
        raise
    if proc.returncode != 0:
        raise RuntimeError(f"meme_cartoon ffmpeg failed {proc.returncode}")
    print(f"[meme] {scenario['id']}: {total}s, {len(beat_seconds)} beats")
    return total
