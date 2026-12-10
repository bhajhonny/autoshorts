"""Writes a story script. Tries several FREE models in turn (Groq, then Gemini) and skips any that are out of quota."""
import json, os, sys, urllib.request, urllib.error, random
sys.path.insert(0, os.path.dirname(__file__))
from trends import ideas

STYLE = os.environ.get("STYLE", "3d").strip().lower()
SPEC = open(os.path.join(os.path.dirname(__file__), "script_format_2d.md" if STYLE == "2d" else "script_format.md"), encoding="utf-8").read()
def _keys(n): return [v for v in (os.environ.get(n, "").strip(), os.environ.get(n + "_2", "").strip(), os.environ.get(n + "_3", "").strip()) if v]
GROQ_KEYS, GEM_KEYS = _keys("GROQ_API_KEY"), _keys("GEMINI_API_KEY")
GROQ, GEM = (GROQ_KEYS or [""])[0], (GEM_KEYS or [""])[0]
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
    return [("groq", m, k) for m in want if m in ids for k in GROQ_KEYS]

def groq_call(model, prompt, key=None):
    body = {"model": model, "temperature": 1.0, "max_tokens": 4000, "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": "You output only valid JSON."}, {"role": "user", "content": prompt}]}
    if "gpt-oss" in model: body["reasoning_effort"] = "low"
    d = http("https://api.groq.com/openai/v1/chat/completions", body, {"Authorization": "Bearer " + (key or GROQ), "Content-Type": "application/json"})
    return json.loads(d["choices"][0]["message"]["content"])

def gem_models():
    return [("gemini", m, k) for m in ("gemini-flash-latest", "gemini-3.8-flash", "gemini-3.5-flash-lite") for k in GEM_KEYS]

def gem_call(model, prompt, key=None):
    d = http(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key or GEM}",
             {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0}},
             {"Content-Type": "application/json"})
    return json.loads(d["candidates"][0]["content"]["parts"][0]["text"])

SETS = ["square", "class", "bed", "street", "tower", "forest", "rooftop", "beach"]
CAMS = {"wide", "high", "side", "cuA", "cuB", "pushA", "pushB", "medA", "medB", "lowA", "lowB", "sideA", "sideB", "up"}
KINDS = {"rain", "rainbow", "hearts", "stars", "notes", "bubbles", "coins", "marbles", "sparkles", "leaves", "snow"}
PROPS = {"cake", "book", "phone", "ball", "gift", "trophy", "laddoo", "pizza", "paper", "bat", "kite", "balloon", "dog", "cat", "chest", "money", "umbrella", "camera"}
MOODS = {"day", "dusk", "night", "rainnight", "storm", "stormdusk", "class"}

GENRES = ["high-stakes town rule survival", "supernatural mystery with a loophole twist", "bittersweet sacrifice story",
          "tyrant vs clever kid showdown", "cursed game with a midnight deadline", "secret power with a hidden cost",
          "forbidden woods monster thriller", "underdog trial with a clever twist"]
RULES = [("everyone must copy the person wearing the golden crown, or turn to stone at midnight", "sparkles"),
         ("on your 12th birthday you add one permanent rule to the world, unless the ruler vetoes it", "stars"),
         ("saying the monster's forgotten name forces it to obey whatever you command", "rain"),
         ("everyone can fly as long as they hold a single breath, and drop the moment they exhale", "bubbles"),
         ("whoever still holds the glowing tag mark at midnight is taken forever", "sparkles"),
         ("every lie summons a storm cloud over your head that never stops raining", "rain"),
         ("your shadow moves on its own, but disappears the moment the lights go out", "sparkles"),
         ("every promise drops a golden coin, and breaking one turns your coins to ash", "coins"),
         ("when you feel true fear, snow begins falling indoors around you", "snow"),
         ("music notes float out of anyone who is keeping a life-or-death secret", "notes")]
TWISTS = ["a literal wordplay loophole flips the villain's own rule against them",
          "a best friend secretly sacrifices themselves to save the narrator",
          "the narrator turns the deadly rule back onto the monster itself",
          "the rule never said the thing had to belong to you",
          "the creepy curse was actually a lost loved one protecting the narrator",
          "the villain's own ego triggers every vetoed rule at once"]
TONES = ["funny and fast", "heartwarming", "tense, then a huge relief", "bittersweet, ending hopeful", "wholesome chaos"]
NAMES_A = ["Leo", "Maya", "Ravi", "Finn", "Aiko", "Omar", "Ivy", "Sam", "Nia", "Kai"]
NAMES_HI_A = ["आरव", "रोहन", "कबीर", "अर्जुन", "विहान", "ईशान", "नील", "अयान"]
NAMES_HI_B = ["मीरा", "सिया", "आन्या", "तारा", "रिया", "जिया", "नैना", "कियारा"]
LANGUAGE = os.environ.get("LANGUAGE", "en").strip().lower()
HINDI_RULES = """
LANGUAGE: Write ALL spoken text (every beat "text"), the title and the description in natural, simple, everyday HINDI in Devanagari script (no English letters, no transliteration), like a lively storyteller talking to friends. Short punchy lines (5-10 words). Use Hindi names. The cold open should be like "इस दुनिया में, ..." (In this world, ...). Keep ALL JSON keys and enum values (set, cam, mood, kind, voice, music...) in English exactly as specified. Hashtags may stay in English (#shorts #hindistory).
"""

HINDI_RULES_2D = """
LANGUAGE: Write ALL spoken text, title, description, banner texts, ledger rows, quiz options and the cta in natural, simple, everyday HINDI in Devanagari script (no English letters; write amounts like ₹500), like a lively desi storyteller. Golu speaks in first person ("मैं"). Short punchy lines (4-10 words). Use Hindi names (शर्मा जी, गुप्ता आंटी, पिंकी). Example cta: "कमेंट करो!". Keep ALL JSON keys and enum values (set, cam, mood, kind, voice, music, pose, e...) in English exactly as specified. Hashtags may stay in English (#shorts #hindistory).
"""
NAMES_B = ["Mira", "Theo", "Zoe", "Kofi", "Luna", "Arjun", "Pip", "Nora", "Diego", "Sana"]


SETS2 = ["shop", "street", "home", "class", "park", "temple", "rooftop", "office", "village", "market"]
CAMS2 = {"wide", "two", "twoB", "medA", "medB", "cuA", "cuB", "pushA", "pushB"}
KINDS2 = {"rain", "hearts", "stars", "sparkles", "notes", "bubbles", "coins", "leaves", "snow", "confetti", "rainbow", "anger", "question", "exclaim", "marbles"}
PROPS2 = {"cake", "book", "phone", "ball", "gift", "trophy", "laddoo", "pizza", "paper", "bat", "kite", "balloon", "dog", "cat", "chest", "money", "umbrella", "camera", "samosa", "tea", "key", "bell", "cow", "flower"}
POSES2 = {"idle", "talk", "point", "up", "shrug", "palm", "hold", "wave", "think", "cover", "cross", "hips", "wipe"}
EXPR2 = {"neutral", "smile", "happy", "sad", "worry", "nervous", "shock", "angry", "determined", "smug", "deadpan", "soft", "wink", "love", "think"}
HAIR2 = {"short", "long", "bun", "cap", "turban", "tuft", "curly", "white", "bald", "copcap"}
OUTFIT2 = {"shirt", "kurta", "saree", "tshirt", "uniform", "suit", "dress"}
GENRES2 = ["a fake-note scam at the dukaan", "a wedding-day disaster", "an exam-night panic", "a cricket match gone wrong", "a nosy-neighbour mystery",
           "a festival (Diwali/Holi) chaos", "a viral-video mix-up", "a scooter that will not start", "a lost-phone hunt", "a family WhatsApp-group fight",
           "a chai-stall rivalry", "a street-dog friendship", "a free-sample customer who cheats", "an electricity-bill shock", "a village fair surprise"]
TWISTS2 = ["the 'thief' was returning something", "Golu caused the problem himself", "the quiet uncle knew the whole time", "the fake turned out to be real",
           "a child solves it in one line", "the rival needs the same help", "everyone had the same excuse", "the loss turns into a bigger win"]
def cards2d():
    r = random.Random()
    return {"genre": r.choice(GENRES2), "twist": r.choice(TWISTS2), "tone": r.choice(TONES), "locations_to_use": r.sample(SETS2, 3),
            "narrator": ("गोलू भैया" if LANGUAGE == "hi" else "Golu Bhaiyaa"), "ending": "ask viewers a quiz question using ui.ledger + ui.quiz + ui.timer, then a final beat with ui.cta"}

def _hex(v): return isinstance(v, str) and len(v) == 7 and v[0] == "#" and all(ch in "0123456789abcdefABCDEF" for ch in v[1:])
def clean_char(d):
    o = {}
    if not isinstance(d, dict): return o
    d = dict(d)
    for k, v in list(d.items()):
        if isinstance(v, str) and len(v) == 4 and v[0] == "#": d[k] = "#" + "".join(ch * 2 for ch in v[1:])
    for k in ("skin", "hc", "top", "bottom", "accent", "capc"):
        if _hex(d.get(k)): o[k] = d[k]
    if d.get("hair") in HAIR2: o["hair"] = d["hair"]
    if d.get("outfit") in OUTFIT2: o["outfit"] = d["outfit"]
    for k in ("glasses", "mustache", "beard", "tilak", "bindi", "fat"):
        if isinstance(d.get(k), bool): o[k] = d[k]
    if o.get("mustache") and "hc" in o: o["mc"] = o["hc"]
    return o

def validate2d(s):
    bs = s["beats"]; ch = s.get("characters") if isinstance(s.get("characters"), dict) else {}
    s["characters"] = {"A": {"style": "golu"}, "B": clean_char(ch.get("B")), "C": clean_char(ch.get("C"))}
    assert 3 <= len(bs) <= 40, "bad beat count %d" % len(bs)
    for b in bs:
        assert isinstance(b.get("text"), str) and b["text"].strip() and len(b["text"]) < 160
        b["voice"] = b.get("voice", "n") if b.get("voice", "n") in ("n", "m", "t") else "n"
        b["set"] = b.get("set", "park") if b.get("set", "park") in SETS2 else "park"
        b["cam"] = b.get("cam", "wide") if b.get("cam", "wide") in CAMS2 else "wide"
        if b.get("mood") not in MOODS: b.pop("mood", None)
        if b["voice"] != "n" or b.get("speak") in ("B", "C"): b["B"] = b.get("B") or True
        if b.get("speak") not in ("A", "B", "C"): b.pop("speak", None)
        if b.get("speak") == "C": b["C"] = b.get("C") or True
        for k in ("A", "B", "C"):
            v = b.get(k)
            if isinstance(v, dict):
                if v.get("pose") not in POSES2: v.pop("pose", None)
                if v.get("e") not in EXPR2: v.pop("e", None)
            elif v is not None and v is not True: b.pop(k)
        tl = []
        for t in ([b["tell"]] if isinstance(b.get("tell"), dict) else (b.get("tell") or [])):
            if isinstance(t, dict) and t.get("kind") in KINDS2:
                if t.get("who") not in ("A", "B", "C"): t["who"] = "A"
                if t["who"] == "B": b["B"] = b.get("B") or True
                tl.append(t)
        if tl: b["tell"] = tl
        else: b.pop("tell", None)
        if b.get("prop") and (not isinstance(b["prop"], dict) or b["prop"].get("kind") not in PROPS2): b.pop("prop", None)
        if "icon" in b and (not isinstance(b["icon"], str) or not b["icon"] or len(b["icon"]) > 8): b.pop("icon", None)
        if "banner" in b: b["banner"] = str(b["banner"])[:40]
        if b.get("ambient") not in ("snow", "leaves", "sparkles", "bubbles"): b.pop("ambient", None)
        u = b.get("ui")
        if isinstance(u, dict):
            nu = {}
            lg = u.get("ledger")
            if isinstance(lg, dict) and isinstance(lg.get("rows"), list):
                rows = [[str(r[0])[:22], str(r[1])[:10]] for r in lg["rows"] if isinstance(r, (list, tuple)) and len(r) >= 2][:6]
                if rows: nu["ledger"] = {"title": str(lg.get("title", "HISAAB"))[:24], "rows": rows}
            if isinstance(u.get("quiz"), list) and len(u["quiz"]) >= 2: nu["quiz"] = [str(x)[:14] for x in u["quiz"]][:4]
            if isinstance(u.get("timer"), (int, float)) and 3 <= u["timer"] <= 30: nu["timer"] = int(u["timer"])
            if isinstance(u.get("cta"), str) and u["cta"].strip(): nu["cta"] = u["cta"][:20]
            if nu: b["ui"] = nu
            else: b.pop("ui")
        elif "ui" in b: b.pop("ui")
    if len({b["set"] for b in bs}) < 2:
        other = [x for x in SETS2 if x != bs[0]["set"]][0]
        for i, b in enumerate(bs):
            if i >= len(bs) // 2: b["set"] = other
    order = ["wide", "two", "medA", "twoB", "medB", "pushA"]
    for i in range(1, len(bs)):
        if bs[i]["cam"] == bs[i - 1]["cam"]: bs[i]["cam"] = order[i % len(order)] if order[i % len(order)] != bs[i - 1]["cam"] else "two"
    # at most 2 close-ups
    cu = 0
    for b in bs:
        if b["cam"] in ("cuA", "cuB"):
            cu += 1
            if cu > 2: b["cam"] = "medA" if b["cam"] == "cuA" else "medB"
    return s

def cards(used):
    if STYLE == "2d": return cards2d()
    r = random.Random(); rule, kind = r.choice(RULES)
    sets = r.sample(SETS, 3)
    c = {"genre": r.choice(GENRES), "world_rule": rule, "suggested_effect_kind": kind, "locations_to_use": sets,
         "twist": r.choice(TWISTS), "tone": r.choice(TONES),
         "narrator_name": r.choice(NAMES_HI_A if LANGUAGE == "hi" else NAMES_A),
         "second_character_name": r.choice(NAMES_HI_B if LANGUAGE == "hi" else NAMES_B)}
    return c

def validate(s):
    if STYLE == "2d": return validate2d(s)
    bs = s["beats"]
    ch = s.setdefault("characters", {})
    if not isinstance(ch.get("A"), dict): ch["A"] = {"hair": "spiky", "hc": "#22202a", "torso": "#2f6fd8", "legs": "#3a3e4c"}
    ch["A"].pop("style", None)
    assert 15 <= len(bs) <= 65, "bad beat count %d" % len(bs)
    for b in bs:
        assert b["text"].strip() and len(b["text"]) < 150
        b["voice"] = b.get("voice", "n") if b.get("voice", "n") in ("n", "m", "t") else "n"
        b["set"] = b.get("set", "square") if b.get("set", "square") in SETS else "square"
        b["cam"] = b.get("cam", "wide") if b.get("cam", "wide") in CAMS else "wide"
        if b.get("mood") not in MOODS: b.pop("mood", None)
        for t in ([b["tell"]] if isinstance(b.get("tell"), dict) else (b.get("tell") or [])):
            if t.get("kind") not in KINDS: t["kind"] = "rain"
        if b.get("prop") and (not isinstance(b["prop"], dict) or b["prop"].get("kind") not in PROPS): b.pop("prop", None)
        if "icon" in b and (not isinstance(b["icon"], str) or not b["icon"] or len(b["icon"]) > 8): b.pop("icon", None)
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
    "ACT 1 OF 3 (Beats 1-14). Output the FULL JSON object (title, description, tags, characters, beats) with 12-15 beats: cold-open 'In this town/world...' rule hook, 2-3 town examples + 1 dark precedent, and the narrator's personal handicap/crisis. Do NOT end the story. Animate movement ('to') and crowd reactions ('xe').",
    "ACT 2 OF 3 (Beats 15-28). Output JSON {\"beats\":[...]} with 12-15 NEW beats: ticking clock, antagonist/danger closing in, rising stakes, and the darkest moment before the climax. Continue seamlessly without repeating earlier beats. Keep varying set, mood, cam, poses, and sfx.",
    "ACT 3 OF 3 (Beats 29-42). Output JSON {\"beats\":[...]} with 12-16 NEW beats: tense countdown climax (with shake/flash), the clever loophole or emotional sacrifice twist that re-frames Beat 1, and a razor-sharp final line. END the story.",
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
                assert len(new) >= 10, "act %d had only %d beats, need 12-16" % (i + 1, len(new))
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

MAXW = (440 if STYLE == "3d" else 135) if LANGUAGE != "hi" else (380 if STYLE == "3d" else 125)

def write_short(call, model, base, c):
    if STYLE == "3d":
        plan = make_plan(call, model, base, c)
        out = write_acts(call, model, base, plan)
        w = words(out)
        if w > MAXW:
            print("  warning: word count", w, "exceeded", MAXW)
        return out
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
        "\n\nDO NOT repeat these earlier titles or plots:\n" + json.dumps(used[-40:]) + "\n\nOutput only JSON." + ((HINDI_RULES_2D if STYLE == "2d" else HINDI_RULES) if LANGUAGE == "hi" else "")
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
    for prov, model, key in cands:
        try:
            print("trying", prov, model, "key #%d" % ((GROQ_KEYS if prov == "groq" else GEM_KEYS).index(key) + 1))
            _c = groq_call if prov == "groq" else gem_call
            call = lambda m, p, _c=_c, key=key: _c(m, p, key)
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
