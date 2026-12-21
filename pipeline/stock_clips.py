"""Pixabay stock-video fallback for autoshorts edit styles.

Why: YouTube clip downloads are bot-blocked on GitHub Actions
("Sign in to confirm you're not a bot") and Bharat is phone-only, so
manual cookies are not a durable route. Pixabay's CDN serves MP4s
directly with no cookies/bot-check (verified 2026-12-19, see
phone-only-clips report). A free Pixabay API key is a one-time signup;
Bharat pastes it once into the GitHub secret PIXABAY_API_KEY (never
in chat, never in code).

Stdlib only. Behaviour:
- search Pixabay videos, preferring vertical files with height
  >= 1080, falling back to vertical <1080, then landscape >=1080,
  then anything usable;
- cache search JSON on disk for 24h (the API key is never cached
  or logged);
- download the CDN MP4 and validate it (size, plus duration /
  dimensions via ffprobe when available);
- log attribution (Pixabay user + pageURL) for every clip used,
  even though the Pixabay licence does not require it;
- walk a per-style query fallback ladder until enough clips land;
- no PIXABAY_API_KEY -> log clearly and return [] (never crash,
  never silently pretend stock was used).
"""
import hashlib
import json
import os
import shutil
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

API_URL = "https://pixabay.com/api/videos/"
CACHE_TTL_SECONDS = 24 * 60 * 60
MIN_BYTES = 50_000          # smaller than this is not a real clip
MIN_DURATION = 2.0          # seconds, when ffprobe can tell us
PREFERRED_MIN_HEIGHT = 1080
USER_AGENT = "autoshorts-stock-fallback/1.0"

# Per-style stock queries, most specific first. These deliberately do
# NOT name films/characters: stock footage is generic, and captions
# must say so (edit_styles adds the stock note).
STYLE_QUERIES = {
    "bollywood_romance": ["romantic couple", "couple rain",
                          "couple city night", "love couple sunset"],
    "anime_ranking": ["animation", "neon city animation",
                      "anime style city", "colorful animation"],
    "positive_villain": ["dark city man", "man suit city",
                         "dark street night", "businessman city"],
    "marvel_beatsync": ["action city", "hero silhouette",
                        "city explosion", "superhero city night"],
    # Generic society footage only -- never show/cast names.
    "taarak_mehta": ["apartment building india", "neighbors talking",
                     "tea stall india", "residential street india"],
    # Generic arena plates only -- never character/franchise names.
    "anime_fight_vs": ["anime city night", "neon city night",
                       "city explosion night", "storm clouds city"],
}
# Last-resort ladder shared by every style.
GENERIC_QUERIES = ["city night", "people city", "city timelapse"]
# Pixabay video_type filter per style (others search all types).
STYLE_VIDEO_TYPE = {"anime_ranking": "animation",
                    "anime_fight_vs": "animation"}


def query_ladder(style, queries=None):
    """Ordered, de-duplicated queries to try for a style.

    Caller-supplied queries go first, then the style ladder, then
    the generic ladder.
    """
    ladder = []
    for q in list(queries or []) + STYLE_QUERIES.get(style, []) \
            + GENERIC_QUERIES:
        q = (q or "").strip()
        if q and q.lower() not in [x.lower() for x in ladder]:
            ladder.append(q)
    return ladder


def build_search_url(query, api_key, per_page=20, video_type=None):
    """Pixabay video-search URL. Contains the key: never log this."""
    params = {"key": api_key, "q": query, "per_page": max(3, min(200, per_page)),
              "safesearch": "true", "order": "popular"}
    if video_type:
        params["video_type"] = video_type
    return API_URL + "?" + urllib.parse.urlencode(params)


def _cache_path(cache_dir, query, per_page, video_type):
    key = hashlib.sha256(
        f"{query}|{per_page}|{video_type or ''}".encode()).hexdigest()
    return Path(cache_dir) / f"pixabay_{key}.json"


def _read_cache(path, now, ttl=CACHE_TTL_SECONDS):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if now - float(data["fetched_at"]) <= ttl:
            return data["response"]
    except Exception:
        pass
    return None


def _write_cache(path, response, now):
    try:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"fetched_at": now, "response": response}),
                       encoding="utf-8")
        tmp.replace(path)
    except Exception as e:  # cache is an optimisation, never fatal
        print(f"[stock] cache write failed ({e}); continuing")


def _http_get_json(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def search_pixabay(query, api_key=None, per_page=20, video_type=None,
                   cache_dir=None, fetcher=None, now=None):
    """Search Pixabay videos for one query. Returns list of hits.

    No key -> [] with a clear log. Network/API errors -> [] with a
    log (the caller walks the query ladder / gives up honestly).
    `fetcher(url) -> dict` is injectable for tests.
    """
    api_key = (api_key if api_key is not None
               else os.environ.get("PIXABAY_API_KEY", "")).strip()
    if not api_key:
        print("[stock] PIXABAY_API_KEY not set; stock fallback "
              "unavailable (one-time free key from pixabay.com, "
              "pasted into GitHub secrets -- never in chat)")
        return []
    now = time.time() if now is None else now
    cache_dir = cache_dir or os.environ.get("STOCK_CACHE_DIR",
                                            ".stock_cache")
    cache_file = _cache_path(cache_dir, query, per_page, video_type)
    response = _read_cache(cache_file, now)
    if response is None:
        url = build_search_url(query, api_key, per_page, video_type)
        try:
            response = (fetcher or _http_get_json)(url)
        except Exception as e:
            # Do not log the URL: it carries the API key.
            print(f"[stock] Pixabay search failed for {query!r} ({e})")
            return []
        _write_cache(cache_file, response, now)
    hits = (response or {}).get("hits") or []
    print(f"[stock] Pixabay {query!r}: {len(hits)} hit(s)")
    return hits


def _file_tier(width, height):
    """Lower is better: vertical >=1080, vertical, landscape >=1080, rest."""
    vertical = height > width
    tall = height >= PREFERRED_MIN_HEIGHT
    if vertical and tall:
        return 0
    if vertical:
        return 1
    if tall:
        return 2
    return 3


def select_video_file(hit):
    """Best downloadable file variant of a Pixabay hit, or None.

    Prefers vertical + height>=1080; within a tier prefers the
    height closest to the render target (1920 vertical / 1080
    landscape) so we do not pull a huge 4K file for a Short, then
    the smaller file.
    """
    variants = []
    for name, v in (hit.get("videos") or {}).items():
        if not isinstance(v, dict) or not v.get("url"):
            continue
        width, height = int(v.get("width") or 0), int(v.get("height") or 0)
        if width <= 0 or height <= 0:
            continue
        target = 1920 if height > width else 1080
        variants.append({
            "name": name, "url": v["url"], "width": width,
            "height": height, "size": int(v.get("size") or 0),
            "_sort": (_file_tier(width, height),
                      abs(height - target),
                      int(v.get("size") or 0)),
        })
    if not variants:
        return None
    best = min(variants, key=lambda v: v["_sort"])
    return {k: best[k] for k in ("name", "url", "width", "height", "size")}


def rank_hits(hits):
    """[(hit, best_file), ...] best-first; unusable hits dropped."""
    ranked = []
    for hit in hits or []:
        best = select_video_file(hit)
        if best is None:
            continue
        duration = float(hit.get("duration") or 0)
        ranked.append(((_file_tier(best["width"], best["height"]),
                        0 if duration >= 5 else 1,
                        -int(hit.get("downloads") or 0)),
                       hit, best))
    ranked.sort(key=lambda item: item[0])
    return [(hit, best) for _, hit, best in ranked]


def probe_clip(path):
    """(duration, width, height) via ffprobe, or None if unavailable."""
    if not shutil.which("ffprobe"):
        return None
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height:format=duration",
             "-of", "json", str(path)],
            capture_output=True, text=True, timeout=60, check=True)
        data = json.loads(out.stdout or "{}")
        stream = (data.get("streams") or [{}])[0]
        return (float((data.get("format") or {}).get("duration") or 0),
                int(stream.get("width") or 0),
                int(stream.get("height") or 0))
    except Exception:
        return None


def validate_clip(path, probe=None):
    """True if the downloaded file looks like a usable clip."""
    path = Path(path)
    try:
        if not path.exists() or path.stat().st_size < MIN_BYTES:
            return False
    except OSError:
        return False
    info = (probe or probe_clip)(path)
    if info is None:
        return True  # no ffprobe: size check is all we have
    duration, width, height = info
    return duration >= MIN_DURATION and width > 0 and height > 0


def _download_file(url, dest, timeout=180):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp, \
            open(dest, "wb") as fh:
        shutil.copyfileobj(resp, fh, length=1024 * 256)


def attribution(hit):
    """Human-readable credit line for one hit (user + pageURL)."""
    user = (hit.get("user") or "unknown").strip()
    page = (hit.get("pageURL") or "").strip()
    return f"Pixabay stock by {user}" + (f" ({page})" if page else "")


def fetch_stock_clips_detailed(style, outdir, count=3, queries=None,
                               api_key=None, cache_dir=None, fetcher=None,
                               downloader=None, probe=None, now=None):
    """Download up to `count` stock clips for a style.

    Returns (paths, attributions). Walks the query ladder, skips
    duplicate hits and invalid downloads, and logs every clip used.
    No API key -> ([], []) after a clear log line.
    """
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    api_key = (api_key if api_key is not None
               else os.environ.get("PIXABAY_API_KEY", "")).strip()
    if not api_key:
        print("[stock] PIXABAY_API_KEY not set; stock fallback "
              "unavailable (one-time free key from pixabay.com, "
              "pasted into GitHub secrets -- never in chat)")
        return [], []
    paths, attributions, seen_ids = [], [], set()
    for query in query_ladder(style, queries):
        if len(paths) >= count:
            break
        hits = search_pixabay(
            query, api_key=api_key,
            video_type=STYLE_VIDEO_TYPE.get(style),
            cache_dir=cache_dir, fetcher=fetcher, now=now)
        for hit, best in rank_hits(hits):
            if len(paths) >= count:
                break
            hit_id = hit.get("id")
            if hit_id in seen_ids:
                continue
            seen_ids.add(hit_id)
            dest = outdir / f"stock_{style}_{hit_id}.mp4"
            if not (dest.exists() and validate_clip(dest, probe)):
                try:
                    (downloader or _download_file)(best["url"], dest)
                except Exception as e:
                    print(f"[stock] download failed for hit {hit_id} "
                          f"({e}); trying next")
                    dest.unlink(missing_ok=True)
                    continue
                if not validate_clip(dest, probe):
                    print(f"[stock] downloaded hit {hit_id} failed "
                          "validation (size/duration); trying next")
                    dest.unlink(missing_ok=True)
                    continue
            credit = attribution(hit)
            print(f"[stock] using {dest.name} "
                  f"{best['width']}x{best['height']} -- {credit}")
            paths.append(dest)
            attributions.append(credit)
    if not paths:
        print(f"[stock] no usable Pixabay clips for {style} "
              "after the full query ladder")
    return paths, attributions


def fetch_stock_clips(style, outdir, count=3, **kwargs):
    """Paths-only wrapper; [] when no key / nothing usable."""
    paths, _ = fetch_stock_clips_detailed(style, outdir, count=count,
                                          **kwargs)
    return paths
