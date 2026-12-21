"""anime_fight_vs -- original AI-anime-fight-style edit (free version).

Reference Bharat shared 2026-12-20: a 45s vertical "sorcerer vs ninja"
AI sakuga reel made with paid Kling/Melius. This is the free, automatic
equivalent in format/feel only: two ORIGINAL rival characters (Kael the
Void Sorcerer vs Ren the Storm Ninja -- no copyrighted names, designs,
assets or audio), drawn in code with PIL, powers VFX (void rings/orbs,
cyclone sphere, barrier dome, impact flashes, speed lines, camera
shake/zoom), cuts and impacts locked to a 140 BPM synth beat, synth
music + SFX (zero-claim), optional Pixabay stock city-night plates
blended into the arena background, hook text "WHO WINS?" and a comment
question ending. Renders 720x1280 in GitHub Actions; publishing stays
with draft_and_notify.py (Telegram Publish gate).
"""
import math
import random
import struct
import subprocess
import wave
from pathlib import Path

W, H, FPS, DURATION, BPM = 720, 1280, 24, 45.0, 140
BEAT = 60.0 / BPM
WATERMARK = "@joshi____bharat"
STOCK_QUERIES = ["anime city night", "neon city night",
                 "city explosion night", "storm clouds city"]

# (start, end, caption, phase)
BEATS = [
    (0.0, 3.0, "VOID SORCERER vs STORM NINJA", "faceoff"),
    (3.0, 7.0, "HE BENDS THE VOID ITSELF", "sorcerer_charge"),
    (7.0, 11.0, "HE OUTRUNS THE STORM", "ninja_dash"),
    (11.0, 16.0, "FIRST CLASH!", "clash1"),
    (16.0, 21.0, "YOU CANNOT TOUCH INFINITY", "barrier"),
    (21.0, 26.0, "THEN I WILL BREAK IT!", "cyclone"),
    (26.0, 31.0, "VOID DOMAIN", "domain"),
    (31.0, 36.0, "STORM FIST!", "storm_fist"),
    (36.0, 41.0, "FINAL CLASH!", "final_clash"),
    (41.0, 45.0, "WHO WINS? COMMENT!", "verdict"),
]
PHASES = tuple(b[3] for b in BEATS)


def beat_at(t):
    for start, end, caption, phase in BEATS:
        if start <= t < end:
            return caption, phase, (t - start) / (end - start)
    return BEATS[-1][2], BEATS[-1][3], 1.0


def impact_times():
    """Beat-locked impact moments (seconds), on the 140 BPM grid."""
    return [round(round(t / BEAT) * BEAT, 3)
            for t in (3.0, 7.0, 11.0, 13.5, 16.0, 21.0, 23.5, 26.0,
                      31.0, 33.5, 36.0, 38.5, 41.0)]


def topic_for(topic_override="", rng=None):
    rng = rng or random.Random()
    arena = (topic_override or "").strip() or rng.choice(
        ["Ruined Sky Arena", "Neon Rooftop", "Storm Temple",
         "Shattered Moon Court"])
    return {
        "style": "anime_fight_vs",
        "arena": arena,
        "title": "Void Sorcerer vs Storm Ninja | Who Wins?",
        "hook": "WHO WINS?",
        "duration": DURATION,
        "queries": [],
        "stock_queries": STOCK_QUERIES,
        "description": (
            f"Kael the Void Sorcerer vs Ren the Storm Ninja in the "
            f"{arena}. Original characters and animation, made free "
            "with code -- no copyrighted characters or assets. "
            "Infinity or Storm: who takes this one? "
            "#anime #sakuga #aianime #versus #shorts"),
        "caption": "Infinity or Storm: who wins? 👇🔥\n"
                   "#anime #sakuga #versus #shorts",
        "tags": ["anime", "sakuga", "versus", "ai anime", "shorts"],
    }


# ------------------------------------------------------------------ audio
def synth_audio(path, duration=DURATION):
    """140 BPM synth phonk-ish beat + impact/whoosh/charge SFX (mono wav)."""
    sr = 22050
    n = int(duration * sr)
    impacts = impact_times()
    frames = bytearray()
    for i in range(n):
        t = i / sr
        beat_phase = (t / BEAT) % 1.0
        bar = int(t / BEAT) % 4
        # kick on every beat, bass riff, hat offbeat, dark arp
        kick = math.sin(2 * math.pi * (55 + 60 * math.exp(-beat_phase * 18))
                        * t) * math.exp(-beat_phase * 7) * 0.85
        bass_note = [55.0, 55.0, 65.41, 49.0][bar]
        bass = math.sin(2 * math.pi * bass_note * t) * 0.32
        hat_phase = ((t + BEAT / 2) / BEAT) % 1.0
        hat = (math.sin(2 * math.pi * 6800 * t) *
               math.exp(-hat_phase * 40) * 0.10)
        arp_note = [440.0, 523.25, 659.25, 523.25][int(t / (BEAT / 2)) % 4]
        arp = math.sin(2 * math.pi * arp_note * t) * 0.07
        sample = kick + bass + hat + arp
        # SFX: impacts (thump+noise burst), charge risers before clashes
        for hit in impacts:
            dt = t - hit
            if 0 <= dt < 0.35:
                sample += (math.sin(2 * math.pi * 42 * t) *
                           math.exp(-dt * 16) * 0.9)
                sample += (math.sin(2 * math.pi * 1900 * t + dt * 9000) *
                           math.exp(-dt * 22) * 0.22)
        for start in (11.0, 21.0, 26.0, 36.0):
            dt = t - (start - 1.2)
            if 0 <= dt < 1.2:
                sample += math.sin(
                    2 * math.pi * (180 + 620 * dt / 1.2) * t) * 0.10 * dt
        # fade in/out
        gain = min(1.0, t / 0.4, max(0.0, (duration - t) / 0.8))
        value = int(max(-1.0, min(1.0, sample * gain)) * 30000)
        frames += struct.pack("<h", value)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sr)
        wav.writeframes(bytes(frames))
    return Path(path)


# ---------------------------------------------------------------- drawing
def _font(size):
    from PIL import ImageFont
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/"
                 "LiberationSans-Bold.ttf"):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _lerp(a, b, k):
    return a + (b - a) * k


def _arena(draw, t, phase):
    # gradient sky
    top = (8, 6, 38) if phase != "domain" else (2, 0, 14)
    bottom = (62, 18, 92) if phase != "domain" else (24, 4, 44)
    for y in range(0, H, 16):
        k = y / H
        draw.rectangle([0, y, W, y + 16], fill=tuple(
            int(_lerp(top[c], bottom[c], k)) for c in range(3)))
    # shattered moon + ring
    draw.ellipse([470, 90, 650, 270], fill=(238, 240, 255))
    draw.ellipse([500, 80, 660, 250], fill=top)
    draw.arc([440, 120, 680, 240], 200, 340, fill=(150, 220, 255), width=5)
    # distant ruins / pillars
    rng = random.Random(7)
    for i in range(9):
        x = i * 86 + rng.randint(-12, 12)
        h = 260 + rng.randint(0, 240)
        draw.rectangle([x, 980 - h, x + 52, 980], fill=(18, 14, 48))
        draw.rectangle([x - 6, 970 - h, x + 58, 990 - h], fill=(30, 24, 72))
    # cracked arena floor
    draw.polygon([(0, 980), (W, 980), (W, H), (0, H)], fill=(24, 18, 58))
    for i in range(7):
        x = 40 + i * 105
        draw.line([(x, 1000), (x - 60, 1280)], fill=(70, 60, 140), width=3)
    draw.ellipse([110, 1010, 610, 1140], outline=(120, 90, 220), width=4)
    draw.ellipse([190, 1040, 530, 1115], outline=(70, 200, 255), width=3)


def _character(draw, cx, cy, scale, kind, pose, t, flip=False):
    """Original stylised fighter: coat+teal hair sorcerer / scarf ninja."""
    s = scale
    bob = math.sin(t * 6 + (0 if kind == "sorcerer" else 2)) * 6 * s
    cy += bob
    lean = {"dash": 26, "charge": -10, "punch": 34, "guard": -16}.get(pose, 0)
    if flip:
        lean = -lean
    coat = (38, 42, 110) if kind == "sorcerer" else (92, 24, 34)
    trim = (80, 220, 255) if kind == "sorcerer" else (255, 150, 50)
    skin = (242, 205, 175)
    hair = (40, 200, 205) if kind == "sorcerer" else (28, 24, 34)
    # legs (dynamic stance)
    draw.polygon([(cx - 18 * s, cy + 95 * s), (cx - 62 * s, cy + 215 * s),
                  (cx - 30 * s, cy + 222 * s), (cx + 2 * s, cy + 120 * s)],
                 fill=(22, 22, 44))
    draw.polygon([(cx + 20 * s, cy + 95 * s), (cx + 74 * s, cy + 205 * s),
                  (cx + 104 * s, cy + 192 * s), (cx + 38 * s, cy + 110 * s)],
                 fill=(30, 30, 58))
    # flowing coat / scarf tails
    wave = math.sin(t * 9) * 14 * s
    draw.polygon([(cx - 44 * s, cy - 30 * s), (cx + 44 * s, cy - 30 * s),
                  (cx + 66 * s + wave, cy + 150 * s),
                  (cx + 8 * s, cy + 118 * s),
                  (cx - 58 * s - wave, cy + 150 * s)], fill=coat)
    draw.polygon([(cx - 44 * s, cy - 30 * s), (cx + 44 * s, cy - 30 * s),
                  (cx + 30 * s, cy + 105 * s), (cx - 30 * s, cy + 105 * s)],
                 fill=tuple(min(255, c + 26) for c in coat))
    draw.line([(cx, cy - 28 * s), (cx, cy + 105 * s)], fill=trim, width=max(2, int(5 * s)))
    # belt
    draw.rectangle([cx - 36 * s, cy + 62 * s, cx + 36 * s, cy + 80 * s],
                   fill=(16, 14, 30))
    draw.rectangle([cx - 10 * s, cy + 62 * s, cx + 10 * s, cy + 80 * s],
                   fill=trim)
    # arms by pose
    dirn = -1 if flip else 1
    if pose == "charge":
        hands = [(cx - 78 * s, cy + 28 * s), (cx + 78 * s, cy + 28 * s)]
    elif pose == "punch":
        hands = [(cx + dirn * 118 * s, cy - 6 * s),
                 (cx - dirn * 52 * s, cy + 42 * s)]
    elif pose == "guard":
        hands = [(cx + dirn * 58 * s, cy + 6 * s),
                 (cx + dirn * 44 * s, cy + 52 * s)]
    elif pose == "dash":
        hands = [(cx - dirn * 86 * s, cy + 36 * s),
                 (cx + dirn * 70 * s, cy - 18 * s)]
    else:
        hands = [(cx - 66 * s, cy + 44 * s), (cx + 66 * s, cy + 44 * s)]
    for hx, hy in hands:
        draw.line([(cx + (30 if hx > cx else -30) * s, cy - 12 * s),
                   (hx, hy)], fill=coat, width=max(3, int(24 * s)))
        draw.ellipse([hx - 15 * s, hy - 15 * s, hx + 15 * s, hy + 15 * s],
                     fill=skin)
    # head + spiky original hair
    hx, hy = cx + lean * s * 0.4, cy - 78 * s
    draw.ellipse([hx - 34 * s, hy - 40 * s, hx + 34 * s, hy + 42 * s],
                 fill=skin)
    spikes = [(-36, -18), (-30, -66), (-12, -38), (2, -78), (14, -40),
              (34, -64), (38, -16), (20, -28), (-18, -28)]
    draw.polygon([(hx + x * s, hy + y * s) for x, y in spikes], fill=hair)
    if kind == "ninja":
        # crimson scarf (not a headband/emblem)
        draw.rectangle([hx - 36 * s, hy + 26 * s, hx + 36 * s, hy + 48 * s],
                       fill=(190, 32, 44))
        draw.polygon([(hx - 30 * s, hy + 44 * s),
                      (hx - 86 * s - wave, hy + 92 * s),
                      (hx - 52 * s, hy + 104 * s),
                      (hx - 8 * s, hy + 50 * s)], fill=(160, 26, 38))
    else:
        # high collar + void gem
        draw.polygon([(hx - 40 * s, hy + 46 * s), (hx + 40 * s, hy + 46 * s),
                      (hx + 26 * s, hy + 18 * s), (hx - 26 * s, hy + 18 * s)],
                     fill=(24, 28, 84))
        draw.ellipse([hx - 8 * s, hy + 30 * s, hx + 8 * s, hy + 46 * s],
                     fill=(120, 240, 255))
    # determined eyes
    eye = (20, 240, 255) if kind == "sorcerer" else (255, 90, 40)
    for ex in (-16, 16):
        draw.ellipse([hx + (ex - 5) * s, hy - 4 * s,
                      hx + (ex + 5) * s, hy + 6 * s], fill=eye)
    draw.line([(hx - 22 * s, hy - 14 * s), (hx - 8 * s, hy - 8 * s)],
              fill=(30, 24, 30), width=max(2, int(4 * s)))
    draw.line([(hx + 22 * s, hy - 14 * s), (hx + 8 * s, hy - 8 * s)],
              fill=(30, 24, 30), width=max(2, int(4 * s)))
    return hands


def _orb(draw, cx, cy, r, color, t):
    for i in range(5, 0, -1):
        rr = r * i / 5
        shade = tuple(int(c * (0.35 + 0.13 * i)) for c in color)
        draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=shade)
    draw.ellipse([cx - r * 0.35, cy - r * 0.35, cx + r * 0.35,
                  cy + r * 0.35], fill=(255, 255, 255))
    for i in range(10):
        a = t * 7 + i * math.pi / 5
        x, y = cx + math.cos(a) * r * 1.35, cy + math.sin(a) * r * 1.35
        draw.ellipse([x - 5, y - 5, x + 5, y + 5], fill=color)


def _rings(draw, cx, cy, t, color=(90, 220, 255)):
    for i in range(3):
        r = 95 + i * 42 + math.sin(t * 5 + i) * 8
        draw.arc([cx - r, cy - r * 1.25, cx + r, cy + r * 1.25],
                 (t * 140 + i * 70) % 360, (t * 140 + i * 70 + 250) % 360,
                 fill=color, width=6)


def _speed_lines(draw, t, cx=360, cy=640):
    rng = random.Random(int(t * FPS))
    for _ in range(26):
        a = rng.uniform(0, math.pi * 2)
        r0, r1 = rng.uniform(240, 330), rng.uniform(420, 560)
        draw.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0),
                   (cx + math.cos(a) * r1, cy + math.sin(a) * r1)],
                  fill=(210, 235, 255), width=3)


def _text(draw, text, y, size, color=(255, 255, 255)):
    font = _font(size)
    while size > 24 and draw.textlength(text, font=font) > W - 56:
        size -= 4
        font = _font(size)
    x = (W - draw.textlength(text, font=font)) / 2
    draw.rounded_rectangle([x - 18, y - 12, x + draw.textlength(text, font=font) + 18,
                            y + size + 18], radius=18, fill=(5, 4, 24))
    draw.text((x, y), text, font=font, fill=color,
              stroke_width=3, stroke_fill=(0, 0, 0))


def _positions(phase, k, t):
    """(sorcerer x,y,pose, ninja x,y,pose, scale) per phase."""
    ease = k * k * (3 - 2 * k)
    table = {
        "faceoff": (185, 650, "guard", 535, 650, "guard", 1.05),
        "sorcerer_charge": (300, 610, "charge", 610, 700, "guard", 1.25),
        "ninja_dash": (130, 680, "guard", 430, 610, "dash", 1.25),
        "clash1": (250, 630, "punch", 470, 630, "punch", 1.2),
        "barrier": (300, 620, "charge", 540, 640, "punch", 1.2),
        "cyclone": (150, 680, "guard", 450, 600, "charge", 1.3),
        "domain": (360, 560, "charge", 360, 820, "guard", 1.15),
        "storm_fist": (240, 640, "guard", 470, 600, "punch", 1.3),
        "final_clash": (255, 625, "punch", 465, 625, "punch", 1.35),
        "verdict": (185, 650, "guard", 535, 650, "guard", 1.05),
    }
    sx, sy, sp, nx, ny, np_, scale = table[phase]
    if phase == "ninja_dash":
        nx = _lerp(640, 400, ease)
    if phase in ("clash1", "final_clash"):
        push = math.sin(min(1, k * 1.4) * math.pi) * 34
        sx += push
        nx -= push
    if phase == "storm_fist":
        nx = _lerp(620, 455, ease)
    return sx, sy, sp, nx, ny, np_, scale


def render_frame(t, topic=None, plates=None):
    from PIL import Image, ImageDraw, ImageFilter
    caption, phase, k = beat_at(t)
    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img, "RGBA")
    _arena(draw, t, phase)
    if plates:
        plate = plates[int(t // 7.5) % len(plates)].resize((W, H))
        plate = plate.filter(ImageFilter.GaussianBlur(3))
        img = Image.blend(img, plate, 0.32)
        draw = ImageDraw.Draw(img, "RGBA")
    sx, sy, sp, nx, ny, np_, scale = _positions(phase, k, t)
    scale *= 1.42
    sy += 55; ny += 55
    # auras
    for cx, cy, color in ((sx, sy, (60, 190, 255)), (nx, ny, (255, 120, 40))):
        for i in range(3):
            r = (165 + i * 30 + math.sin(t * 8 + i) * 10) * scale
            draw.ellipse([cx - r, cy - r * 1.35, cx + r, cy + r * 1.35],
                         outline=color + (55 - i * 14,), width=4)
    # shadow copies during dash
    if phase == "ninja_dash":
        for i in range(1, 4):
            _character(draw, nx + i * 74, ny + i * 8, scale, "ninja",
                       "dash", t - i * 0.08, flip=True)
    _character(draw, sx, sy, scale, "sorcerer", sp, t)
    _character(draw, nx, ny, scale, "ninja", np_, t, flip=True)
    # powers VFX
    if phase in ("sorcerer_charge", "barrier", "domain"):
        _rings(draw, sx, sy - 30, t)
        _orb(draw, sx, sy - 250 * scale, 44 + 18 * math.sin(t * 9),
             (90, 210, 255), t)
    if phase == "barrier":
        r = 205 + math.sin(t * 10) * 9
        draw.ellipse([sx - r, sy - r * 1.3, sx + r, sy + r * 1.3],
                     outline=(140, 240, 255, 220), width=8)
        draw.arc([sx - r, sy - r * 1.3, sx + r, sy + r * 1.3],
                 (t * 220) % 360, (t * 220 + 120) % 360,
                 fill=(255, 255, 255), width=12)
    if phase == "domain":
        draw.ellipse([-160, 180, W + 160, 1120],
                     outline=(150, 90, 255, 200), width=10)
        rng = random.Random(42)
        for _ in range(70):
            x, y = rng.uniform(0, W), rng.uniform(120, 1050)
            draw.ellipse([x, y, x + 4, y + 4], fill=(210, 200, 255))
        _orb(draw, 360, 330, 74 + 16 * math.sin(t * 7), (150, 90, 255), t)
    if phase in ("cyclone", "storm_fist"):
        _orb(draw, nx - 105 * scale, ny - 30, 58 + 14 * math.sin(t * 11),
             (255, 145, 45), t)
        for i in range(4):
            r = 70 + i * 28
            draw.arc([nx - 105 * scale - r, ny - 30 - r,
                      nx - 105 * scale + r, ny - 30 + r],
                     (t * 520 + i * 80) % 360, (t * 520 + i * 80 + 210) % 360,
                     fill=(255, 210, 120), width=6)
    if phase in ("clash1", "final_clash", "storm_fist"):
        cx, cy = 360, 600
        _orb(draw, cx, cy, 66 + 26 * math.sin(t * 16), (255, 240, 190), t)
        _speed_lines(draw, t, cx, cy)
        for i in range(12):
            a = i * math.pi / 6 + t * 3
            draw.line([(cx, cy), (cx + math.cos(a) * 230,
                                  cy + math.sin(a) * 230)],
                      fill=(255, 255, 255), width=5)
    if phase in ("faceoff", "verdict"):
        _text(draw, "VS", 560, 92, (255, 205, 60))
        _text(draw, "KAEL", 900, 44, (130, 230, 255))
        draw.text((468, 900), "REN", font=_font(44), fill=(255, 170, 90),
                  stroke_width=3, stroke_fill=(0, 0, 0))
    # beat pulse + impact flash/shake
    flash = 0.0
    for hit in impact_times():
        if 0 <= t - hit < 0.09:
            flash = max(flash, 1 - (t - hit) / 0.09)
    if flash:
        overlay = Image.new("RGB", (W, H), (255, 255, 255))
        img = Image.blend(img, overlay, flash * 0.55)
        draw = ImageDraw.Draw(img, "RGBA")
    _text(draw, caption, 96, 54,
          (255, 220, 80) if phase in ("clash1", "final_clash", "verdict")
          else (255, 255, 255))
    if phase == "faceoff":
        _text(draw, "WHO WINS?", 180, 64, (255, 90, 90))
    draw.text((W - 235, H - 58), WATERMARK, font=_font(27),
              fill=(255, 255, 255, 190), stroke_width=2,
              stroke_fill=(0, 0, 0))
    return img


def _plates_from_clips(clips, workdir):
    """One background plate per stock clip (best-effort, never fatal)."""
    from PIL import Image
    plates = []
    for i, clip in enumerate(clips or []):
        out = Path(workdir) / f"plate{i}.jpg"
        try:
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-ss", "2", "-i", str(clip),
                 "-frames:v", "1", "-vf",
                 f"scale={W}:{H}:force_original_aspect_ratio=increase,"
                 f"crop={W}:{H}", str(out)],
                check=True, timeout=60)
            plates.append(Image.open(out).convert("RGB"))
        except Exception as e:
            print(f"[anime_fight] plate {i} skipped ({e})")
    return plates


def render(topic, out_path, workdir, stock_clips=None, duration=DURATION):
    """Render the full fight; returns Path(out_path)."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    plates = _plates_from_clips(stock_clips, workdir)
    audio = synth_audio(workdir / "fight_audio.wav", duration)
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", str(audio),
           "-t", f"{duration:.2f}", "-c:v", "libx264", "-preset", "medium",
           "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac",
           "-b:a", "160k", "-shortest", str(out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for frame in range(int(duration * FPS)):
            img = render_frame(frame / FPS, topic, plates)
            proc.stdin.write(img.tobytes())
    finally:
        if proc.stdin:
            proc.stdin.close()
    if proc.wait(timeout=600) != 0:
        raise RuntimeError("anime_fight ffmpeg render failed")
    return Path(out_path)
