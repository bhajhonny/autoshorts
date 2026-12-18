"""Script & scene-beat generator. The LLM writes story content; character.py adds the locked look."""
import json, logging, re

from . import character as C

log = logging.getLogger("hanuman")

SYSTEM = """You are a devotional storyteller writing short, warm, family-friendly stories about Bal (child) Hanuman in temples and sacred places.
Tone: reverent, joyful, uplifting, simple. Themes: seva (selfless service), devotion to Shri Ram, courage, humility, curiosity, kindness.
Never mock, joke about, or disrespect any deity, faith, or ritual. Do not invent shocking or violent events.
You output ONLY valid JSON, no markdown fences."""

SCHEMA = """{
 "title": "<= 70 chars, curiosity or devotion",
 "hook": "first spoken line, <= 12 words, makes people stop scrolling",
 "description": "2 sentences + 4 hashtags",
 "tags": ["..."],
 "scenes": [{
   "title": "short scene name",
   "beat": "hook | story | turn | lesson | closing",
   "setting": "one of the given locations or a short custom sacred place",
   "narration": "what the narrator says in this scene, 1-2 short sentences",
   "dialogue": [{"speaker": "Hanuman", "line": "very short line"}],
   "action": "what we SEE: Bal Hanuman's concrete visible action in this place (no appearance details - the look is added automatically)",
   "camera": "camera movement e.g. slow push-in, gentle crane up, low-angle hero tilt, tracking side shot",
   "duration": <seconds, integer>,
   "ambience": "sounds and music e.g. temple bells, flowing river, soft flute",
   "mood": "e.g. serene dawn, joyful, awe"
 }]
}"""


def build_prompt(cfg):
    lang = {"hi": "Hindi (Devanagari, simple spoken style)", "en": "English"}.get(str(cfg.lang or "").strip().lower(), "Hindi (Devanagari, simple spoken style)")
    kind = "a short vertical story" if str(cfg.fmt or "").strip().lower() in ("short", "shorts", "reel", "vertical") else "a longer chaptered story"
    return (f"Write {kind} about Bal Hanuman.\nTopic / story: {cfg.topic}\n"
            f"Main spiritual location: {cfg.location} ({C.resolve_location(cfg.location)}). You may use 1-2 other sacred places if the story moves.\n"
            f"Exactly {cfg.scenes} scenes. Each scene is ONE continuous shot of about {cfg.duration} seconds.\n"
            f"Narration language: {lang}. Keep JSON keys in English.\n"
            f"The story needs: a hook in scene 1, one gentle turn, a lesson, and a warm closing blessing.\n"
            f"Return JSON exactly in this shape:\n{SCHEMA}")


def _extract_json(text):
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            raise
        return json.loads(m.group(0))


_BEATS = {"hook": "hook", "intro": "hook", "opening": "hook",
          "story": "story", "middle": "story", "turn": "turn",
          "twist": "turn", "climax": "turn", "lesson": "lesson",
          "moral": "lesson", "closing": "closing", "end": "closing",
          "ending": "closing"}


def _norm_beat(v, default="story"):
    return _BEATS.get(str(v or "").strip().lower().replace("-", "_").replace(" ", "_"), default)


def normalize(raw, cfg):
    scenes = raw.get("scenes") or []
    if not scenes:
        raise ValueError("script has no scenes")
    out = []
    for i, s in enumerate(scenes[: max(cfg.scenes, 1)], 1):
        dur = s.get("duration") or cfg.duration
        try:
            dur = int(dur)
        except (TypeError, ValueError):
            dur = cfg.duration
        scene = {
            "id": i,
            "title": str(s.get("title") or f"Scene {i}")[:80],
            "beat": _norm_beat(s.get("beat"), "hook" if i == 1 else "story"),
            "setting": s.get("setting") or cfg.location,
            "narration": str(s.get("narration") or "").strip(),
            "dialogue": [d for d in (s.get("dialogue") or []) if isinstance(d, dict) and d.get("line")][:3],
            "action": str(s.get("action") or "Bal Hanuman stands in quiet wonder.").strip(),
            "camera": s.get("camera") or "slow push-in",
            "duration": max(3, min(15, dur)),
            "ambience": s.get("ambience") or "soft temple bells, gentle flute",
            "mood": s.get("mood") or "serene and joyful",
        }
        out.append(scene)
    return {"title": str(raw.get("title") or cfg.topic)[:95], "hook": raw.get("hook", ""),
            "description": raw.get("description", ""), "tags": raw.get("tags", []),
            "topic": cfg.topic, "location": cfg.location, "aspect": cfg.aspect, "lang": cfg.lang, "scenes": out}


def attach_prompts(script, cfg, has_reference):
    """Compose the locked image prompt + per-provider video prompts for every scene."""
    from .providers import GrokProvider, GeminiProvider  # tags only; no network
    tag_grok, tag_gem = GrokProvider.ref_tag(None, True), GeminiProvider.ref_tag(None, True)
    for s in script["scenes"]:
        s["prompts"] = {
            "image": C.image_prompt(s, cfg.aspect),
            "video_grok": C.video_prompt(s, cfg.aspect, s["duration"], cfg.speech, tag_grok if has_reference else "", first_frame=cfg.keyframes),
            "video_gemini": C.video_prompt(s, cfg.aspect, s["duration"], cfg.speech, tag_gem if has_reference else "", first_frame=cfg.keyframes),
        }
    return script


def generate(cfg, text_providers, has_reference):
    """Try each text provider in order (with its own multi-key failover) until valid JSON comes back."""
    prompt, last = build_prompt(cfg), None
    for p in text_providers:
        for attempt in range(2):
            try:
                log.info("writing script with %s (attempt %d)", p.name, attempt + 1)
                script = normalize(_extract_json(p.text_json(SYSTEM, prompt)), cfg)
                return attach_prompts(script, cfg, has_reference)
            except Exception as e:
                last = e
                log.warning("%s script attempt failed: %r", p.name, e)
    raise RuntimeError(f"could not generate a script: {last!r}")
