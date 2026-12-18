"""Hanuman Video & Script Studio - orchestrator + CLI.

  python -m hanuman --topic "Bal Hanuman sweeps the temple for Ram" --location "Ancient Temple Courtyard" \
         --aspect 9:16 --duration 8 --provider hybrid --scenes 4 --lang hi
Outputs go to hanuman_runs/<timestamp>_<slug>/ : script.json, reference/, keyframes/, clips/, final.mp4, manifest.json, run.log
"""
import argparse, datetime, json, logging, os, re, shutil, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, asdict

from . import character as C
from . import scripts
from .providers import ApiError, NoKeys, VideoRequest, build_providers

log = logging.getLogger("hanuman")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_ROOT = os.environ.get("HANUMAN_OUT", os.path.join(ROOT, "hanuman_runs"))


@dataclass
class Config:
    topic: str
    location: str = "Ancient Temple Courtyard"
    aspect: str = "9:16"            # 9:16 | 16:9
    duration: int = 8               # seconds per clip (3-15)
    provider: str = "hybrid"        # grok | gemini | hybrid
    scenes: int = 4
    fmt: str = "short"              # short | long
    lang: str = "hi"                # hi | en
    resolution: str = "720p"
    speech: bool = False            # False = ambience + music only (add your Kokoro voice later); True = model speaks narration
    keyframes: bool = True
    reference: str = ""             # path to reference artwork (default: hanuman/assets/bal_hanuman_reference.png)
    stitch: bool = True
    workers: int = 0                # 0 = auto (2 per API key, max 8)


class Manifest:
    """Thread-safe, atomically written status file the web UI polls."""

    def __init__(self, path, data):
        self.path, self.data, self.lock = path, data, threading.Lock()
        self.save()

    def update(self, fn):
        with self.lock:
            fn(self.data); self._write()

    def save(self):
        with self.lock:
            self._write()

    def _write(self):
        tmp = self.path + ".tmp"
        json.dump(self.data, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        os.replace(tmp, self.path)


def slug(s):
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")[:40] or "story"


def setup_logging(path):
    log.setLevel(logging.INFO)
    log.handlers.clear()
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%H:%M:%S")
    for h in (logging.StreamHandler(sys.stdout), logging.FileHandler(path, encoding="utf-8")):
        h.setFormatter(fmt); log.addHandler(h)


def validate(cfg):
    assert cfg.topic.strip(), "topic is required"
    # Enum config: normalise case/whitespace + aliases, fall back to a
    # sensible default instead of crashing on an invented value.
    cfg.aspect = {"9:16": "9:16", "vertical": "9:16", "portrait": "9:16",
                  "16:9": "16:9", "horizontal": "16:9",
                  "landscape": "16:9"}.get(str(cfg.aspect or "").strip().lower(), "9:16")
    cfg.provider = {"grok": "grok", "xai": "grok", "gemini": "gemini",
                    "google": "gemini", "hybrid": "hybrid",
                    "both": "hybrid", "auto": "hybrid"}.get(
                        str(cfg.provider or "").strip().lower(), "hybrid")
    cfg.fmt = "long" if str(cfg.fmt or "").strip().lower() in (
        "long", "chaptered", "full") else "short"
    cfg.lang = "en" if str(cfg.lang or "").strip().lower() in (
        "en", "english") else "hi"
    cfg.resolution = {"360p": "360p", "480p": "480p", "720p": "720p",
                      "1080p": "1080p", "4k": "4k"}.get(
                          str(cfg.resolution or "").strip().lower(), "720p")
    cfg.duration = max(3, min(15, int(cfg.duration or 8)))
    cfg.scenes = max(1, min(30, int(cfg.scenes or 4)))


def provider_order(cfg, provs, i):
    """grok/gemini: that provider only. hybrid: alternate per scene, fail over to the other one."""
    if cfg.provider != "hybrid":
        return [provs[cfg.provider]] if cfg.provider in provs else []
    order = [n for n in (("grok", "gemini") if i % 2 == 0 else ("gemini", "grok")) if n in provs]
    return [provs[n] for n in order]


def make_clip(cfg, scene, provs, ref, run_dir, man):
    i = scene["id"]
    clip = os.path.join(run_dir, "clips", f"scene_{i:02d}.mp4")
    kf_path = os.path.join(run_dir, "keyframes", f"scene_{i:02d}.png")
    frame = open(kf_path, "rb").read() if os.path.exists(kf_path) else None

    def mark(**kw):
        man.update(lambda d: d["scenes"][i - 1].update(kw))

    if os.path.exists(clip) and os.path.getsize(clip) > 10_000:
        mark(status="done", clip=os.path.relpath(clip, run_dir))
        return clip
    order = provider_order(cfg, provs, i - 1)
    if not order:
        mark(status="failed", error=f"no API key for provider '{cfg.provider}'")
        return None
    errors = []
    for p in order:
        mark(status="generating", provider=p.name)
        try:
            tag = p.ref_tag(frame is not None) if ref else ""
            prompt = C.video_prompt(scene, cfg.aspect, scene["duration"], cfg.speech, tag, first_frame=frame is not None)
            req = VideoRequest(prompt, cfg.aspect, scene["duration"], cfg.resolution, ref, frame, "image/png", audio=True)
            res = p.video(req, clip)
            mark(status="done", provider=res.provider, clip=os.path.relpath(clip, run_dir), meta=res.meta, error=None)
            log.info("scene %d done via %s", i, res.provider)
            return clip
        except (ApiError, NoKeys, OSError) as e:
            errors.append(f"{p.name}: {str(e)[:200]}")
            log.error("scene %d failed on %s: %s", i, p.name, e)
    mark(status="failed", error=" | ".join(errors))
    return None


def stitch(run_dir, clips, aspect):
    if not shutil.which("ffmpeg"):
        log.warning("ffmpeg not found - skipping final.mp4"); return None
    w, h = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    norm = []
    for c in clips:
        n = c[:-4] + "_n.mp4"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", c, "-vf",
                            f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps=30,setsar=1",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", n], capture_output=True, text=True)
        if r.returncode:   # clip without audio track: add silence so concat stays valid
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", c, "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
                                "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps=30,setsar=1",
                                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", n],
                               capture_output=True, text=True)
        if r.returncode:
            log.error("ffmpeg failed on %s: %s", os.path.basename(c), r.stderr[:200]); continue
        norm.append(n)
    if not norm:
        return None
    lst = os.path.join(run_dir, "clips", "list.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(n)}'\n" for n in norm))
    out = os.path.join(run_dir, "final.mp4")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", out],
                       capture_output=True, text=True)
    for n in norm:
        os.remove(n)
    if r.returncode:
        log.error("concat failed: %s", r.stderr[:200]); return None
    return out


def run(cfg, run_dir=None, resume=False):
    validate(cfg)
    run_dir = run_dir or os.path.join(OUT_ROOT, f"{datetime.datetime.now():%Y-%m-%d_%H%M%S}_{slug(cfg.topic)}")
    for sub in ("clips", "keyframes", "reference"):
        os.makedirs(os.path.join(run_dir, sub), exist_ok=True)
    setup_logging(os.path.join(run_dir, "run.log"))
    log.info("run folder: %s", run_dir)

    provs = build_providers()
    need = ("grok", "gemini") if cfg.provider == "hybrid" else (cfg.provider,)
    if not any(n in provs for n in need):
        raise SystemExit(f"No API key found for {'/'.join(need)}. Set XAI_API_KEY and/or GEMINI_API_KEY (add _2, _3 ... for more accounts).")

    ref = C.load_reference(cfg.reference or None)
    if ref:
        shutil.copy(ref["path"], os.path.join(run_dir, "reference", os.path.basename(ref["path"])))
    else:
        log.warning("no reference image found - characters will rely on the text bible only")

    man = Manifest(os.path.join(run_dir, "manifest.json"),
                   {"run_id": os.path.basename(run_dir), "status": "scripting", "config": asdict(cfg), "scenes": [], "final": None, "error": None})
    try:
        # 1) script
        sp = os.path.join(run_dir, "script.json")
        if resume and os.path.exists(sp):
            script = json.load(open(sp, encoding="utf-8"))
        else:
            text_order = ["gemini", "grok"] if cfg.provider in ("gemini", "hybrid") else ["grok"]
            if cfg.provider == "grok":
                text_order = ["grok"]
            script = scripts.generate(cfg, [provs[n] for n in text_order if n in provs], bool(ref))
            json.dump(script, open(sp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        man.update(lambda d: d.update(status="keyframes", title=script["title"],
                                      scenes=[{"id": s["id"], "title": s["title"], "status": "pending", "duration": s["duration"]} for s in script["scenes"]]))
        log.info("script ready: %s (%d scenes)", script["title"], len(script["scenes"]))

        # 2) keyframes (optional; failures are non-fatal)
        img_prov = next((provs[n] for n in ("grok", "gemini") if n in provs and provs[n].has_image), None)
        if cfg.keyframes and img_prov:
            def kf(s):
                path = os.path.join(run_dir, "keyframes", f"scene_{s['id']:02d}.png")
                if os.path.exists(path):
                    return
                try:
                    open(path, "wb").write(img_prov.image(C.image_prompt(s, cfg.aspect), cfg.aspect, ref))
                    man.update(lambda d: d["scenes"][s["id"] - 1].update(keyframe=os.path.relpath(path, run_dir)))
                except Exception as e:
                    log.warning("keyframe %d skipped: %s", s["id"], str(e)[:160])
            with ThreadPoolExecutor(4) as ex:
                list(ex.map(kf, script["scenes"]))
        elif cfg.keyframes:
            log.info("no image provider available - generating clips from the reference image only")

        # 3) clips in parallel across providers and accounts
        man.update(lambda d: d.update(status="rendering"))
        keys = sum(len(p.pool) for n, p in provs.items() if n in need)
        workers = cfg.workers or max(2, min(8, keys * 2))
        log.info("rendering %d clips with %d workers across %d API key(s)", len(script["scenes"]), workers, keys)
        with ThreadPoolExecutor(workers) as ex:
            clips = list(ex.map(lambda s: make_clip(cfg, s, provs, ref, run_dir, man), script["scenes"]))
        good = [c for c in clips if c]

        # 4) final cut
        final = stitch(run_dir, good, cfg.aspect) if (cfg.stitch and good) else None
        failed = len(clips) - len(good)
        man.update(lambda d: d.update(status="done" if not failed else ("partial" if good else "failed"),
                                      final=os.path.relpath(final, run_dir) if final else None))
        log.info("finished: %d/%d clips%s", len(good), len(clips), f", final cut -> {final}" if final else "")
        if failed:
            log.info("re-run the same command with --resume %s to retry only the failed scenes", run_dir)
        return run_dir
    except BaseException as e:
        man.update(lambda d: d.update(status="failed", error=str(e)[:500]))
        log.exception("run failed")
        raise


def main(argv=None):
    a = argparse.ArgumentParser(prog="hanuman", description="Hanuman Video & Script Studio")
    a.add_argument("--topic", required=True, help="story / topic")
    a.add_argument("--location", default="Ancient Temple Courtyard", help="e.g. 'Morning River Ghat', 'Sacred Mountain Sanctuary', or any free text")
    a.add_argument("--aspect", default="9:16", choices=["9:16", "16:9"])
    a.add_argument("--duration", type=int, default=8, help="seconds per clip (3-15)")
    a.add_argument("--provider", default="hybrid", choices=["grok", "gemini", "hybrid"])
    a.add_argument("--scenes", type=int, default=None, help="default 4 (short) or 10 (long)")
    a.add_argument("--format", dest="fmt", default="short", choices=["short", "long"])
    a.add_argument("--lang", default="hi", choices=["hi", "en"])
    a.add_argument("--resolution", default="720p", choices=["360p", "480p", "720p", "1080p"])
    a.add_argument("--speech", action="store_true", help="let the video model speak the narration (default: ambience only)")
    a.add_argument("--no-keyframes", action="store_true")
    a.add_argument("--no-stitch", action="store_true")
    a.add_argument("--reference", default="", help="reference artwork path")
    a.add_argument("--workers", type=int, default=0)
    a.add_argument("--resume", default="", help="existing run folder: skip finished work, retry failures")
    n = a.parse_args(argv)
    cfg = Config(topic=n.topic, location=n.location, aspect=n.aspect, duration=n.duration, provider=n.provider,
                 scenes=n.scenes or (4 if n.fmt == "short" else 10), fmt=n.fmt, lang=n.lang, resolution=n.resolution,
                 speech=n.speech, keyframes=not n.no_keyframes, reference=n.reference, stitch=not n.no_stitch, workers=n.workers)
    d = run(cfg, run_dir=n.resume or None, resume=bool(n.resume))
    print("\nDONE ->", d)


if __name__ == "__main__":
    main()
