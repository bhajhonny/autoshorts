"""Character + style lock for the Hanuman Video & Script Studio.

Every image / video prompt is composed HERE, in code, from CHARACTER_BIBLE + STYLE_PALETTE.
The LLM only writes story content (narration, action, camera); it never writes the look,
so Bal Hanuman stays identical in every scene and every provider.
"""
import base64, mimetypes, os

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REFERENCE = os.path.join(HERE, "assets", "bal_hanuman_reference.png")

CHARACTER_BIBLE = (
    "Bal Hanuman, the youthful child-like Hanuman, one consistent character: warm golden-bronze skin; "
    "expressive, joyful, heroic face with thick expressive eyebrows and warm eyes; flowing wavy dark hair "
    "with a golden-jeweled mukut (crown); ornate gold earrings, armlets, waist belt and anklets; "
    "a dark rudraksha sacred-bead necklace with a gold pendant; a flowing long tail; "
    "a rich crimson-red silk sash (uttariya) with gold borders over an off-white ivory traditional dhoti."
)

STYLE_PALETTE = (
    "Stylized illustrated 2.5D / 3D devotional animation look, clean anatomy, cleaner cinematic lighting with depth, "
    "high contrast, rich golds and crimsons on warm cream, sunlit temple stone or sacred golden-hour backgrounds, "
    "smooth motion."
)

ENERGY_ACCENTS = (
    "Dynamic golden-orange and crimson-red flame / aura swirls and subtle sacred sparks follow his movement, "
    "kept subtle: never cluttering the frame and never covering his face."
)

NEGATIVE = (
    "No on-screen text, no captions, no logos, no watermarks, no garbled lettering, no extra limbs, "
    "no changes to the character's costume or colours between shots, no realistic gore, nothing irreverent."
)

LOCATIONS = {
    "ancient temple courtyard": "an ancient stone temple courtyard with carved pillars, brass bells, sunlit stone floor, a sacred tulsi altar and drifting incense smoke",
    "morning river ghat": "a sacred river ghat at sunrise, wide stone steps into calm water, floating marigolds and diyas, soft mist and warm golden rays",
    "sacred mountain sanctuary": "a Himalayan mountain sanctuary of snow peaks and a small stone shrine among deodar trees, golden light breaking through cloud",
    "temple sanctum": "a quiet temple inner sanctum lit by rows of brass diyas, ringing brass bells, incense smoke curling through warm golden rays",
    "himalayan grove": "a spiritual Himalayan grove of ancient trees with shafts of golden-hour light, a mossy stone shrine and fluttering sacred cloth",
}


_LOCATION_ALIASES = {
    "temple": "ancient temple courtyard", "temple courtyard": "ancient temple courtyard",
    "courtyard": "ancient temple courtyard", "sanctum": "temple sanctum",
    "inner sanctum": "temple sanctum", "river": "morning river ghat",
    "ghat": "morning river ghat", "riverbank": "morning river ghat",
    "mountain": "sacred mountain sanctuary", "himalayas": "sacred mountain sanctuary",
    "sanctuary": "sacred mountain sanctuary", "grove": "himalayan grove",
    "forest": "himalayan grove", "garden": "himalayan grove",
}


def resolve_location(name):
    """Known name/alias -> rich description; anything else is used as a
    free-form description. Never raises on invented locations."""
    key = " ".join(str(name or "").strip().lower().replace("_", " ").replace("-", " ").split())
    key = _LOCATION_ALIASES.get(key, key)
    return LOCATIONS.get(key, name or LOCATIONS["ancient temple courtyard"])


def load_reference(path=None):
    """Return {'path','mime','b64','data_url','bytes'} or None. HANUMAN_REFERENCE_IMAGE overrides the default."""
    path = path or os.environ.get("HANUMAN_REFERENCE_IMAGE") or DEFAULT_REFERENCE
    if not path or not os.path.exists(path):
        return None
    raw = open(path, "rb").read()
    mime = mimetypes.guess_type(path)[0] or "image/png"
    b64 = base64.b64encode(raw).decode()
    return {"path": path, "mime": mime, "b64": b64, "bytes": raw, "data_url": f"data:{mime};base64,{b64}"}


def _scene_core(scene):
    parts = [
        f"Setting: {resolve_location(scene.get('setting'))}.",
        f"Action: {scene.get('action', '').strip()}",
    ]
    if scene.get("mood"):
        parts.append(f"Mood: {scene['mood']}.")
    return " ".join(p for p in parts if p.strip())


def image_prompt(scene, aspect="9:16", reference_tag=""):
    """Keyframe (first frame) prompt for a scene."""
    p = (f"{reference_tag}{CHARACTER_BIBLE} {_scene_core(scene)} Camera framing: {scene.get('camera', 'medium shot')}. "
         f"{STYLE_PALETTE} {ENERGY_ACCENTS} Composition for {aspect} frame, character clearly visible. {NEGATIVE}")
    return p[:3900]


def video_prompt(scene, aspect="9:16", duration=8, speech=False, ref_tag="", first_frame=False):
    """Video prompt. ref_tag is provider-specific (e.g. '<IMAGE_REF_0>' for Gemini, '<IMAGE_1>' for Grok)."""
    who = f"the character {ref_tag} " if ref_tag else ""
    lines = [
        f"{CHARACTER_BIBLE}",
        f"Keep {who}exactly as designed and identical to the reference image(s): same face, costume and colours.".replace("  ", " "),
        _scene_core(scene),
        f"Camera: {scene.get('camera', 'slow push-in')}. In a single continuous shot, no scene cuts. Clip length: {duration} seconds.",
        STYLE_PALETTE,
        ENERGY_ACCENTS,
    ]
    if first_frame:
        lines.append("Begin exactly on the provided first frame.")
    amb = scene.get("ambience") or "soft temple bells, gentle devotional ambience"
    lines.append(f"Audio: {amb}. Calm devotional background music.")
    dlg = scene.get("dialogue") or []
    if speech and (scene.get("narration") or dlg):
        if scene.get("narration"):
            lines.append(f'Off-screen narrator, warm and reverent, says: "{scene["narration"]}"')
        for d in dlg:
            lines.append(f'{d.get("speaker", "Hanuman")} says: "{d.get("line", "")}"')
    else:
        lines.append("No dialogue and no speech; ambience and music only.")
    lines.append(NEGATIVE)
    return " ".join(l for l in lines if l)[:3900]
