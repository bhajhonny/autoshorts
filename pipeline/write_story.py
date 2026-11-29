"""Writes a story script (script.json) with the free Gemini API. Needs GEMINI_API_KEY."""
import json, os, sys, urllib.request, random
sys.path.insert(0, os.path.dirname(__file__))
from trends import ideas

SPEC = open(os.path.join(os.path.dirname(__file__), "script_format.md")).read()
KEY = os.environ["GEMINI_API_KEY"]
BASE = "https://generativelanguage.googleapis.com/v1beta"

def pick_model():
    if os.environ.get("GEMINI_MODEL"): return os.environ["GEMINI_MODEL"]
    d = json.loads(urllib.request.urlopen(f"{BASE}/models?pageSize=200&key={KEY}", timeout=30).read())
    ok = [m["name"].split("/")[-1] for m in d.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]
    bad = ("image", "tts", "live", "audio", "embed", "thinking", "robotics", "computer", "vision", "gemma", "learnlm", "nano", "veo", "lite")
    flash = sorted([m for m in ok if "flash" in m and not any(b in m for b in bad)], reverse=True)
    pro = sorted([m for m in ok if "pro" in m and not any(b in m for b in bad)], reverse=True)
    print("models available:", ok[:25])
    pref = [m for m in flash if "preview" not in m and "exp" not in m] or flash or pro or ok
    print("using", pref[0]); return pref[0]

MODEL = pick_model()

def call(prompt):
    url = f"{BASE}/models/{MODEL}:generateContent?key={KEY}"
    body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0}}
    r = urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=180)
    return json.loads(json.loads(r.read())["candidates"][0]["content"]["parts"][0]["text"])

SETS = {"square", "class", "bed", "street", "tower"}
CAMS = {"wide", "high", "side", "cuA", "cuB", "pushA", "pushB", "medA", "medB", "lowA", "lowB", "sideA", "sideB", "up"}

def validate(s):
    assert 30 <= len(s["beats"]) <= 70, "need 30-70 beats"
    for b in s["beats"]:
        assert b["text"].strip() and len(b["text"]) < 140
        assert b.get("set", "square") in SETS and b.get("cam", "wide") in CAMS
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
            if hasattr(e, "read"):
                try: print(e.read().decode()[:400])
                except Exception: pass
    raise SystemExit("story generation failed")

if __name__ == "__main__":
    main(*sys.argv[1:])
