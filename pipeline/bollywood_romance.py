"""Bollywood romance/comedy fan-edit style (bollywood_romance).

Style inspiration: Instagram @whynotdeep (inspected 2026-12-19) --
no narration, iconic dialogue moment with original audio up front,
then a warm-graded couple/film montage under a soft romantic song,
small lowercase emotional text + watermark, short one-line caption
with emoji. Original edits only: clips come from official trailers /
scenes / songs at render time; no copied videos or captions.

This module is deliberately dependency-free (stdlib only) so pool
validation, topic/caption generation and title matching are unit
testable without ffmpeg/yt-dlp. Rendering lives in edit_styles.py.
"""
import json
import random
import re
import unicodedata
from pathlib import Path

POOL_PATH = Path(__file__).with_name("bollywood_pool.json")
WATERMARK = "@joshi____bharat"
DURATION = 28          # seconds, inside the 15-35s reference range
DIALOGUE_SECONDS = 5.0  # original-audio dialogue hook at the start

_REQUIRED = ("film", "couple", "dialogue_search", "dialogue_caption",
             "hook_lines", "caption_lines", "hashtags")


def _tokens(text):
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", text.lower())


def validate_pool(data):
    """Return (films, errors). Bad entries are dropped, never fatal."""
    films, errors = [], []
    raw = (data or {}).get("films")
    if not isinstance(raw, list) or not raw:
        return [], ["pool has no films list"]
    seen = set()
    for i, entry in enumerate(raw):
        if not isinstance(entry, dict):
            errors.append(f"films[{i}] not an object")
            continue
        missing = [k for k in _REQUIRED if not entry.get(k)]
        if missing:
            errors.append(f"films[{i}] missing {missing}")
            continue
        if not all(isinstance(entry[k], list) and entry[k]
                   for k in ("hook_lines", "caption_lines", "hashtags")):
            errors.append(f"films[{i}] hook/caption/hashtag lists empty")
            continue
        key = " ".join(_tokens(entry["film"]))
        if key in seen:
            errors.append(f"films[{i}] duplicate film {entry['film']!r}")
            continue
        seen.add(key)
        films.append(entry)
    return films, errors


def load_pool(path=None):
    """Validated film entries; [] on any problem (caller falls back)."""
    try:
        data = json.loads(Path(path or POOL_PATH).read_text("utf-8"))
    except Exception as e:
        print(f"[bollywood] pool unreadable ({e})")
        return []
    films, errors = validate_pool(data)
    for err in errors:
        print(f"[bollywood] pool: {err}")
    return films


def film_queries(entry):
    """Montage searches: trailer/song/scene, always naming the film."""
    film = entry["film"]
    couple = entry.get("couple", "")
    return [f"{film} official trailer",
            f"{film} {couple} song scene official",
            f"{film} romantic scene official clip"]


def title_matches_film(entry, title):
    """True only if the candidate title really names this film.

    Every significant film-title token must appear (so a generic
    'romantic scene' upload or another film's trailer is rejected);
    a year in the title, when present and different, also rejects
    same-name remakes/other films.
    """
    film_tokens = [t for t in _tokens(entry["film"]) if len(t) > 1]
    if not film_tokens:
        return False
    title_tokens = _tokens(title)
    if not all(t in title_tokens for t in film_tokens):
        return False
    years = [t for t in title_tokens
             if len(t) == 4 and t.isdigit() and 1950 <= int(t) <= 2035]
    year = entry.get("year")
    if years and year and str(year) not in years:
        return False
    return True


def make_caption(entry, rng=None):
    """Short whynotdeep-style caption: one line + emoji, few hashtags."""
    rng = rng or random.Random()
    line = rng.choice(entry["caption_lines"]).strip()
    tags = []
    for tag in entry["hashtags"]:
        tag = re.sub(r"[^A-Za-z0-9_]", "", str(tag))
        if tag and tag.lower() not in [t.lower() for t in tags]:
            tags.append(tag)
    return line + ("\n" + " ".join("#" + t for t in tags[:5]) if tags else "")


def pick_entry(topic_override="", rng=None, pool=None):
    """Daily/random film; topic override matches film/couple/actor."""
    rng = rng or random.Random()
    films = load_pool() if pool is None else pool
    if not films:
        return None
    override = " ".join(_tokens(topic_override))
    if override:
        for entry in films:
            hay = " ".join(_tokens(
                entry["film"] + " " + entry.get("couple", "") + " "
                + " ".join(entry.get("actors", []))))
            if override in hay or " ".join(_tokens(entry["film"])) in override:
                return entry
        # Unknown film override: build an ad-hoc entry so Bharat can
        # force any film by name; generic hook/caption templates apply.
        name = topic_override.strip().title()
        return {"film": name, "year": None, "couple": name, "actors": [],
                "dialogue_search": f"{name} dialogue scene official",
                "dialogue_caption": "",
                "hook_lines": ["some stories stay with you >>>"],
                "caption_lines": [f"{name.lower()} core 🫠🤍"],
                "hashtags": [re.sub(r"[^A-Za-z0-9]", "", name).lower(),
                             "bollywood", "romance", "edit"]}
    return rng.choice(films)


def topic_for(entry, rng=None):
    """edit_styles topic dict for one pool entry."""
    rng = rng or random.Random()
    caption = make_caption(entry, rng)
    hook = rng.choice(entry["hook_lines"]).strip().lower()
    return {
        "style": "bollywood_romance",
        "film": entry["film"],
        "couple": entry.get("couple", ""),
        "title": f"{entry['film']} | {entry.get('couple', '')} edit"[:95],
        "queries": film_queries(entry),
        "dialogue_query": entry["dialogue_search"],
        "dialogue_caption": entry.get("dialogue_caption", ""),
        "hook_line": hook,
        "caption": caption,
        "duration": DURATION,
        "dialogue_seconds": DIALOGUE_SECONDS,
        "description": caption + "\nClips: official trailers/scenes/songs, "
                                 "short segments for fan-edit commentary.",
        "tags": list(dict.fromkeys(
            [t for t in entry["hashtags"]] + ["bollywood", "edit"]))[:8],
        "entry": entry,
    }


def overlay_lines(topic):
    """(dialogue_caption, hook_line) small lowercase overlay texts."""
    dialogue = (topic.get("dialogue_caption") or "").strip().lower()
    hook = (topic.get("hook_line") or "").strip().lower()
    return dialogue, hook


def dialogue_window(total, dialogue_seconds=DIALOGUE_SECONDS,
                    has_dialogue_clip=True):
    """Seconds of original dialogue audio at the start (0 if none)."""
    if not has_dialogue_clip:
        return 0.0
    return round(max(0.0, min(float(dialogue_seconds), float(total) * 0.35)), 2)
