"""Provider layer: key pools (several accounts per AI), retry/failover, Grok + Gemini clients.

stdlib only (matches pipeline/write_story.py). To add another AI later, subclass Provider,
register it in PROVIDERS, and give it keys via <NAME>_API_KEY, <NAME>_API_KEY_2, ... env vars.
"""
import base64, json, logging, os, random, re, threading, time, urllib.error, urllib.request
from dataclasses import dataclass, field
from typing import Optional

log = logging.getLogger("hanuman")
UA = {"User-Agent": "Mozilla/5.0 autoshorts-hanuman"}
POLL = float(os.environ.get("HANUMAN_POLL_SECONDS", "5"))
VIDEO_TIMEOUT = float(os.environ.get("HANUMAN_VIDEO_TIMEOUT", "900"))


# ----------------------------------------------------------------------------- errors / http
class ApiError(Exception):
    def __init__(self, status, body="", retry_after=None, retryable=None):
        super().__init__(f"HTTP {status}: {str(body)[:300]}")
        self.status, self.body, self.retry_after = status, str(body), retry_after
        self.retryable = retryable if retryable is not None else status in (408, 425, 429, 500, 502, 503, 504)

    @property
    def daily_quota(self):
        low = self.body.lower()
        return self.status == 429 and any(s in low for s in ("per day", "perday", "daily", "billing", "insufficient"))


class NoKeys(Exception):
    pass


def http(method, url, headers=None, body=None, timeout=120, raw=False):
    h = dict(UA); h.update(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data, h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            payload = r.read()
            return payload if raw else json.loads(payload or b"{}")
    except urllib.error.HTTPError as e:
        ra = e.headers.get("Retry-After")
        raise ApiError(e.code, e.read().decode("utf-8", "ignore"), float(ra) if ra and ra.replace(".", "").isdigit() else None)


# ----------------------------------------------------------------------------- key pool
def load_keys(prefix):
    """XAI_API_KEY, XAI_API_KEY_2 .. _9 and comma-separated XAI_API_KEYS. Deduped, order kept."""
    vals = [os.environ.get(prefix + "_API_KEY", "")]
    vals += [os.environ.get(f"{prefix}_API_KEY_{i}", "") for i in range(2, 10)]
    vals += os.environ.get(prefix + "_API_KEYS", "").split(",")
    out = []
    for v in (x.strip() for x in vals):
        if v and v not in out:
            out.append(v)
    return out


@dataclass
class Key:
    label: str
    value: str = field(repr=False)
    cooldown_until: float = 0.0
    dead: bool = False
    inflight: int = 0
    last_used: float = 0.0


class KeyPool:
    """Least-busy rotation across accounts, with cooldown on 429 and 'dead' on 401/403. Never logs key values."""

    def __init__(self, name, values):
        self.name = name
        self.keys = [Key(f"{name}#{i + 1}", v) for i, v in enumerate(values)]
        self.lock = threading.Lock()

    def alive(self):
        return [k for k in self.keys if not k.dead]

    def __len__(self):
        return len(self.alive())

    def acquire(self, prefer=None, max_wait=120):
        deadline = time.time() + max_wait
        while True:
            with self.lock:
                alive = self.alive()
                if not alive:
                    raise NoKeys(f"no usable {self.name} API keys")
                now = time.time()
                ready = [k for k in alive if k.cooldown_until <= now]
                if ready:
                    pick = next((k for k in ready if k.label == prefer), None) or min(ready, key=lambda k: (k.inflight, k.last_used))
                    pick.inflight += 1; pick.last_used = now
                    return pick
                soonest = min(k.cooldown_until for k in alive)
            if soonest > deadline:
                raise NoKeys(f"all {self.name} keys are rate-limited / out of quota")
            time.sleep(min(max(soonest - time.time(), 0.2), 5))

    def release(self, key, err=None):
        with self.lock:
            key.inflight = max(0, key.inflight - 1)
            if isinstance(err, ApiError):
                if err.status in (401, 403):
                    key.dead = True
                    log.error("%s rejected (HTTP %s) - disabled for this run", key.label, err.status)
                elif err.status == 429:
                    wait = 3600 if err.daily_quota else (err.retry_after or 45)
                    key.cooldown_until = time.time() + wait
                    log.warning("%s rate-limited, cooling %.0fs", key.label, wait)


def call_with_pool(pool, fn, attempts=6, prefer=None, what="request"):
    """fn(Key) -> result. Rotates accounts on quota/auth errors, backs off on 5xx/network errors."""
    last = None
    for n in range(attempts):
        key = pool.acquire(prefer=prefer if n == 0 else None)
        err = None
        try:
            return fn(key)
        except ApiError as e:
            err, last = e, e
            if not e.retryable and e.status not in (401, 403):
                raise
            log.warning("%s via %s failed (%s) attempt %d/%d", what, key.label, str(e)[:160], n + 1, attempts)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            err, last = ApiError(599, repr(e), retryable=True), e
            log.warning("%s via %s network error %r attempt %d/%d", what, key.label, e, n + 1, attempts)
        finally:
            pool.release(key, err)
        if err is not None and err.status in (401, 403, 429) and len(pool) > 1:
            continue   # another account is free: rotate immediately instead of sleeping
        time.sleep(min(2 ** n, 20) * (0.5 + random.random()) * (POLL / 5 if POLL < 5 else 1))
    raise last


# ----------------------------------------------------------------------------- data types
@dataclass
class VideoRequest:
    prompt: str
    aspect: str = "9:16"
    duration: int = 8
    resolution: str = "720p"
    reference: Optional[dict] = None      # from character.load_reference
    first_frame: Optional[bytes] = None   # keyframe PNG/JPEG bytes
    first_frame_mime: str = "image/png"
    audio: bool = True


@dataclass
class VideoResult:
    provider: str
    meta: dict


def _data_url(raw, mime):
    return f"data:{mime};base64,{base64.b64encode(raw).decode()}"


def _clamp(v, lo, hi):
    return max(lo, min(hi, int(v)))


class Provider:
    name = "base"
    prefix = "BASE"
    has_image = False

    def __init__(self):
        self.pool = KeyPool(self.name, load_keys(self.prefix))

    @property
    def available(self):
        return len(self.pool) > 0

    # reference-image tag used inside the prompt (provider specific)
    def ref_tag(self, has_first_frame):
        return ""

    def text_json(self, system, prompt): raise NotImplementedError
    def image(self, prompt, aspect, reference=None): raise NotImplementedError
    def video(self, req, out_path): raise NotImplementedError


# ----------------------------------------------------------------------------- Grok (xAI)
class GrokProvider(Provider):
    name, prefix, has_image = "grok", "XAI", True

    def __init__(self):
        super().__init__()
        self.base = os.environ.get("XAI_BASE_URL", "https://api.x.ai").rstrip("/")
        self.text_model = os.environ.get("XAI_TEXT_MODEL", "grok-4")
        self.image_model = os.environ.get("XAI_IMAGE_MODEL", "grok-imagine-image")
        self.video_model = os.environ.get("XAI_VIDEO_MODEL", "grok-imagine-video-1.5")

    def _h(self, key):
        return {"Authorization": f"Bearer {key.value}"}

    def ref_tag(self, has_first_frame):
        # xAI: with `image` pinned as first frame it is <IMAGE_0> and references start at <IMAGE_1>
        return "<IMAGE_1>" if has_first_frame else "<IMAGE_0>"

    def text_json(self, system, prompt):
        def go(key):
            d = http("POST", f"{self.base}/v1/chat/completions", self._h(key), {
                "model": self.text_model, "temperature": 0.9,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}, timeout=240)
            return d["choices"][0]["message"]["content"]
        return call_with_pool(self.pool, go, what="grok text")

    def image(self, prompt, aspect, reference=None):
        def go(key):
            body = {"model": self.image_model, "prompt": prompt, "n": 1, "aspect_ratio": aspect, "response_format": "b64_json"}
            d = http("POST", f"{self.base}/v1/images/generations", self._h(key), body, timeout=240)
            item = d["data"][0]
            if item.get("b64_json"):
                return base64.b64decode(item["b64_json"])
            return http("GET", item["url"], timeout=120, raw=True)
        return call_with_pool(self.pool, go, what="grok image")

    def video(self, req, out_path):
        has_ff = req.first_frame is not None
        body = {"model": self.video_model, "prompt": req.prompt[:4000],
                "duration": _clamp(req.duration, 1, 15),
                "aspect_ratio": req.aspect if req.aspect in ("9:16", "16:9") else "9:16",
                "resolution": (str(req.resolution or "").strip().lower()
                               if str(req.resolution or "").strip().lower()
                               in ("360p", "480p", "720p", "1080p") else "720p"),
                "generate_audio": req.audio}
        if has_ff:
            body["image"] = {"url": _data_url(req.first_frame, req.first_frame_mime)}
        if req.reference:
            body["reference_images"] = [{"url": req.reference["data_url"]}]
            if body["resolution"] == "1080p":   # reference-to-video is capped at 720p
                body["resolution"] = "720p"

        def go(key):
            # the job belongs to the account that started it, so start AND poll with the same key
            start = http("POST", f"{self.base}/v1/videos/generations", self._h(key), body, timeout=120)
            rid = start["request_id"]
            log.info("grok job %s started on %s", rid[:8], key.label)
            t0, bad_polls = time.time(), 0
            while time.time() - t0 < VIDEO_TIMEOUT:
                time.sleep(POLL)
                try:
                    d = http("GET", f"{self.base}/v1/videos/{rid}", self._h(key), timeout=60)
                    bad_polls = 0
                except (ApiError, urllib.error.URLError, TimeoutError) as e:
                    bad_polls += 1
                    if bad_polls > 5:
                        raise ApiError(503, f"polling kept failing: {e}", retryable=True)
                    continue
                st = d.get("status")
                if st == "done":
                    vid = d.get("video") or {}
                    if not vid.get("url") or vid.get("respect_moderation") is False:
                        raise ApiError(400, "video filtered by moderation", retryable=False)
                    open(out_path, "wb").write(http("GET", vid["url"], timeout=300, raw=True))
                    return VideoResult("grok", {"request_id": rid, "key": key.label, "model": self.video_model})
                if st == "failed":
                    e = d.get("error") or {}
                    retry = e.get("code") in ("service_unavailable", "internal_error")
                    raise ApiError(503 if retry else 400, f"{e.get('code')}: {e.get('message')}", retryable=retry)
            raise ApiError(504, f"grok job {rid} timed out", retryable=True)
        return call_with_pool(self.pool, go, what="grok video")


# ----------------------------------------------------------------------------- Gemini
class GeminiProvider(Provider):
    name, prefix = "gemini", "GEMINI"

    def __init__(self):
        super().__init__()
        self.base = os.environ.get("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com").rstrip("/")
        self.text_model = os.environ.get("GEMINI_TEXT_MODEL", "gemini-flash-latest")
        self.video_model = os.environ.get("GEMINI_VIDEO_MODEL", "gemini-omni-1.2-flash")
        self.image_model = os.environ.get("GEMINI_IMAGE_MODEL", "")      # optional; leave empty to use Grok for keyframes
        self.send_duration_field = os.environ.get("GEMINI_SEND_DURATION_FIELD") == "1"
        self.has_image = bool(self.image_model)

    def _h(self, key):
        return {"x-goog-api-key": key.value}

    def ref_tag(self, has_first_frame):
        return "<IMAGE_REF_0>"

    def text_json(self, system, prompt):
        def go(key):
            d = http("POST", f"{self.base}/v1beta/models/{self.text_model}:generateContent", self._h(key), {
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.9}}, timeout=240)
            return d["candidates"][0]["content"]["parts"][0]["text"]
        return call_with_pool(self.pool, go, what="gemini text")

    def image(self, prompt, aspect, reference=None):
        parts = []
        if reference:
            parts.append({"inlineData": {"mimeType": reference["mime"], "data": reference["b64"]}})
        parts.append({"text": prompt})

        def go(key):
            d = http("POST", f"{self.base}/v1beta/models/{self.image_model}:generateContent", self._h(key), {
                "contents": [{"parts": parts}],
                "generationConfig": {"responseModalities": ["TEXT", "IMAGE"], "imageConfig": {"aspectRatio": aspect}}}, timeout=240)
            for p in d["candidates"][0]["content"]["parts"]:
                if "inlineData" in p:
                    return base64.b64decode(p["inlineData"]["data"])
            raise ApiError(400, "gemini returned no image", retryable=False)
        return call_with_pool(self.pool, go, what="gemini image")

    @staticmethod
    def _find_video(d):
        """REST puts the video in steps[].content[]; the SDK convenience field is output_video."""
        for step in reversed(d.get("steps") or []):
            if step.get("type") == "model_output":
                for c in step.get("content") or []:
                    if c.get("type") == "video":
                        return c
        return d.get("output_video")

    def _extract(self, d, key, out_path):
        vid = self._find_video(d)
        if not vid:
            raise ApiError(400, "gemini returned no video (likely blocked by safety filter)", retryable=False)
        if vid.get("data"):
            open(out_path, "wb").write(base64.b64decode(vid["data"]))
            return
        uri = vid["uri"]
        m = re.search(r"files/([A-Za-z0-9_-]+)", uri)
        t0 = time.time()
        while m and time.time() - t0 < VIDEO_TIMEOUT:          # poll the Files API until ACTIVE
            f = http("GET", f"{self.base}/v1beta/files/{m.group(1)}", self._h(key), timeout=60)
            st = str(f.get("state", "ACTIVE")).upper()
            if st == "ACTIVE":
                break
            if st == "FAILED":
                raise ApiError(503, "gemini video processing failed", retryable=True)
            time.sleep(POLL)
        open(out_path, "wb").write(http("GET", uri, self._h(key), timeout=300, raw=True))

    def video(self, req, out_path, previous_id=None, prefer=None):
        res = str(req.resolution or "").strip().lower()
        res = res if res in ("360p", "720p", "1080p", "4k") else "720p"
        dur = _clamp(req.duration, 3, 15)
        inputs, tags = [], ""
        if req.first_frame is not None and req.reference:
            tags = "[# Sources <FIRST_FRAME>@Image1] [# References <IMAGE_REF_0>@Image2] "
            inputs += [{"type": "image", "data": base64.b64encode(req.first_frame).decode(), "mime_type": req.first_frame_mime},
                       {"type": "image", "data": req.reference["b64"], "mime_type": req.reference["mime"]}]
        elif req.first_frame is not None:
            tags = "<FIRST_FRAME> "
            inputs.append({"type": "image", "data": base64.b64encode(req.first_frame).decode(), "mime_type": req.first_frame_mime})
        elif req.reference:
            inputs.append({"type": "image", "data": req.reference["b64"], "mime_type": req.reference["mime"]})
        text = f"{tags}{req.prompt} The clip is exactly {dur} seconds long."
        if not req.audio:
            text += " No audio."
        body = {"model": self.video_model,
                "input": (inputs + [{"type": "text", "text": text}]) if inputs else text,
                "response_format": {"type": "video", "aspect_ratio": req.aspect, "resolution": res, "delivery": "uri"}}
        if self.send_duration_field:
            body["generation_config"] = {"video_config": {"duration": f"{dur}s"}}
        if previous_id:
            body["previous_interaction_id"] = previous_id

        def go(key):
            d = http("POST", f"{self.base}/v1beta/interactions", self._h(key), body, timeout=int(VIDEO_TIMEOUT))
            self._extract(d, key, out_path)
            return VideoResult("gemini", {"interaction_id": d.get("id"), "key": key.label, "model": self.video_model})
        return call_with_pool(self.pool, go, prefer=prefer, what="gemini video")

    def refine(self, previous_id, instruction, out_path, prefer=None, aspect="9:16", duration=8):
        """Multi-turn edit of a previous clip: 'Make the aura softer. Keep everything else the same.'"""
        req = VideoRequest(prompt=instruction.rstrip(".") + ". Keep everything else the same.", aspect=aspect, duration=duration)
        return self.video(req, out_path, previous_id=previous_id, prefer=prefer)


PROVIDERS = {"grok": GrokProvider, "gemini": GeminiProvider}


def build_providers(names=None):
    """Instantiate providers and keep only those that have at least one API key."""
    out = {}
    for n in names or PROVIDERS:
        n = str(n or "").strip().lower()
        if n not in PROVIDERS:
            log.warning("unknown provider %r - skipped", n)
            continue
        p = PROVIDERS[n]()
        if p.available:
            out[n] = p
            log.info("%s ready with %d key(s)", n, len(p.pool))
        else:
            log.warning("%s has no API key (%s_API_KEY) - skipped", n, p.prefix)
    return out
