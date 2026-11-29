"""Writes a story script (script.json). Uses Groq (free) if GROQ_API_KEY is set, else Gemini (free)."""
import json, os, sys, urllib.request, urllib.error, random
sys.path.insert(0, os.path.dirname(__file__))
from trends import ideas

SPEC = open(os.path.join(os.path.dirname(__file__), "script_format.md")).read()
GROQ, GEM = os.environ.get("GROQ_API_KEY", "").strip(), os.environ.get("GEMINI_API_KEY", "").strip()
UA = {"User-Agent": "Mozilla/5.0 autoshorts"}

def http(url, body=None, headers=None):
    h = dict(UA); h.update(headers or {})
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None, h)
    try:
        return json.loads(urllib.request.urlopen(req, timeout=180).read())
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read().decode()[:500]); raise

def groq_model():
    d = http("https://api.groq.com/openai/v1/models", headers={"Authorization": "Bearer " + GROQ})
    ids = [m["id"] for m in d["data"]]
    print("groq models:", ids)
    bad = ("whisper", "guard", "tts", "playai", "orpheus", "distil", "prompt")
    good = [i for i in ids if not any(b in i for b in bad)]
    pref = [i for i in good if "70b" in i and "versatile" in i] or [i for i in good if "llama" in i and ("70b" in i or "scout" in i)] or good
    print("using", pref[0]); return pref[0]

def gem_model():
    d = http(f"https://generativelanguage.googleapis.com/v1beta/models?pageSize=200&key={GEM}")
    ok = [m["name"].split("/")[-1] for m in d.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]
    bad = ("image", "tts", "live", "audio", "embed", "robotics", "computer", "gemma", "lite")
    fl = sorted([m for m in ok if "flash" in m and not any(b in m for b in bad)], reverse=True)
    print("gemini models:", ok[:20]); print("using", (fl or ok)[0]); return (fl or ok)[0]

if GROQ:
    MODEL = os.environ.get("MODEL") or groq_model()
    def call(prompt):
        d = http("https://api.groq.com/openai/v1/chat/completions", {"model": MODEL, "temperature": 1.0, "max_tokens": 8000,
                 "response_format": {"type": "json_object"}, "messages": [{"role": "system", "content": "You output only valid JSON."}, {"role": "user", "content": prompt}]},
                 {"Authorization": "Bearer " + GROQ, "Content-Type": "application/json"})
        return json.loads(d["choices"][0]["message"]["content"])
else:
    MODEL = os.environ.get("MODEL") or gem_model()
    def call(prompt):
        d = http(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={GEM}",
                 {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0}},
                 {"Content-Type": "application/json"})
        return json.loads(d["candidates"][0]["content"]["parts"][0]["text"])

SETS = {"square", "class", "bed", "street", "tower"}
CAMS = {"wide", "high", "side", "cuA", "cuB", "pushA", "pushB", "medA", "medB", "lowA", "lowB", "sideA", "sideB", "up"}

def validate(s):
    assert 30 <= len(s["beats"]) <= 70, "need 30-70 beats"
    for b in s["beats"]:
        assert b["text"].strip() and len(b["text"]) < 140
        b["set"] = b.get("set", "square") if b.get("set", "square") in SETS else "square"
        b["cam"] = b.get("cam", "wide") if b.get("cam", "wide") in CAMS else "wide"
        b["voice"] = b.get("voice", "n") if b.get("voice", "n") in ("n", "m", "t") else "n"
    return s

def main(out="script.json", past="state/past_titles.json"):
    used = json.load(open(past)) if os.path.exists(past) else []
    idea = ideas(); random.shuffle(idea["yt"]); random.shuffle(idea["trends"])
    prompt = SPEC + "\n\nTRENDING IDEAS (use only as loose inspiration for a theme, never copy names or news):\n" + json.dumps({k: v[:10] for k, v in idea.items()}) + \
        "\n\nDO NOT repeat these earlier titles or their plots:\n" + json.dumps(used[-40:]) + "\n\nWrite ONE new story now. Output only the JSON."
    err = None
    for _ in range(4):
        try:
            s = validate(call(prompt + (f"\nFix this problem from your last attempt: {err}" if err else "")))
            json.dump(s, open(out, "w"), indent=1); used.append(s["title"]); os.makedirs(os.path.dirname(past), exist_ok=True); json.dump(used, open(past, "w"))
            print("OK", s["title"], len(s["beats"])); return
        except Exception as e:
            err = repr(e)[:300]; print("retry:", err)
    raise SystemExit("story generation failed")

if __name__ == "__main__":
    main(*sys.argv[1:])
