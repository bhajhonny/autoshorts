"""Writes a story script. Tries several FREE models in turn (Groq, then Gemini) and skips any that are out of quota."""
import json, os, sys, urllib.request, urllib.error, random
sys.path.insert(0, os.path.dirname(__file__))
from trends import ideas

SPEC = open(os.path.join(os.path.dirname(__file__), "script_format.md"), encoding="utf-8").read()
GROQ, GEM = os.environ.get("GROQ_API_KEY", "").strip(), os.environ.get("GEMINI_API_KEY", "").strip()
UA = {"User-Agent": "Mozilla/5.0 autoshorts"}

class Quota(Exception): pass

def http(url, body=None, headers=None):
    import re, time
    h = dict(UA); h.update(headers or {})
    for attempt in range(6):
        req = urllib.request.Request(url, json.dumps(body).encode() if body else None, h)
        try:
            return json.loads(urllib.request.urlopen(req, timeout=240).read())
        except urllib.error.HTTPError as e:
            txt = e.read().decode()[:600]; print("HTTP", e.code, txt[:300])
            low = txt.lower()
            daily = "per day" in low or "(tpd)" in low or "(rpd)" in low or "perday" in low
            if e.code in (429, 503) and not daily and attempt < 5:
                m = re.search(r"try again in ([0-9.]+)\s*(ms|s|m)", txt)
                wait = 15.0
                if m:
                    wait = float(m.group(1)) * {"ms": 0.001, "s": 1, "m": 60}[m.group(2)]
                wait = min(max(wait + 3, 8), 75)
                print("  waiting %.0fs then retrying" % wait); time.sleep(wait); continue
            if e.code in (429, 402, 413) or "quota" in low or "rate limit" in low: raise Quota(txt)
            raise
    raise Quota("rate limited")

def groq_models():
    if not GROQ: return []
    try:
        ids = [m["id"] for m in http("https://api.groq.com/openai/v1/models", headers={"Authorization": "Bearer " + GROQ})["data"]]
    except Exception as e:
        print("groq list failed", e); return []
    print("groq models:", ids)
    want = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "llama-3.3-70b-versatile"]
    return [("groq", m) for m in want if m in ids]

def groq_call(model, prompt):
    body = {"model": model, "temperature": 1.0, "max_tokens": 4000, "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": "You output only valid JSON."}, {"role": "user", "content": prompt}]}
    if "gpt-oss" in model: body["reasoning_effort"] = "low"
    d = http("https://api.groq.com/openai/v1/chat/completions", body, {"Authorization": "Bearer " + GROQ, "Content-Type": "application/json"})
    return json.loads(d["choices"][0]["message"]["content"])

def gem_models():
    return [("gemini", m) for m in ("gemini-flash-latest", "gemini-3.8-flash", "gemini-3.5-flash-lite")] if GEM else []

def gem_call(model, prompt):
    d = http(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEM}",
             {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0}},
             {"Content-Type": "application/json"})
    return json.loads(d["candidates"][0]["content"]["parts"][0]["text"])

SETS = ["square", "class", "bed", "street", "tower", "forest", "rooftop", "beach"]
CAMS = {"wide", "high", "side", "cuA", "cuB", "pushA", "pushB", "medA", "medB", "lowA", "lowB", "sideA", "sideB", "up"}
KINDS = {"rain", "rainbow", "hearts", "stars", "notes", "bubbles", "coins", "marbles", "sparkles", "leaves", "snow"}
MOODS = {"day", "dusk", "night", "rainnight", "storm", "stormdusk", "class"}

GENRES = ["warm friendship comedy", "school drama with a big twist", "mystery with a funny reveal", "bittersweet family story",
          "underdog contest story", "light spooky adventure (kid-safe)", "first-crush story", "lost-and-found adventure",
          "prank gone wrong", "kindness-pays-off story", "rivalry that turns into friendship", "keeping-a-secret story"]
RULES = [("every lie makes a rain cloud appear over your head", "rain"), ("every kind act makes a rainbow appear above you", "rainbow"),
         ("hearts float up whenever you like someone", "hearts"), ("stars sparkle around you when you tell the truth", "stars"),
         ("when you sing, music notes drift out and show how you feel", "notes"), ("bubbles float up when you are nervous", "bubbles"),
         ("coins shower down when you keep a promise", "coins"), ("your tears turn into bouncing marbles", "marbles"),
         ("sparkles surround anyone who is hiding something", "sparkles"), ("pink petals fall when you are embarrassed", "leaves"),
         ("snow falls over anyone who feels lonely", "snow"), ("a rainbow shows when you are brave", "rainbow"),
         ("music notes float out when you tell a joke that is not funny", "notes"), ("hearts pop out when you say sorry and mean it", "hearts"),
         ("stars appear when you help a stranger", "stars"), ("coins rain down when you share your lunch", "coins")]
TWISTS = ["the 'villain' was secretly helping all along", "the narrator caused the whole problem", "the rule exposes the narrator's biggest secret",
          "one tiny act of kindness fixes everything", "the rival needs the exact same help", "the rule was a gift, not a curse",
          "the 'monster' is just lonely", "the narrator must break the rule to do the right thing", "everyone had the same secret"]
TONES = ["funny and fast", "heartwarming", "tense, then a huge relief", "bittersweet, ending hopeful", "wholesome chaos"]
NAMES_A = ["Leo", "Maya", "Ravi", "Finn", "Aiko", "Omar", "Ivy", "Sam", "Nia", "Kai"]
NAMES_HI_A = ["आरव", "रोहन", "कबीर", "अर्जुन", "विहान", "ईशान", "नील", "अयान"]
NAMES_HI_B = ["मीरा", "सिया", "आन्या", "तारा", "रिया", "जिया", "नैना", "कियारा"]
LANGUAGE = os.environ.get("LANGUAGE", "en").strip().lower()
HINDI_RULES = """
LANGUAGE: Write ALL spoken text (every beat "text"), the title and the description in natural, simple, everyday HINDI in Devanagari script (no English letters, no transliteration), like a lively storyteller talking to friends. Short punchy lines (5-10 words). Use Hindi names. The cold open should be like "इस दुनिया में, ..." (In this world, ...). Keep ALL JSON keys and enum values (set, cam, mood, kind, voice, music...) in English exactly as specified. Hashtags may stay in English (#shorts #hindistory).
"""
NAMES_B = ["Mira", "Theo", "Zoe", "Kofi", "Luna", "Arjun", "Pip", "Nora", "Diego", "Sana"]

def cards(used):
    r = random.Random(); rule, kind = r.choice(RULES)
    sets = r.sample(SETS, 3)
    c = {"genre": r.choice(GENRES), "world_rule": rule, "suggested_effect_kind": kind, "locations_to_use": sets,
         "twist": r.choice(TWISTS), "tone": r.choice(TONES), "narrator_name": ("गोलू भैया" if LANGUAGE == "hi" else "Golu Bhaiyaa"), "second_character_name": r.choice(NAMES_HI_B if LANGUAGE == "hi" else NAMES_B)}
    return c

def validate(s):
    bs = s["beats"]
    s.setdefault("characters", {})["A"] = {"style": "golu"}
    assert 3 <= len(bs) <= 40, "bad beat count %d" % len(bs)
    for b in bs:
        assert b["text"].strip() and len(b["text"]) < 150
        b["voice"] = b.get("voice", "n") if b.get("voice", "n") in ("n", "m", "t") else "n"
        b["set"] = b.get("set", "square") if b.get("set", "square") in SETS else "square"
        b["cam"] = b.get("cam", "wide") if b.get("cam", "wide") in CAMS else "wide"
        if b.get("mood") not in MOODS: b.pop("mood", None)
        for t in ([b["tell"]] if isinstance(b.get("tell"), dict) else (b.get("tell") or [])):
            if t.get("kind") not in KINDS: t["kind"] = "rain"
        if b.get("ambient") not in ("snow", "leaves", "sparkles", "bubbles"): b.pop("ambient", None)
    # auto-repair: at least 3 locations, no camera used 3 beats in a row
    if len({b["set"] for b in bs}) < 2:
        other = [x for x in SETS if x != bs[0]["set"]][0]; n = len(bs)
        for i, b in enumerate(bs):
            if i >= n // 2: b["set"] = other
    order = ["wide", "two", "medA", "twoB", "pushA", "side", "medB", "high"]
    for i in range(2, len(bs)):
        if bs[i]["cam"] == bs[i - 1]["cam"] == bs[i - 2]["cam"]:
            bs[i]["cam"] = order[i % len(order)]
    return s

ACTS = [
    "ACT 1 OF 3. Output the FULL JSON object (title, description, tags, characters, beats) but with ONLY the first 16-22 beats: cold-open hook, the world rule shown visually, the narrator's want and fear, the first complication. Do NOT end the story.",
    "ACT 2 OF 3. Output JSON {\"beats\":[...]} with 16-22 NEW beats: escalation, rising stakes, a reversal, the TWIST, and the darkest moment. Continue seamlessly. Do NOT end the story. Use the same beat fields and keep varying set, mood, cam and tell.",
    "ACT 3 OF 3. Output JSON {\"beats\":[...]} with 16-22 NEW beats: the climax, the payoff that re-frames the opening rule, and a final hook line. END the story. Use the same beat fields.",
]

def write_acts(call, model, base, plan):
    story = None
    for i, act in enumerate(ACTS):
        err = None
        for attempt in range(3):
            try:
                ctx = "\n\nSTORY PLAN (follow it): " + json.dumps(plan)
                if story:
                    ctx += "\n\nSTORY SO FAR\nTitle: " + story["title"] + "\nCharacters: " + json.dumps(story["characters"]) + "\nBeats so far (text only): " + json.dumps([b["text"] for b in story["beats"]])
                out = call(model, base + ctx + "\n\nNOW WRITE " + act + (f"\nFix this problem from your last attempt: {err}" if err else ""))
                new = out["beats"]
                assert len(new) >= 10, "act %d had only %d beats, need 16-22" % (i + 1, len(new))
                assert all(isinstance(b, dict) and b.get("text") for b in new), "bad beat"
                if story is None:
                    assert out.get("title") and out.get("characters"), "act 1 needs title and characters"
                    story = out
                else:
                    story["beats"] = story["beats"] + new
                print("  act", i + 1, "ok, beats so far:", len(story["beats"]))
                break
            except Quota: raise
            except Exception as e:
                err = repr(e)[:250]; print("  retry:", err)
        else:
            raise RuntimeError("act %d failed" % (i + 1))
    return story

def make_plan(call, model, base, c):
    p = base + "\n\nCREATIVE CARDS FOR THIS STORY (you must use them):\n" + json.dumps(c) + \
        "\n\nFirst write a tight STORY PLAN as JSON: {\"premise\":\"one sentence\",\"world_rule\":\"...\",\"narrator\":{\"name\":\"\",\"want\":\"\",\"fear\":\"\"},\"second_character\":{\"name\":\"\",\"role\":\"\"},\"effect_kind\":\"" + c["suggested_effect_kind"] + "\",\"act1\":\"...\",\"act2_twist\":\"...\",\"act3_payoff\":\"...\",\"final_hook_line\":\"...\"}. Make it surprising and emotional. Output only JSON."
    for _ in range(2):
        try:
            d = call(model, p)
            if isinstance(d, dict) and d.get("premise"): d["cards"] = c; return d
        except Quota: raise
        except Exception as e: print("  plan retry:", repr(e)[:150])
    return {"cards": c}


def words(s):
    return sum(len(b["text"].split()) for b in s["beats"])

MAXW = 135 if LANGUAGE != "hi" else 125

def write_short(call, model, base, c):
    err = None
    for attempt in range(3):
        try:
            p = base + "\n\nCREATIVE CARDS FOR THIS STORY (you must use them):\n" + json.dumps(c) + \
                "\n\nThe narrator and hero is ALWAYS \"Golu Bhaiyaa\" (a cheerful, brave, slightly clumsy desi big-brother figure with a big mustache, loved by everyone). Other characters call him that name in dialogue at least twice. Write the COMPLETE story now as ONE JSON object (title, description, tags, characters, beats). EXACTLY 12-16 beats and at most 120 spoken words in total, so the video is 45-50 seconds. Output only JSON." + \
                (("\nFix this problem from your last attempt: " + err) if err else "")
            out = call(model, p)
            assert out.get("title") and out.get("characters") and out.get("beats"), "missing title/characters/beats"
            assert all(isinstance(b, dict) and b.get("text") for b in out["beats"]), "bad beat"
            n = len(out["beats"]); w = words(out)
            assert 10 <= n <= 20, "you wrote %d beats, need 12-16" % n
            assert w <= MAXW, "you wrote %d words, the limit is 120 words in total; shorten it" % w
            return out
        except Quota: raise
        except Exception as e:
            err = repr(e)[:250]; print("  retry:", err)
    raise RuntimeError("short story failed")

def convert_mine(call, model, text):
    """User supplied their own script: keep their words, only add the visual direction."""
    hindi = any("\u0900" <= ch <= "\u097f" for ch in text)
    p = SPEC + "\n\nThe author wrote the script below. DO NOT change, translate, shorten or add to their wording: each line of it becomes the \"text\" of one or more consecutive beats (split long lines at sentence ends, max 150 characters per beat). Lines starting with 'A:' or 'narrator:' are voice \"n\"; lines starting with 'B:' or 'friend:' use voice \"m\" and B on screen. Lines without a prefix are narration (voice \"n\"). You decide everything visual: title (if the author gave none), description, tags, characters, set, mood, cam, poses, tells, sfx, music. Output only JSON in the format above.\n\nAUTHOR SCRIPT:\n" + text
    err = None
    for attempt in range(3):
        try:
            out = call(model, p + (("\nFix this problem from your last attempt: " + err) if err else ""))
            assert out.get("characters") and out.get("beats"), "missing characters/beats"
            out.setdefault("title", text.strip().split("\n")[0][:70])
            out.setdefault("description", ""); out.setdefault("tags", [])
            out["lang"] = "hi" if hindi else "en"
            return out
        except Quota: raise
        except Exception as e:
            err = repr(e)[:250]; print("  retry:", err)
    raise RuntimeError("could not convert your script")

def mine_path():
    p = os.environ.get("MY_SCRIPT", "").strip()
    return p if p and os.path.exists(p) and open(p, encoding="utf-8").read().strip() else ""

def main(out="script.json", past="state/past_titles.json"):
    used = json.load(open(past)) if os.path.exists(past) else []
    idea = ideas(); random.shuffle(idea["yt"]); random.shuffle(idea["trends"])
    base = SPEC + "\n\nTRENDING IDEAS (loose inspiration only, never copy names or news):\n" + json.dumps({k: v[:8] for k, v in idea.items()}) + \
        "\n\nDO NOT repeat these earlier titles or plots:\n" + json.dumps(used[-40:]) + "\n\nOutput only JSON." + (HINDI_RULES if LANGUAGE == "hi" else "")
    cands = groq_models() + gem_models()
    print("candidates:", cands)
    if not cands: raise SystemExit("No API key found. Put your Groq key in make_video.bat after set GROQ_API_KEY=")
    c = cards(used); print("cards:", c)
    mine = mine_path()
    if mine:
        txt = open(mine, encoding="utf-8").read().strip()
        if txt.startswith("{"):
            s = validate(json.loads(txt)); s.setdefault("lang", "hi" if LANGUAGE == "hi" else "en")
            json.dump(s, open(out, "w", encoding="utf-8"), indent=1); print("OK using your JSON script", len(s["beats"])); return
    for prov, model in cands:
        try:
            print("trying", prov, model)
            call = groq_call if prov == "groq" else gem_call
            if mine:
                s = validate(convert_mine(call, model, txt))
            else:
                s = validate(write_short(call, model, base, c))
                s["lang"] = "hi" if LANGUAGE == "hi" else "en"
            json.dump(s, open(out, "w", encoding="utf-8"), indent=1); used.append(s["title"]); os.makedirs(os.path.dirname(past) or ".", exist_ok=True); json.dump(used, open(past, "w"))
            print("OK", prov, model, s["title"], len(s["beats"])); return
        except Quota:
            print("out of quota, next model")
        except Exception as e:
            print("model failed:", repr(e)[:200])
    raise SystemExit("story generation failed on every free model")

if __name__ == "__main__":
    main(*sys.argv[1:])
