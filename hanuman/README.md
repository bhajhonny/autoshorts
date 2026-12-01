# Hanuman Video & Script Studio

Bal (youthful) Hanuman devotional scripts, keyframes and video clips for temples and sacred places,
powered by **Grok** (xAI) and **Gemini**. Standard library only: no new `pip install`.

## Run it

Keys (environment variables, or the lines in `make_hanuman.bat`). Two accounts per AI? Fill the `_2` keys:

    XAI_API_KEY=...      XAI_API_KEY_2=...      (also _3.._9, or XAI_API_KEYS=a,b,c)
    GEMINI_API_KEY=...   GEMINI_API_KEY_2=...

CLI (from the `autoshorts` folder):

    python -m hanuman --topic "Bal Hanuman sweeps the temple before Ram's aarti" \
        --location "Ancient Temple Courtyard" --aspect 9:16 --duration 8 --provider hybrid --scenes 4 --lang hi

Local web page (Windows: just double-click `make_hanuman.bat`):

    python -m hanuman web        # http://127.0.0.1:8787

GitHub Actions: **Actions > hanuman-studio > Run workflow** (add the 4 secrets above first).

Inputs: `--topic`, `--location` (any text; presets: Ancient Temple Courtyard, Morning River Ghat, Sacred Mountain Sanctuary,
Temple Sanctum, Himalayan Grove), `--aspect 9:16|16:9`, `--duration 3-15`, `--provider grok|gemini|hybrid`,
`--scenes`, `--format short|long`, `--lang hi|en`, `--resolution`, `--speech`, `--no-keyframes`, `--reference path.png`.

## Output (one folder per run: `hanuman_runs/<time>_<topic>/`)

    script.json   title, hook, scenes[] (narration, dialogue, setting, camera, duration, ambience) + the exact locked prompts used
    reference/    the reference artwork
    keyframes/    scene_01.png ...   (first frames, same look)
    clips/        scene_01.mp4 ...
    final.mp4     all clips joined (needs ffmpeg)
    manifest.json live status per scene (the web page reads this)
    run.log       retries, key rotation, errors (key values are never logged)

If some scenes fail (quota, moderation), re-run the same command with `--resume <run folder>`: finished clips are kept.

## How it works

* `character.py`: `CHARACTER_BIBLE`, `STYLE_PALETTE`, `ENERGY_ACCENTS`, `NEGATIVE`, locations, reference-image loader.
  All image/video prompts are built here, so the look never depends on what the LLM writes.
  Replace `assets/bal_hanuman_reference.png` (it is only 148x148 px, use a bigger one if you have it) or pass `--reference`.
* `scripts.py`: LLM writes story content as JSON; code validates it and attaches the locked prompts.
* `providers.py`: `KeyPool` rotates across accounts (cooldown on 429, key disabled on 401/403), retries 5xx/network errors;
  Grok = start job then poll (same account), Gemini Omni = Interactions API (URI delivery, then Files API poll).
* `studio.py`: script, keyframes, clips in parallel (2 workers per key, max 8), final cut.
  `hybrid` alternates scenes between Grok and Gemini and falls back to the other one if a scene fails.
* Narration is saved in `script.json` and clips are ambience + music only by default, so you can voice them with the
  existing Kokoro pipeline. Use `--speech` to let the video model speak the lines instead.

## Add another AI later

Subclass `Provider` in `providers.py` (`text_json`, `image`, `video`), add it to `PROVIDERS`, and set `<PREFIX>_API_KEY`, `<PREFIX>_API_KEY_2` ...
Its accounts join the same rotation.

## Test without keys or cost

    python -m hanuman.tests.smoke_test     # fake Grok/Gemini servers: hybrid routing, 429 rotation, polling, resume, stitch

## Things to verify with a real key (could not be tested against the live APIs)

* Model ids are env-overridable: `XAI_TEXT_MODEL` (default `grok-4`), `XAI_IMAGE_MODEL` (`grok-imagine-image`),
  `XAI_VIDEO_MODEL` (`grok-imagine-video-1.5`), `GEMINI_TEXT_MODEL` (`gemini-flash-latest`), `GEMINI_VIDEO_MODEL` (`gemini-omni-1.2-flash`).
* Gemini clip length is requested in the prompt. Google's docs show a duration setting on Vertex but not for the Gemini API;
  if you want to try a request field, set `GEMINI_SEND_DURATION_FIELD=1`.
* Keyframes use Grok image generation (Gemini image only if `GEMINI_IMAGE_MODEL` is set).
