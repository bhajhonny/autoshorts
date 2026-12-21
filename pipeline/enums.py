"""Central sanitiser for every LLM / script-JSON enum in autoshorts.

Why: run #84 crashed with ``KeyError: 'storm_h'`` in ``engine/story.py``
(``amb_level[b["amb"]]``) because the LLM invented an ambience value the
prompt never listed and ``write_story.validate()`` never checked ``amb``
(or ``music``/``sfx``) at all.  LLMs invent enum values; that must degrade
to a sensible default, never crash a render.

Rules for every helper here:
  * normalise case / surrounding whitespace / ``-`` and spaces to ``_``;
  * map obvious aliases (``storm_h`` -> ``storm``, ``heavy_rain`` ->
    ``rain_h``, ``close_up_a`` -> ``cuA`` ...);
  * unknown / non-string / missing values return the default.
No helper ever raises on bad input.

The JS mirror is ``engine/enums.js`` -- keep the two in sync.
"""

import re

__all__ = [
    "norm_key", "norm_enum",
    "AMB", "MUSIC", "SFX", "VOICE", "MOOD", "SET3", "SET2", "CAM3", "CAM2",
    "POSE3", "POSE2", "EXPR", "TELL_KIND", "PROP_KIND", "AMBIENT", "WHO",
    "SPEAK", "WHERE", "HAIR3", "HAIR2", "OUTFIT2", "CHAR_STYLE", "LANG",
    "STYLE", "EDIT_STYLE", "EDIT_MUSIC", "HANUMAN_BEAT",
    "norm_amb", "norm_music", "norm_sfx", "norm_sfx_list", "norm_voice",
    "norm_mood", "norm_set", "norm_cam", "norm_pose", "norm_expr",
    "norm_tell_kind", "norm_prop_kind", "norm_ambient", "norm_who",
    "norm_speak", "norm_where", "norm_hair", "norm_outfit",
    "norm_char_style", "norm_lang", "norm_style", "norm_edit_style",
    "norm_edit_music", "sanitize_beat", "sanitize_characters",
]


def norm_key(value):
    """' Storm-H ' -> 'storm_h'; non-strings -> ''."""
    if not isinstance(value, str):
        return ""
    return re.sub(r"[\s\-]+", "_", value.strip().lower()).strip("_")


def _table(canonical, aliases):
    t = {norm_key(c): c for c in canonical}
    for alias, target in (aliases or {}).items():
        t[norm_key(alias)] = target
    return t


def norm_enum(value, canonical, default, aliases=None):
    return _table(canonical, aliases).get(norm_key(value), default)


# ------------------------------------------------------------------ audio
AMB = ("none", "rain_l", "rain_h", "storm")
_AMB_ALIASES = {
    "storm_h": "storm", "storm_heavy": "storm", "heavy_storm": "storm",
    "thunderstorm": "storm", "stormy": "storm", "storm_l": "storm",
    "rain_light": "rain_l", "light_rain": "rain_l", "drizzle": "rain_l",
    "rain": "rain_l", "rainy": "rain_l", "shower": "rain_l",
    "rain_heavy": "rain_h", "heavy_rain": "rain_h", "downpour": "rain_h",
    "pouring": "rain_h", "rain_m": "rain_h", "medium_rain": "rain_h",
    "silent": "none", "silence": "none", "quiet": "none", "off": "none",
    "no_rain": "none", "dry": "none", "ambience": "none", "ambient": "none",
}

MUSIC = ("sunny", "quirky", "lull", "tense", "rainy", "warm", "epic",
         "hold", "none")
_MUSIC_ALIASES = {
    "happy": "sunny", "cheerful": "sunny", "bright": "sunny",
    "upbeat": "sunny", "day": "sunny",
    "funny": "quirky", "comedy": "quirky", "playful": "quirky",
    "silly": "quirky", "whimsical": "quirky",
    "sad": "lull", "soft": "lull", "calm": "lull", "sleepy": "lull",
    "gentle": "lull", "melancholy": "lull", "lullaby": "lull",
    "suspense": "tense", "scary": "tense", "dark": "tense",
    "horror": "tense", "anxious": "tense", "tension": "tense",
    "rain": "rainy", "storm": "rainy", "gloomy": "rainy",
    "romantic": "warm", "love": "warm", "emotional": "warm",
    "heartwarming": "warm", "cozy": "warm", "hopeful": "warm",
    "heroic": "epic", "dramatic": "epic", "climax": "epic",
    "intense": "epic", "grand": "epic", "triumphant": "epic",
    "pause": "hold", "held": "hold", "drone": "hold",
    "silent": "none", "silence": "none", "off": "none", "no_music": "none",
}

SFX = ("drop", "cloudpop", "umb_open", "umb_close", "chime", "whoosh",
       "scratch", "heartbeat", "thunder", "boom", "riser")
_SFX_ALIASES = {
    "water_drop": "drop", "rain_drop": "drop", "drip": "drop",
    "pop": "cloudpop", "cloud_pop": "cloudpop", "puff": "cloudpop",
    "umbrella_open": "umb_open", "open_umbrella": "umb_open",
    "umbrella": "umb_open", "umb": "umb_open",
    "umbrella_close": "umb_close", "close_umbrella": "umb_close",
    "umbclose": "umb_close",
    "bell": "chime", "ding": "chime", "sparkle": "chime",
    "twinkle": "chime", "magic": "chime",
    "swoosh": "whoosh", "swish": "whoosh", "wind": "whoosh",
    "record_scratch": "scratch", "screech": "scratch",
    "heart_beat": "heartbeat", "heart": "heartbeat", "pulse": "heartbeat",
    "lightning": "thunder", "thunderclap": "thunder", "storm": "thunder",
    "explosion": "boom", "bang": "boom", "crash": "boom", "impact": "boom",
    "rise": "riser", "buildup": "riser", "build_up": "riser",
    "swell": "riser",
}

VOICE = ("n", "m", "t")
_VOICE_ALIASES = {
    "narrator": "n", "male": "n", "man": "n", "hero": "n", "golu": "n",
    "a": "n", "kai": "n", "boy": "n",
    "female": "m", "woman": "m", "mom": "m", "mother": "m", "b": "m",
    "girl": "m", "wife": "m", "aunty": "m", "auntie": "m",
    "teacher": "t", "second": "t", "c": "t", "other": "t",
}

# ------------------------------------------------------------------ visual
MOOD = ("day", "dusk", "night", "rainnight", "storm", "stormdusk", "class")
_MOOD_ALIASES = {
    "daytime": "day", "morning": "day", "afternoon": "day", "sunny": "day",
    "evening": "dusk", "sunset": "dusk", "golden_hour": "dusk",
    "twilight": "dusk",
    "midnight": "night", "dark": "night", "nighttime": "night",
    "rain_night": "rainnight", "rainy_night": "rainnight",
    "rain": "rainnight", "rainy": "rainnight",
    "stormy": "storm", "thunderstorm": "storm", "storm_h": "storm",
    "storm_dusk": "stormdusk", "storm_evening": "stormdusk",
    "classroom": "class", "indoor": "class", "indoors": "class",
    "school": "class",
}

SET3 = ("square", "class", "bed", "street", "tower", "forest", "rooftop",
        "beach")
_SET3_ALIASES = {
    "plaza": "square", "town_square": "square", "town": "square",
    "market": "square", "park": "forest", "garden": "forest",
    "classroom": "class", "school": "class", "office": "class",
    "bedroom": "bed", "home": "bed", "house": "bed", "room": "bed",
    "shop": "square", "temple": "square", "village": "square",
    "road": "street", "alley": "street", "lane": "street",
    "clock_tower": "tower", "castle": "tower",
    "woods": "forest", "jungle": "forest",
    "roof": "rooftop", "terrace": "rooftop",
    "sea": "beach", "ocean": "beach", "shore": "beach", "lake": "beach",
}

SET2 = ("shop", "street", "home", "class", "park", "temple", "rooftop",
        "office", "village", "market")
_SET2_ALIASES = {
    "store": "shop", "dukaan": "shop", "stall": "shop", "square": "market",
    "road": "street", "alley": "street", "lane": "street",
    "house": "home", "bedroom": "home", "room": "home", "bed": "home",
    "classroom": "class", "school": "class",
    "garden": "park", "forest": "park", "beach": "park",
    "mandir": "temple", "tower": "temple",
    "roof": "rooftop", "terrace": "rooftop",
    "workplace": "office",
    "gaon": "village",
    "bazaar": "market", "bazar": "market",
}

CAM3 = ("wide", "high", "side", "cuA", "cuB", "pushA", "pushB", "medA",
        "medB", "lowA", "lowB", "sideA", "sideB", "up", "two", "twoB")
CAM2 = ("wide", "two", "twoB", "medA", "medB", "cuA", "cuB", "pushA",
        "pushB", "side", "sideA", "sideB", "lowA", "lowB", "high", "up")
_CAM_ALIASES = {
    "establishing": "wide", "long": "wide", "full": "wide", "ws": "wide",
    "overhead": "high", "top": "high", "aerial": "high", "bird": "high",
    "profile": "side",
    "closeup_a": "cuA", "close_up_a": "cuA", "cu_a": "cuA",
    "closeup": "cuA", "close_up": "cuA", "cu": "cuA",
    "closeup_b": "cuB", "close_up_b": "cuB", "cu_b": "cuB",
    "push_a": "pushA", "push_in_a": "pushA", "push": "pushA",
    "push_b": "pushB", "push_in_b": "pushB",
    "medium_a": "medA", "med_a": "medA", "medium": "medA", "ms": "medA",
    "medium_b": "medB", "med_b": "medB",
    "low_a": "lowA", "low_angle_a": "lowA", "low": "lowA",
    "low_b": "lowB", "low_angle_b": "lowB",
    "side_a": "sideA", "side_b": "sideB",
    "two_shot": "two", "twoshot": "two", "two_b": "twoB",
    "low_angle": "lowA", "worm": "up", "looking_up": "up",
}

POSE3 = ("idle", "talk", "walk", "sit", "shrug", "point", "up", "cover",
         "cross", "wipe", "wave", "hold", "palm", "think", "run", "lie",
         "bedsit", "sit_talk", "arms_out")
POSE2 = ("idle", "talk", "point", "up", "shrug", "palm", "hold", "wave",
         "think", "cover", "cross", "hips", "wipe", "walk", "run", "sit")
_POSE_ALIASES = {
    "standing": "idle", "stand": "idle", "neutral": "idle",
    "speaking": "talk", "talking": "talk",
    "walking": "walk", "running": "run", "sitting": "sit", "seated": "sit",
    "pointing": "point", "arms_up": "up", "celebrate": "up",
    "cheer": "up", "raise_hands": "up", "hands_up": "up",
    "cover_face": "cover", "face_cover": "cover", "hide": "cover",
    "crossed_arms": "cross", "arms_crossed": "cross", "folded": "cross",
    "waving": "wave", "thinking": "think", "holding": "hold",
    "facepalm": "palm", "stop": "palm", "beg": "palm",
    "hands_on_hips": "hips", "hip": "hips", "akimbo": "hips",
    "lying": "lie", "sleep": "lie", "sleeping": "lie",
    "armsout": "arms_out", "spread": "arms_out", "jump": "up",
    "dance": "wave", "bow": "shrug", "clap": "wave", "cry": "wipe",
    "laugh": "talk", "shout": "point", "hug": "arms_out",
}

EXPR = ("neutral", "smile", "happy", "sad", "worry", "nervous", "shock",
        "angry", "determined", "smug", "deadpan", "soft", "wink", "love",
        "think", "grin", "stiff", "stare")
_EXPR_ALIASES = {
    "joyful": "happy", "joy": "happy", "happiness": "happy",
    "excited": "happy", "laugh": "happy", "laughing": "happy",
    "smiling": "smile", "pleased": "smile",
    "crying": "sad", "cry": "sad", "unhappy": "sad", "depressed": "sad",
    "worried": "worry", "anxious": "nervous", "anxiety": "nervous",
    "fear": "worry", "scared": "worry", "afraid": "worry",
    "shocked": "shock", "surprised": "shock", "surprise": "shock",
    "amazed": "shock", "stunned": "shock",
    "anger": "angry", "mad": "angry", "furious": "angry",
    "confident": "determined", "brave": "determined",
    "proud": "smug", "sly": "smug",
    "blank": "deadpan", "bored": "deadpan", "serious": "deadpan",
    "calm": "soft", "gentle": "soft", "kind": "soft",
    "winking": "wink", "in_love": "love", "hearts": "love",
    "thinking": "think", "confused": "think", "curious": "think",
    "grinning": "grin", "staring": "stare", "tense": "stiff",
}

TELL_KIND = ("rain", "rainbow", "hearts", "stars", "notes", "bubbles",
             "coins", "marbles", "sparkles", "leaves", "snow", "confetti",
             "anger", "question", "exclaim")
_TELL_ALIASES = {
    "heart": "hearts", "love": "hearts", "star": "stars",
    "music": "notes", "music_notes": "notes", "note": "notes",
    "bubble": "bubbles", "coin": "coins", "money": "coins",
    "marble": "marbles", "sparkle": "sparkles", "glitter": "sparkles",
    "leaf": "leaves", "petals": "leaves", "snowfall": "snow",
    "angry": "anger", "steam": "anger",
    "question_mark": "question", "exclamation": "exclaim",
    "exclamation_mark": "exclaim", "cloud": "rain", "storm": "rain",
    "celebration": "confetti", "party": "confetti",
}

PROP_KIND = ("cake", "book", "phone", "ball", "gift", "trophy", "laddoo",
             "pizza", "paper", "bat", "kite", "balloon", "dog", "cat",
             "chest", "money", "umbrella", "camera", "samosa", "tea",
             "key", "bell", "cow", "flower")
_PROP_ALIASES = {
    "mobile": "phone", "smartphone": "phone", "cellphone": "phone",
    "football": "ball", "soccer": "ball", "cricket_ball": "ball",
    "present": "gift", "cup": "trophy", "medal": "trophy",
    "laddu": "laddoo", "ladoo": "laddoo", "sweet": "laddoo",
    "note": "paper", "letter": "paper", "document": "paper",
    "cricket_bat": "bat", "cash": "money", "rupees": "money",
    "coin": "money", "coins": "money", "wallet": "money",
    "chai": "tea", "cup_of_tea": "tea",
    "puppy": "dog", "kitten": "cat", "box": "chest",
    "birthday_cake": "cake", "rose": "flower", "flowers": "flower",
}

AMBIENT = ("snow", "leaves", "sparkles", "bubbles")
_AMBIENT_ALIASES = {
    "snowfall": "snow", "leaf": "leaves", "petals": "leaves",
    "sparkle": "sparkles", "glitter": "sparkles", "bubble": "bubbles",
    "stars": "sparkles", "rain": "bubbles", "confetti": "sparkles",
    "hearts": "sparkles", "notes": "sparkles",
}

WHO = ("A", "B", "C", "extras", "all", "scene", "students")
_WHO_ALIASES = {
    "a": "A", "kai": "A", "hero": "A", "narrator": "A", "golu": "A",
    "b": "B", "mom": "B", "mother": "B", "friend": "B",
    "c": "C", "teacher": "C",
    "crowd": "extras", "extra": "extras", "townspeople": "extras",
    "everyone": "all", "both": "all",
}
SPEAK = ("A", "B", "C")
WHERE = ("hand", "ground")
_WHERE_ALIASES = {"held": "hand", "holding": "hand", "floor": "ground",
                  "down": "ground"}

HAIR3 = ("spiky", "cap", "ponytail", "long", "bun", "tuft")
HAIR2 = ("short", "long", "bun", "cap", "turban", "tuft", "curly", "white",
         "bald", "copcap", "quiff", "baldside")
_HAIR_ALIASES = {
    "spikes": "spiky", "mohawk": "spiky", "hat": "cap",
    "pony_tail": "ponytail", "pigtail": "ponytail", "braid": "long",
    "straight": "long", "wavy": "long", "topknot": "bun",
    "pagdi": "turban", "police_cap": "copcap", "cop_cap": "copcap",
    "grey": "white", "gray": "white", "old": "white",
    "no_hair": "bald", "shaved": "bald", "afro": "curly",
    "curls": "curly", "crew": "short", "buzz": "short",
}
OUTFIT2 = ("shirt", "kurta", "saree", "tshirt", "uniform", "suit", "dress")
_OUTFIT_ALIASES = {
    "t_shirt": "tshirt", "tee": "tshirt", "sari": "saree",
    "school_uniform": "uniform", "blazer": "suit", "coat": "suit",
    "gown": "dress", "frock": "dress", "kurti": "kurta",
    "pajama": "kurta", "pyjama": "kurta", "vest": "shirt",
}
CHAR_STYLE = ("golu",)
LANG = ("en", "hi")
_LANG_ALIASES = {"english": "en", "hindi": "hi", "hinglish": "hi",
                 "devanagari": "hi"}
STYLE = ("3d", "2d")
_STYLE_ALIASES = {"3_d": "3d", "three_d": "3d", "roblox": "3d",
                  "2_d": "2d", "two_d": "2d", "flat": "2d", "cartoon": "2d",
                  "golu": "2d"}
EDIT_STYLE = ("marvel_beatsync", "anime_ranking", "positive_villain",
              "bollywood_romance", "hindi_meme_cartoon", "taarak_mehta",
              "anime_fight_vs", "random")
_EDIT_STYLE_ALIASES = {
    "marvel": "marvel_beatsync", "beatsync": "marvel_beatsync",
    "anime": "anime_ranking", "ranking": "anime_ranking",
    "one_piece": "anime_ranking", "villain": "positive_villain",
    "positive": "positive_villain", "bollywood": "bollywood_romance",
    "romance": "bollywood_romance", "romantic": "bollywood_romance",
    "whynotdeep": "bollywood_romance", "deep": "bollywood_romance",
    "meme": "hindi_meme_cartoon", "meme_cartoon": "hindi_meme_cartoon",
    "hindi_meme": "hindi_meme_cartoon", "wag_guy": "hindi_meme_cartoon",
    "wagguy": "hindi_meme_cartoon", "cartoon_meme": "hindi_meme_cartoon",
    "taarak": "taarak_mehta", "tmkoc": "taarak_mehta",
    "jethalal": "taarak_mehta", "gokuldham": "taarak_mehta",
    "society_comedy": "taarak_mehta",
    "anime_fight": "anime_fight_vs", "fight_vs": "anime_fight_vs",
    "versus": "anime_fight_vs", "vs": "anime_fight_vs",
    "sorcerer_vs_ninja": "anime_fight_vs",
    "any": "random", "": "random",
}
EDIT_MUSIC = ("trending", "synth", "off")
_EDIT_MUSIC_ALIASES = {"trend": "trending", "popular": "trending",
                       "synthesised": "synth", "synthesized": "synth",
                       "none": "off", "silent": "off", "no_music": "off"}
HANUMAN_BEAT = ("hook", "story", "turn", "lesson", "closing")
_HANUMAN_BEAT_ALIASES = {"intro": "hook", "opening": "hook",
                         "middle": "story", "twist": "turn",
                         "moral": "lesson", "end": "closing",
                         "ending": "closing", "climax": "turn"}


# ------------------------------------------------------------------ helpers
def norm_amb(v, default="none"):
    return norm_enum(v, AMB, default, _AMB_ALIASES)


def norm_music(v, default="sunny"):
    return norm_enum(v, MUSIC, default, _MUSIC_ALIASES)


def norm_sfx(v, default=None):
    """Unknown sfx -> None (drop it) unless a default is given."""
    return norm_enum(v, SFX, default, _SFX_ALIASES)


def norm_sfx_list(v):
    """[[offset, kind], ...] with invented kinds dropped, never raises."""
    out = []
    if not isinstance(v, (list, tuple)):
        return out
    for item in v:
        if isinstance(item, dict):
            off, kind = item.get("at", item.get("offset", 0)), item.get("kind")
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            off, kind = item[0], item[1]
        elif isinstance(item, str):
            off, kind = 0, item
        else:
            continue
        kind = norm_sfx(kind)
        if kind is None:
            continue
        try:
            off = float(off)
        except (TypeError, ValueError):
            off = 0.0
        out.append([max(0.0, off), kind])
    return out


def norm_voice(v, default="n"):
    return norm_enum(v, VOICE, default, _VOICE_ALIASES)


def norm_mood(v, default=None):
    return norm_enum(v, MOOD, default, _MOOD_ALIASES)


def norm_set(v, style="3d", default=None):
    if norm_style(style) == "2d":
        return norm_enum(v, SET2, default or "park", _SET2_ALIASES)
    return norm_enum(v, SET3, default or "square", _SET3_ALIASES)


def norm_cam(v, style="3d", default="wide"):
    cams = CAM2 if norm_style(style) == "2d" else CAM3
    return norm_enum(v, cams, default, _CAM_ALIASES)


def norm_pose(v, style="3d", default=None):
    poses = POSE2 if norm_style(style) == "2d" else POSE3
    return norm_enum(v, poses, default, _POSE_ALIASES)


def norm_expr(v, default=None):
    return norm_enum(v, EXPR, default, _EXPR_ALIASES)


def norm_tell_kind(v, default=None):
    return norm_enum(v, TELL_KIND, default, _TELL_ALIASES)


def norm_prop_kind(v, default=None):
    return norm_enum(v, PROP_KIND, default, _PROP_ALIASES)


def norm_ambient(v, default=None):
    return norm_enum(v, AMBIENT, default, _AMBIENT_ALIASES)


def norm_who(v, default="A"):
    # WHO canonical values are case-sensitive ("A"); norm_key lowercases,
    # and the table keys are lowered too, so this still resolves.
    return norm_enum(v, WHO, default, _WHO_ALIASES)


def norm_speak(v, default=None):
    return norm_enum(v, SPEAK, default, _WHO_ALIASES)


def norm_where(v, default="hand"):
    return norm_enum(v, WHERE, default, _WHERE_ALIASES)


def norm_hair(v, style="3d", default=None):
    hairs = HAIR2 if norm_style(style) == "2d" else HAIR3
    got = norm_enum(v, HAIR3 + HAIR2, None, _HAIR_ALIASES)
    # e.g. 2d-only "turban" in a 3d script (or "spiky" in 2d) -> default
    return got if got in hairs else default


def norm_outfit(v, default=None):
    return norm_enum(v, OUTFIT2, default, _OUTFIT_ALIASES)


def norm_char_style(v, default=None):
    return norm_enum(v, CHAR_STYLE, default, {"golu_bhaiyaa": "golu"})


def norm_lang(v, default="en"):
    return norm_enum(v, LANG, default, _LANG_ALIASES)


def norm_style(v, default="3d"):
    return norm_enum(v, STYLE, default, _STYLE_ALIASES)


def norm_edit_style(v, default="random"):
    if v is None or (isinstance(v, str) and not v.strip()):
        return default
    return norm_enum(v, EDIT_STYLE, default, _EDIT_STYLE_ALIASES)


def norm_edit_music(v, default="trending"):
    return norm_enum(v, EDIT_MUSIC, default, _EDIT_MUSIC_ALIASES)


def norm_hanuman_beat(v, default="story"):
    return norm_enum(v, HANUMAN_BEAT, default, _HANUMAN_BEAT_ALIASES)


# ------------------------------------------------------------------ beats
def sanitize_beat(b, style="3d"):
    """Normalise every enum field of one script beat in place; returns it.

    Optional fields (mood/ambient/fx/xe/speak) are dropped when unknown so
    renderers apply their own defaults; required fields get a default.
    """
    if not isinstance(b, dict):
        return b
    style = norm_style(style)
    b["voice"] = norm_voice(b.get("voice"))
    b["set"] = norm_set(b.get("set"), style)
    b["cam"] = norm_cam(b.get("cam"), style)
    b["amb"] = norm_amb(b.get("amb"))
    b["music"] = norm_music(b.get("music"))
    b["sfx"] = norm_sfx_list(b.get("sfx"))
    mood = norm_mood(b.get("mood"))
    if mood:
        b["mood"] = mood
    else:
        b.pop("mood", None)
    ambient = norm_ambient(b.get("ambient"))
    if ambient:
        b["ambient"] = ambient
    else:
        b.pop("ambient", None)
    speak = norm_speak(b.get("speak"))
    if speak:
        b["speak"] = speak
    else:
        b.pop("speak", None)
    xe = norm_expr(b.get("xe"))
    if xe:
        b["xe"] = xe
    else:
        b.pop("xe", None)
    if isinstance(b.get("fx"), str):
        if norm_key(b["fx"]) == "finale":
            b["fx"] = "finale"
        else:
            b.pop("fx", None)
    for k in ("A", "B", "C"):
        v = b.get(k)
        if isinstance(v, dict):
            pose = norm_pose(v.get("pose"), style)
            if pose:
                v["pose"] = pose
            else:
                v.pop("pose", None)
            e = norm_expr(v.get("e"))
            if e:
                v["e"] = e
            else:
                v.pop("e", None)
    tell = b.get("tell")
    if tell is not None:
        items = [tell] if isinstance(tell, dict) else tell
        kept = []
        if isinstance(items, (list, tuple)):
            for t in items:
                if not isinstance(t, dict):
                    continue
                kind = norm_tell_kind(t.get("kind"), default="rain")
                t["kind"] = kind
                t["who"] = norm_who(t.get("who"))
                kept.append(t)
        if kept:
            b["tell"] = kept
        else:
            b.pop("tell", None)
    prop = b.get("prop")
    if prop is not None:
        if isinstance(prop, dict) and norm_prop_kind(prop.get("kind")):
            prop["kind"] = norm_prop_kind(prop.get("kind"))
            prop["who"] = norm_who(prop.get("who"))
            if prop["who"] not in ("A", "B", "C"):
                prop["who"] = "A"
            prop["where"] = norm_where(prop.get("where"))
        else:
            b.pop("prop", None)
    return b


def sanitize_characters(chars, style="3d"):
    """Normalise hair/outfit/style of a characters dict in place."""
    if not isinstance(chars, dict):
        return chars
    style = norm_style(style)
    for ch in chars.values():
        if not isinstance(ch, dict):
            continue
        hair = norm_hair(ch.get("hair"), style)
        if hair:
            ch["hair"] = hair
        else:
            ch.pop("hair", None)
        outfit = norm_outfit(ch.get("outfit"))
        if outfit:
            ch["outfit"] = outfit
        else:
            ch.pop("outfit", None)
        cstyle = norm_char_style(ch.get("style"))
        if cstyle:
            ch["style"] = cstyle
        else:
            ch.pop("style", None)
    return chars
