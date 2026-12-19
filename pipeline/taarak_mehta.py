"""Taarak Mehta society-comedy edit style (taarak_mehta).

References Bharat shared 2026-12-20 (text/metadata only):
  vRKx1DmdePw - "CHAMPAK DON" attitude edit: dialogue-hook question,
                boss reveal, phonk (Montagem Supersonic) beat, watch-
                till-end punchline.
  U6N8k-femwM - "Jetha ka Dimag!!" jugaad comedy hook.
  u9KOQzPyM1I - official Gokuldham Society neighbours comedy.

Original, non-copyright implementation: NO show clips and NO show
audio are ever downloaded (edit_styles forces Pixabay stock for this
style, even if CLIP_SOURCE=youtube). Dialogue lines are original
Hinglish written for this pipeline, character_label is an archetype
label over generic stock footage, and the caption/description say so.
Format borrowed: 0-2s hook banner, dialogue hook, character label
chip, rotating meme captions (setup -> escalation -> reveal),
punchline card at the end, ~24s, beat-synced cuts.

Dependency-free (stdlib only) so pool/topic/overlay logic is unit
testable without ffmpeg. Rendering lives in edit_styles.py.
"""
import json
import random
import re
import unicodedata
from pathlib import Path

POOL_PATH = Path(__file__).with_name("taarak_pool.json")
DURATION = 24            # seconds, inside the 15-35s Shorts edit range
HOOK_SECONDS = 3.5       # dialogue hook held at the start
DISCLAIMER = ("Original society-comedy edit inspired by TMKOC-style "
              "Shorts. Stock footage (Pixabay), original lines -- no "
              "show clips or audio, actors on screen are not the "
              "show cast.")

_REQUIRED = ("id", "character_label", "hook", "dialogue_hook",
             "meme_captions", "punchline", "stock_queries",
             "caption_lines", "hashtags")
# Queries must stay generic: stock footage must never be searched or
# labelled as if it were the actual show/cast.
_BANNED_QUERY_TOKENS = {"tmkoc", "taarak", "mehta", "jethalal",
                        "champaklal", "gokuldham", "daya", "tapu",
                        "bhide", "popatlal", "sodhi"}


def _tokens(text):
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", text.lower())


def validate_pool(data):
    """Return (scenarios, errors). Bad entries dropped, never fatal."""
    scenarios, errors = [], []
    raw = (data or {}).get("scenarios")
    if not isinstance(raw, list) or not raw:
        return [], ["pool has no scenarios list"]
    seen = set()
    for i, entry in enumerate(raw):
        if not isinstance(entry, dict):
            errors.append(f"scenarios[{i}] not an object")
            continue
        missing = [k for k in _REQUIRED if not entry.get(k)]
        if missing:
            errors.append(f"scenarios[{i}] missing {missing}")
            continue
        if not (isinstance(entry["meme_captions"], list)
                and len(entry["meme_captions"]) >= 3):
            errors.append(f"scenarios[{i}] needs >=3 meme_captions")
            continue
        if not all(isinstance(entry[k], list) and entry[k]
                   for k in ("stock_queries", "caption_lines",
                             "hashtags")):
            errors.append(f"scenarios[{i}] list fields empty")
            continue
        bad = [q for q in entry["stock_queries"]
               if _BANNED_QUERY_TOKENS & set(_tokens(q))]
        if bad:
            errors.append(f"scenarios[{i}] stock query names show/cast: {bad}")
            continue
        key = " ".join(_tokens(entry["id"]))
        if key in seen:
            errors.append(f"scenarios[{i}] duplicate id {entry['id']!r}")
            continue
        seen.add(key)
        scenarios.append(entry)
    return scenarios, errors


def load_pool(path=None):
    """Validated scenarios; [] on any problem (caller falls back)."""
    try:
        data = json.loads(Path(path or POOL_PATH).read_text("utf-8"))
    except Exception as e:
        print(f"[taarak] pool unreadable ({e})")
        return []
    scenarios, errors = validate_pool(data)
    for err in errors:
        print(f"[taarak] pool: {err}")
    return scenarios


def make_caption(entry, rng=None):
    """Short Hinglish caption: one line + few hashtags + disclaimer."""
    rng = rng or random.Random()
    line = rng.choice(entry["caption_lines"]).strip()
    tags = []
    for tag in entry["hashtags"]:
        tag = re.sub(r"[^A-Za-z0-9_]", "", str(tag))
        if tag and tag.lower() not in [t.lower() for t in tags]:
            tags.append(tag)
    caption = line
    if tags:
        caption += "\n" + " ".join("#" + t for t in tags[:5])
    return caption + "\n" + DISCLAIMER


def pick_entry(topic_override="", rng=None, pool=None):
    """Daily/random scenario; override matches id/label/hook words."""
    rng = rng or random.Random()
    scenarios = load_pool() if pool is None else pool
    if not scenarios:
        return None
    override = " ".join(_tokens(topic_override))
    if override:
        for entry in scenarios:
            hay = " ".join(_tokens(
                entry["id"] + " " + entry["character_label"] + " "
                + entry["hook"]))
            if override in hay or any(
                    t in hay.split() for t in override.split()
                    if len(t) > 3):
                return entry
        # Unknown override: never invent a show clip search; fall
        # through to a random original scenario instead.
        print(f"[taarak] override {topic_override!r} matched no "
              "scenario; picking random original scenario")
    return rng.choice(scenarios)


def topic_for(entry, rng=None):
    """edit_styles topic dict for one pool entry."""
    rng = rng or random.Random()
    caption = make_caption(entry, rng)
    return {
        "style": "taarak_mehta",
        "scenario_id": entry["id"],
        "character_label": entry["character_label"],
        "hook": entry["hook"],
        "dialogue_hook": entry["dialogue_hook"],
        "meme_captions": list(entry["meme_captions"]),
        "punchline": entry["punchline"],
        "title": f"{entry['hook']} | Society Comedy Edit"[:95],
        # queries = generic Pixabay stock queries ONLY (no YouTube
        # show-clip search exists for this style).
        "queries": list(entry["stock_queries"]),
        "stock_queries": list(entry["stock_queries"]),
        "caption": caption,
        "duration": DURATION,
        "description": caption,
        "tags": list(dict.fromkeys(
            [str(t) for t in entry["hashtags"]]
            + ["society comedy", "edit"]))[:8],
        "entry": entry,
    }


def overlay_for(topic, seg_start, total):
    """(hook, character_label, meme_caption, is_punchline) at a time.

    Hook banner only in the dialogue-hook window, character label
    throughout, meme captions rotate setup->reveal across the body,
    punchline replaces the caption in the final ~15%.
    """
    total = float(total or DURATION)
    seg_start = float(seg_start or 0)
    hook = topic.get("dialogue_hook", "") if seg_start < HOOK_SECONDS \
        else topic.get("hook", "")
    label = topic.get("character_label", "")
    captions = topic.get("meme_captions") or []
    if seg_start >= total * 0.85:
        return hook, label, topic.get("punchline", ""), True
    if not captions:
        return hook, label, "", False
    # Body window after the hook, split evenly across captions.
    body = max(1.0, total * 0.85 - HOOK_SECONDS)
    idx = int(max(0.0, seg_start - HOOK_SECONDS) / body * len(captions))
    return hook, label, captions[min(idx, len(captions) - 1)], False
