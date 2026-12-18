import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "pipeline"))
import enums as E  # LLM enum sanitiser: invented values fall back, never crash
import numpy as np, json, soundfile as sf
from kokoro_onnx import Kokoro

SR = 44100
rng = np.random.default_rng(11)
VOICES = {"n": ("am_michael", 1.12), "m": ("af_heart", 1.0), "t": ("bf_emma", 1.0)}
import unicodedata
def _keep(c): return unicodedata.category(c)[0] in ("L", "M", "N") or c == "'"
LANG_CODE = "en-us"

# text, voice, ambience, music mood, extra pause after, [(offset sec, sfx)]
B = [
 ("In this world,", "n", "none", "sunny", 0, []),
 ("rain only falls on people who are about to lie.", "n", "none", "sunny", 0.1, [(1.3, "drop")]),
 ("A tiny cloud pops up over their head", "n", "none", "sunny", 0, [(1.2, "cloudpop")]),
 ("one second before the words come out.", "n", "rain_l", "sunny", 0.1, [(0.2, "drop"), (0.5, "drop")]),
 ("So everyone carries an umbrella,", "n", "none", "sunny", 0, [(0.5, "umb_open"), (0.8, "umb_open")]),
 ("and honest people keep theirs closed.", "n", "none", "sunny", 0.1, [(0.2, "chime")]),
 ("I'm Kai.", "n", "none", "sunny", 0.15, []),
 ("And it has never rained on me.", "n", "none", "sunny", 0.1, []),
 ("Not once.", "n", "none", "hold", 0.5, []),

 ("They call me Dry Kai.", "n", "none", "quirky", 0, [(0.0, "whoosh")]),
 ("A saint, or a freak,", "n", "none", "quirky", 0, []),
 ("nobody's decided.", "n", "none", "quirky", 0.15, []),
 ("So one day I tried it.", "n", "none", "quirky", 0.1, [(0.0, "whoosh")]),
 ("I stood in front of the whole class", "n", "none", "quirky", 0, []),
 ("and said, I hate pancakes.", "n", "none", "quirky", 0.15, []),
 ("I love pancakes.", "n", "none", "quirky", 0.2, [(0.0, "scratch")]),
 ("Nothing.", "n", "none", "hold", 0.5, []),
 ("Not a drop.", "n", "none", "hold", 0.3, [(0.3, "drop")]),
 ("Even my lies stayed dry.", "n", "none", "lull", 0.3, []),

 ("That night, Mom tucked me in.", "n", "none", "lull", 0.1, []),
 ("Everything's fine, she said.", "m", "none", "lull", 0.1, []),
 ("And a cloud formed over her head.", "n", "none", "tense", 0.1, [(0.9, "cloudpop")]),
 ("Inside my house.", "n", "none", "tense", 0.3, []),
 ("Rain on my blanket,", "n", "rain_l", "tense", 0, [(0.2, "drop"), (0.6, "drop"), (0.9, "drop")]),
 ("rain on my pillow.", "n", "rain_l", "tense", 0.2, [(0.2, "drop"), (0.5, "drop")]),
 ("She just wiped her face and smiled.", "n", "none", "tense", 0.15, [(0.5, "whoosh")]),
 ("I realized every adult around me had been getting wet for years.", "n", "none", "tense", 0.2, [(0.0, "heartbeat")]),
 ("Just never me.", "n", "none", "hold", 0.6, [(0.0, "heartbeat")]),

 ("Next day I asked my teacher,", "n", "none", "tense", 0, []),
 ("Is something wrong with me?", "n", "none", "tense", 0.25, []),
 ("No. Nothing at all.", "t", "none", "tense", 0.15, [(1.3, "cloudpop")]),
 ("Her cloud broke open.", "n", "rain_h", "tense", 0.1, [(0.0, "thunder"), (0.2, "umb_open")]),
 ("The whole class stared.", "n", "rain_h", "tense", 0.3, [(0.1, "umb_open"), (0.3, "umb_open")]),

 ("Then I walked home,", "n", "rain_h", "rainy", 0, []),
 ("and every grown-up I passed", "n", "rain_h", "rainy", 0, []),
 ("stopped talking.", "n", "rain_h", "rainy", 0.25, []),
 ("They just stood there, soaked, saying nothing.", "n", "rain_h", "rainy", 0.3, [(1.6, "thunder")]),

 ("I found Mom.", "n", "rain_l", "rainy", 0.1, []),
 ("Say one true thing.", "n", "rain_l", "rainy", 0.2, []),
 ("I'm proud of you.", "m", "none", "warm", 0.3, []),
 ("Dry.", "n", "none", "hold", 0.5, []),
 ("Say you're normal.", "n", "none", "tense", 0.2, [(0.0, "heartbeat")]),
 ("She hesitated.", "n", "none", "tense", 0.5, [(0.0, "heartbeat"), (0.8, "heartbeat")]),
 ("You're completely normal.", "m", "none", "tense", 0.1, [(1.4, "cloudpop"), (1.5, "boom")]),
 ("The sky exploded.", "n", "storm", "epic", 0.15, [(0.0, "thunder"), (0.1, "boom")]),
 ("And that's when I saw it.", "n", "storm", "epic", 0.2, []),
 ("Every cloud in the sky had a thin glowing thread,", "n", "storm", "epic", 0, [(0.4, "riser")]),
 ("and every thread led to me.", "n", "storm", "epic", 0.35, [(0.8, "chime")]),

 ("The rain isn't a rule.", "n", "storm", "hold", 0.5, []),
 ("It's me.", "n", "none", "none", 1.0, [(0.0, "boom")]),
 ("It's always been me.", "n", "rain_l", "epic", 0.2, [(0.0, "riser")]),
 ("It falls on liars because I can't stand being lied to.", "n", "rain_h", "epic", 0.3, []),
 ("And I'd been standing in the middle of the storm my whole life.", "n", "storm", "epic", 0.5, [(1.5, "thunder")]),

 ("Mom whispered, Please don't be scared.", "n", "rain_l", "warm", 0.2, []),
 ("And I smiled and said, I'm fine.", "n", "none", "tense", 0.4, []),
 ("It was the first lie I'd ever told.", "n", "none", "tense", 0.3, [(1.5, "cloudpop")]),
 ("The first drop landed on my hand.", "n", "none", "hold", 0.5, [(0.3, "heartbeat"), (1.7, "drop")]),
 ("Then every umbrella in town closed at once.", "n", "none", "hold", 0.2, [(1.9, "umb_close")]),
 ("And every cloud in the world turned to look at me.", "n", "storm", "epic", 1.6, [(1.6, "boom"), (1.6, "thunder")]),
]
import os
if os.path.exists("script.json"):
    SCRIPT = json.load(open("script.json"))
    def _pad(b):
        try: return max(0.0, min(2.0, float(b.get("pad", 0) or 0)))
        except (TypeError, ValueError): return 0.0
    B = [(b["text"], E.norm_voice(b.get("voice")), E.norm_amb(b.get("amb")),
          E.norm_music(b.get("music")), _pad(b),
          [tuple(x) for x in E.norm_sfx_list(b.get("sfx"))]) for b in SCRIPT["beats"]]
else:
    SCRIPT = None
if SCRIPT and E.norm_lang(SCRIPT.get("lang")) == "hi":
    VOICES = {"n": ("hm_omega", 1.0), "m": ("hf_alpha", 1.0), "t": ("hf_beta", 1.0)}; LANG_CODE = "hi"
QUOTE_FIX = {  # words spoken by the character voice only (dialogue beats): part of the text after the comma
}
GAP_COMMA, GAP_STOP, MIN_BEAT = 0.12, 0.26, 1.15

# ------------------------------------------------------------------ voice + timeline
print("voice...", flush=True)
k = Kokoro("kokoro.onnx", "voices.bin")
clips, tl, t = [], [], 0.6
for i, (text, v, amb, mus, pad, sfx) in enumerate(B):
    spoken = text
    if v != "n":
        pass
    if i == 19: pass
    # character beats: the narrator says "she said" outside the quote; keep one voice per beat for simplicity
    vn, sp = VOICES.get(E.norm_voice(v), VOICES["n"])
    s, sr = k.create(spoken, voice=vn, speed=sp, lang=LANG_CODE)
    s = np.asarray(s, dtype=np.float64)
    idx = np.where(np.abs(s) > 0.015)[0]
    s = s[idx[0]: idx[-1] + 1]
    s = np.interp(np.linspace(0, len(s) - 1, int(len(s) * SR / sr)), np.arange(len(s)), s)
    s = s * 0.9 / (np.abs(s).max() + 1e-9)
    s[:300] *= np.linspace(0, 1, 300); s[-500:] *= np.linspace(1, 0, 500)
    dur = len(s) / SR
    gap = GAP_COMMA if text.rstrip().endswith(",") else GAP_STOP
    total = max(MIN_BEAT, dur + gap + pad)
    ws = text.replace("-", " ").split()
    wts = np.array([len("".join(c for c in w if _keep(c))) + 1.2 + (0.8 if w[-1] in ",.?!।॥" else 0) for w in ws], float)
    edges = np.concatenate([[0], np.cumsum(wts)]) / wts.sum() * dur
    words = [dict(w="".join(c for c in w if _keep(c)).upper(), t0=round(t + a, 3), t1=round(t + b, 3))
             for w, a, b in zip(ws, edges[:-1], edges[1:])]
    tl.append(dict(i=i, text=text, v=v, t0=round(t, 3), t1=round(t + total, 3), vt0=round(t, 3), vdur=round(dur, 3), words=words, amb=amb, mus=mus, sfx=sfx))
    clips.append((t, s))
    t += total
    print(f" {i:02d} {t:6.2f} {text[:40]}", flush=True)
T_TOTAL = round(t + 0.8, 3)
N = int(T_TOTAL * SR)
voice = np.zeros(N)
for t0, s in clips:
    i0 = int(t0 * SR); voice[i0: i0 + len(s)] += s

# ------------------------------------------------------------------ helpers
def place(buf, sig, t, g=1.0):
    i = int(t * SR)
    if i >= len(buf) or i < 0: return
    j = min(len(buf), i + len(sig)); buf[i:j] += sig[: j - i] * g
def noise(n): return rng.standard_normal(n)
def bp(x, lo, hi):
    f = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR); f[(fr < lo) | (fr > hi)] = 0
    return np.fft.irfft(f, len(x))
def tone(f, dur, decay=4.0, harm=((1, 1.0),), att=0.004, g=0.3):
    n = int(dur * SR); t_ = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * h * t_) for h, a in harm)
    e = np.minimum(1, t_ / att) * np.exp(-t_ * decay)
    return s * e * g

# ------------------------------------------------------------------ sfx
def sfx(kind):
    kind = E.norm_sfx(kind)
    if kind == "drop":
        n = int(0.25 * SR); t_ = np.arange(n) / SR
        return np.sin(2 * np.pi * np.cumsum(1500 - 900 * np.minimum(t_ / 0.08, 1)) / SR) * np.exp(-t_ * 26) * 0.5
    if kind == "cloudpop":
        n = int(0.4 * SR); t_ = np.arange(n) / SR
        s = np.sin(2 * np.pi * np.cumsum(180 + 700 * np.exp(-t_ * 25)) / SR) * np.exp(-t_ * 14)
        s += bp(noise(n), 500, 3500) * np.exp(-t_ * 22) * 0.5
        return s * 0.7
    if kind == "umb_open":
        n = int(0.35 * SR); t_ = np.arange(n) / SR
        s = bp(noise(n), 800, 5000) * np.exp(-t_ * 18) * 0.6
        s += np.sin(2 * np.pi * 220 * t_) * np.exp(-t_ * 30) * 0.5
        return s
    if kind == "umb_close":
        out = np.zeros(int(0.9 * SR))
        for j in range(10):
            n = int(0.18 * SR); t_ = np.arange(n) / SR
            place(out, (bp(noise(n), 600, 4000) * np.exp(-t_ * 30) + np.sin(2 * np.pi * 180 * t_) * np.exp(-t_ * 35) * 0.5) * 0.5, j * 0.012 + rng.random() * 0.01)
        return out
    if kind == "chime":
        out = np.zeros(int(1.6 * SR))
        for j, f in enumerate([880, 1318.5, 1760]): place(out, tone(f, 1.4, 3.0, ((1, 1), (2, .3)), g=0.2), j * 0.09)
        return out
    if kind == "whoosh":
        n = int(0.5 * SR); t_ = np.arange(n) / SR
        return bp(noise(n), 300, 4000) * np.sin(np.pi * t_ / 0.5) ** 1.5 * 0.45
    if kind == "scratch":
        n = int(0.45 * SR); t_ = np.arange(n) / SR
        f = 900 + 1500 * np.sin(2 * np.pi * 7 * t_) * np.exp(-t_ * 4)
        s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25 + bp(noise(n), 1500, 6000) * 0.4
        return s * np.exp(-t_ * 3.5) * 0.9
    if kind == "heartbeat":
        out = np.zeros(int(1.0 * SR))
        for off in (0, 0.26):
            n = int(0.3 * SR); t_ = np.arange(n) / SR
            place(out, np.sin(2 * np.pi * np.cumsum(70 - 35 * np.minimum(t_ / 0.12, 1)) / SR) * np.exp(-t_ * 16), off)
        return out * 0.95
    if kind == "thunder":
        n = int(3.6 * SR); t_ = np.arange(n) / SR
        low = bp(noise(n), 25, 160) * np.exp(-t_ * 1.0) * (1 + 0.5 * np.sin(2 * np.pi * 3 * t_))
        crack = bp(noise(n), 800, 7000) * np.exp(-t_ * 22)
        s = low / (np.abs(low).max() + 1e-9) * 0.9 + crack / (np.abs(crack).max() + 1e-9) * 0.6
        return s * 0.85
    if kind == "boom":
        n = int(2.4 * SR); t_ = np.arange(n) / SR
        s = np.sin(2 * np.pi * np.cumsum(90 * np.exp(-t_ * 1.5) + 28) / SR) * np.exp(-t_ * 1.7)
        s += bp(noise(n), 40, 300) * np.exp(-t_ * 5) * 0.6
        return s * 1.0
    if kind == "riser":
        n = int(2.6 * SR); t_ = np.arange(n) / SR
        x = bp(noise(n), 400, 7000) * (t_ / 2.6) ** 2
        return x / (np.abs(x).max() + 1e-9) * 0.4 + np.sin(2 * np.pi * np.cumsum(120 + 500 * (t_ / 2.6) ** 2) / SR) * (t_ / 2.6) ** 2 * 0.15
    return np.zeros(10)

sfxb = np.zeros(N)
for b in tl:
    for off, kind in b["sfx"]:
        place(sfxb, sfx(kind), b["t0"] + off, 0.9)

# ------------------------------------------------------------------ ambience (rain bed)
amb_level = {"none": 0.0, "rain_l": 0.10, "rain_h": 0.22, "storm": 0.30}
curve = np.zeros(N)
for b in tl:
    curve[int(b["t0"] * SR): int(b["t1"] * SR)] = amb_level.get(E.norm_amb(b.get("amb")), 0.0)
curve[int(tl[-1]["t1"] * SR):] = 0.0
k_ = int(0.5 * SR); curve = np.convolve(curve, np.ones(k_) / k_, mode="same")
rainn = bp(noise(N), 1200, 9000) * 0.6 + bp(noise(N), 200, 1000) * 0.3
amb = rainn / (np.abs(rainn).max() + 1e-9) * curve

# ------------------------------------------------------------------ music
print("music...", flush=True)
music = np.zeros(N)
def seg_range(mood):
    out, cur = [], None
    for b in tl:
        if cur and cur[0] == b["mus"]: cur[2] = b["t1"]
        else:
            if cur: out.append(tuple(cur))
            cur = [b["mus"], b["t0"], b["t1"]]
    out.append(tuple(cur)); return out
def pad_chord(buf, freqs, t0, dur, g=0.06):
    n = int(dur * SR); t_ = np.arange(n) / SR
    env = np.minimum(1, t_ / 0.8) * np.minimum(1, (dur - t_) / 0.8)
    for f in freqs:
        for det in (-0.4, 0, 0.5):
            s = sum(np.sin(2 * np.pi * (f + det) * h * t_) / h for h in (1, 2, 3, 4))
            place(buf, s * env * g / 3, t0)
import glob, random as _random, subprocess as _sp
MUSIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "music")
_cache = {}
def ext_track(mood, a, L):
    """Use a real/pre-made track from the music/ folder if one exists for this mood (names like sunny_1.mp3)."""
    files = sorted(glob.glob(os.path.join(MUSIC_DIR, mood + "*.mp3")) + glob.glob(os.path.join(MUSIC_DIR, mood + "*.wav")) + glob.glob(os.path.join(MUSIC_DIR, mood + "*.m4a")))
    if not files: return None
    r = _random.Random(int(a * 1000) + len(mood))
    f = r.choice(files)
    if f not in _cache:
        raw = _sp.run(["ffmpeg", "-v", "error", "-i", f, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
        x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
        if len(x) < SR: return None
        _cache[f] = x / (np.sqrt(np.mean(x ** 2)) + 1e-9) * 0.10
    x = _cache[f]; n = int(L * SR)
    st = r.randrange(0, max(1, len(x) - 1))
    y = np.concatenate([x[st:], x[:st]]) if st else x
    y = np.tile(y, n // len(y) + 1)[:n].copy()
    fi = int(min(0.35, L / 3) * SR); y[:fi] *= np.linspace(0, 1, fi); y[-fi:] *= np.linspace(1, 0, fi)
    return y

def render(mood, a, b):
    mood = E.norm_music(mood)
    L = b - a; buf = np.zeros(int(L * SR) + SR)
    _e = ext_track(mood, a, L)
    if _e is not None: return _e
    if mood == "sunny":
        beat = 0.6; ch = [[261.6, 329.6, 392.0], [196.0, 246.9, 392.0], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6]]
        for bar in range(int(L / (4 * beat)) + 1):
            c = ch[bar % 4]
            pad_chord(buf, [c[0], c[1], c[2]], bar * 4 * beat, 4 * beat + 0.4, 0.05)
            for st in range(8):
                f = [c[0], c[1], c[2], c[1], c[0], c[2], c[1], c[2]][st] * 2
                place(buf, tone(f, 0.5, 7, ((1, 1), (4, 0.3)), g=0.18), bar * 4 * beat + st * beat / 2)
            place(buf, tone(c[0] / 2, 0.6, 5, g=0.35), bar * 4 * beat); place(buf, tone(c[0] / 2, 0.6, 5, g=0.25), bar * 4 * beat + 2 * beat)
    elif mood == "quirky":
        beat = 0.5; roots = [130.8, 164.8, 196.0, 164.8]
        for st in range(int(L / beat) + 1):
            f = roots[st % 4]
            place(buf, tone(f, 0.25, 12, ((1, 1), (2, .4)), g=0.32), st * beat)
            if st % 2: place(buf, tone(f * 4, 0.12, 25, ((1, 1),), g=0.14), st * beat + 0.25)
    elif mood == "lull":
        notes = [220.0, 261.6, 329.6, 440.0, 329.6, 261.6]
        for st in range(int(L / 0.55) + 1):
            place(buf, tone(notes[st % 6] * 2, 1.2, 3.2, ((1, 1), (3, 0.25), (5, 0.1)), g=0.17), st * 0.55)
        pad_chord(buf, [110.0, 164.8], 0, L + 0.5, 0.04)
    elif mood == "tense":
        pad_chord(buf, [73.4, 110.0, 116.5], 0, L + 0.5, 0.09)
        for st in range(int(L / 1.0) + 1):
            place(buf, tone(55, 0.5, 8, g=0.35), st * 1.0)
            if st % 3 == 2: place(buf, tone(932.3, 1.4, 2.5, ((1, 1),), g=0.04), st * 1.0 + 0.2)
    elif mood == "rainy":
        notes = [293.7, 349.2, 440.0, 523.3, 440.0, 349.2, 293.7, 261.6]
        for st in range(int(L / 0.9) + 1):
            place(buf, tone(notes[st % 8], 1.6, 2.6, ((1, 1), (2, .35), (3, .15)), g=0.22), st * 0.9)
        pad_chord(buf, [73.4, 110.0, 146.8], 0, L + 0.5, 0.05)
    elif mood == "warm":
        pad_chord(buf, [174.6, 220.0, 261.6, 349.2], 0, L + 0.6, 0.09)
        for st in range(int(L / 0.8) + 1):
            place(buf, tone([440.0, 523.3, 698.5][st % 3], 1.5, 2.8, ((1, 1), (2, .3)), g=0.12), st * 0.8)
    elif mood == "epic":
        ch = [[73.4, 110.0, 146.8, 174.6], [58.3, 87.3, 116.5, 146.8], [65.4, 98.0, 130.8, 164.8], [73.4, 110.0, 146.8, 174.6]]
        bl = 2.8
        for bar in range(int(L / bl) + 1):
            c = ch[bar % 4]
            pad_chord(buf, c, bar * bl, bl + 0.8, 0.12)
            place(buf, tone(c[0] / 2, 1.8, 2.0, g=0.55), bar * bl)
            for st in range(8):
                place(buf, tone(c[(st % 4)] * 4, 0.35, 6, ((1, 1), (2, .4)), g=0.07), bar * bl + st * bl / 8)
    elif mood == "hold":
        pad_chord(buf, [55.0, 82.4], 0, L + 0.5, 0.07)
    buf = buf[: int(L * SR)]
    fi = int(min(0.35, L / 3) * SR); buf[:fi] *= np.linspace(0, 1, fi); buf[-fi:] *= np.linspace(1, 0, fi)
    return buf
for mood, a, b in seg_range(None):
    mood = E.norm_music(mood)
    if mood == "none": continue
    place(music, render(mood, a, b), a, 1.0)

# ------------------------------------------------------------------ duck + mix
env_v = np.abs(voice); k2 = int(0.12 * SR); env_v = np.convolve(env_v, np.ones(k2) / k2, mode="same")
duck = 1 - 0.55 * np.clip(env_v / 0.12, 0, 1)
k3 = int(0.15 * SR); duck = np.convolve(duck, np.ones(k3) / k3, mode="same")
mix = voice * 1.0 + music * 0.55 * duck + sfxb * 0.7 + amb * 0.9
fade = int(0.6 * SR); mix[-fade:] *= np.linspace(1, 0, fade)
mix = mix / np.abs(mix).max() * 0.89
sf.write("audio.wav", mix.astype(np.float32), SR)

# mouth envelope (voice only), 30 fps
FPS = 30; nf = int(T_TOTAL * FPS) + 2
env = []
for f in range(nf):
    seg = voice[int(f / FPS * SR): int((f + 1) / FPS * SR)]
    env.append(float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0)
mx = max(env) or 1
env = [round(min(1.0, e / mx * 1.7), 3) for e in env]
json.dump(dict(beats=tl, env=env, total=T_TOTAL, script=SCRIPT), open("story.json", "w"))
print("TOTAL", T_TOTAL, "beats", len(tl))
