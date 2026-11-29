"""Writes a story script. Tries several FREE models in turn (Groq, then Gemini) and skips any that are out of quota."""
import json, os, sys, urllib.request, urllib.error, random
sys.path.insert(0, os.path.dirname(__file__))
from trends import ideas

SPEC = open(os.path.join(os.path.dirname(__file__), "script_format.md")).read()
GROQ, GEM = os.environ.get("GROQ_API_KEY", "").strip(), os.environ.get("GEMINI_API_KEY", "").strip()
UA = {"User-Agent": "Mozilla/5.0 autoshorts"}

class Quota(Exception): pass

def http(url, body=None, headers=None):
    h = dict(UA); h.update(headers or {})
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None, h)
    try:
        return json.loads(urllib.request.urlopen(req, timeout=240).read())
    except urllib.error.HTTPError as e:
        txt = e.read().decode()[:300]; print("HTTP", e.code, txt)
        if e.code in (429, 402, 413) or "quota" in txt.lower() or "rate limit" in txt.lower(): raise Quota(txt)
        raise

def groq_models():
    if not GROQ: return []
    try:
        ids = [m["id"] for m in http("https://api.groq.com/openai/v1/models", headers={"Authorization": "Bearer " + GROQ})["data"]]
    except Exception as e:
        print("groq list failed", e); return []
    print("groq models:", ids)
    want = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"] + [i for i in ids if "qwen" in i or "llama-3.3-70b" in i or "llama-4" in i]
    return [("groq", m) for m in want if m in ids]

def groq_call(model, prompt):
    body = {"model": model, "temperature": 1.0, "max_tokens": 6000, "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": "You output only valid JSON."}, {"role": "user", "content": prompt}]}
    if "gpt-oss" in model: body["reasoning_effort"] = "low"
    d = http("https://api.groq.com/openai/v1/chat/completions", body, {"Authorization": "Bearer " + GROQ, "Content-Type": "application/json"})
    return json.loads(d["choices"][0]["message"]["content"])

def gem_models():
    return [("gemini", m) for m in ("gemini-2.5-flash", "gemini-2.5-flash-lite")] if GEM else []

def gem_call(model, prompt):
    d = http(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEM}",
             {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0}},
             {"Content-Type": "application/json"})
    return json.loads(d["candidates"][0]["content"]["parts"][0]["text"])

SETS = {"square", "class", "bed", "street", "tower"}
CAMS = {"wide", "high", "side", "cuA", "cuB", "pushA", "pushB", "medA", "medB", "lowA", "lowB", "sideA", "sideB", "up"}
EXPRESSIONS = {"neutral", "smile", "grin", "nervous", "worry", "sad", "shock", "smug", "angry", "determined", "stiff", "deadpan", "soft", "stare"}
POSES = {"idle", "talk", "walk", "sit", "sit_talk", "shrug", "point", "up", "arms_out", "cover", "cross", "wipe", "wave", "hold", "palm", "think", "lie", "bedsit", "run"}
SFX_TYPES = {"drop", "cloudpop", "umb_open", "umb_close", "chime", "whoosh", "scratch", "heartbeat", "thunder", "boom", "riser"}

def validate(s):
    if not isinstance(s, dict):
        raise ValueError("story output must be a JSON object")
    beats = s.get("beats")
    if not isinstance(beats, list):
        raise ValueError("'beats' must be a JSON array")
    assert 30 <= len(beats) <= 70, "need 30-70 beats, got %d" % len(beats)
    for i, b in enumerate(beats):
        if not isinstance(b, dict):
            raise ValueError("beat %d must be a JSON object" % i)
        text = b.get("text")
        if not isinstance(text, str) or not text.strip() or len(text) >= 140:
            raise ValueError("beat %d needs non-empty text shorter than 140 characters" % i)

        # Normalize every SFX entry to the exact [offset, kind] shape.
        normalized_sfx = []
        raw_sfx = b.get("sfx")
        if raw_sfx is not None:
            if not isinstance(raw_sfx, list):
                raise ValueError("beat %d 'sfx' must be an array or null" % i)
            for j, effect in enumerate(raw_sfx):
                if not isinstance(effect, (list, tuple)) or len(effect) != 2:
                    raise ValueError("beat %d sfx entry %d must be [offset, kind]" % (i, j))
                offset, kind = effect
                if not isinstance(offset, (int, float)) or isinstance(offset, bool):
                    raise ValueError("beat %d sfx entry %d has invalid offset" % (i, j))
                if kind not in SFX_TYPES:
                    raise ValueError("beat %d sfx entry %d has unsupported kind %r" % (i, j, kind))
                normalized_sfx.append([float(offset), kind])
        b["sfx"] = normalized_sfx

        b["set"] = b.get("set", "square") if b.get("set", "square") in SETS else "square"
        b["cam"] = b.get("cam", "wide") if b.get("cam", "wide") in CAMS else "wide"
        b["voice"] = b.get("voice", "n") if b.get("voice", "n") in ("n", "m", "t") else "n"
        # Keep generated animation values within the engine's supported enums.
        for actor in ("A", "B"):
            state = b.get(actor)
            if isinstance(state, dict):
                if state.get("e") not in EXPRESSIONS:
                    state["e"] = "neutral"
                if state.get("pose") not in POSES:
                    state["pose"] = "idle"
    return s

def main(out="script.json", past="state/past_titles.json"):
    used = json.load(open(past)) if os.path.exists(past) else []
    idea = ideas(); random.shuffle(idea["yt"]); random.shuffle(idea["trends"])
    prompt = SPEC + "\n\nTRENDING IDEAS (use only as loose inspiration for a theme, never copy names or news):\n" + json.dumps({k: v[:10] for k, v in idea.items()}) + \
        "\n\nDO NOT repeat these earlier titles or their plots:\n" + json.dumps(used[-40:]) + "\n\nWrite ONE new story now. Output only the JSON."
    cands = groq_models() + gem_models()
    print("candidates:", cands)
    for prov, model in cands:
        err = None
        for attempt in range(2):
            try:
                print("trying", prov, model)
                s = (groq_call if prov == "groq" else gem_call)(model, prompt + (f"\nFix this problem from your last attempt: {err}" if err else ""))
                s = validate(s)
                json.dump(s, open(out, "w"), indent=1); used.append(s["title"]); os.makedirs(os.path.dirname(past), exist_ok=True); json.dump(used, open(past, "w"))
                print("OK", prov, model, s["title"], len(s["beats"])); return
            except Quota:
                print("out of quota, next model"); break
            except Exception as e:
                err = repr(e)[:250]; print("retry:", err)
    raise SystemExit("story generation failed on every free model")

if __name__ == "__main__":
    main(*sys.argv[1:])
