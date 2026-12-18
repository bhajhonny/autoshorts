# Parallel video generation

How the pipelines are split so workflows no longer queue behind each other
and rendering fans out. **Rollout order matters: merge the code PR first,
then upload the four workflow YAMLs** (the new YAMLs call
`make_video.sh --prepare/--segment/--stitch`, which only exist after the PR).

## Why it was slow

- `edit-styles` and `generate-video` shared concurrency group
  `generate-video`, so an edit-style run queued behind a whole generate run
  (>1h) before starting.
- Generate rendered ~45-50s of video = 1350-1500 frames at 30fps,
  1080x1920 (720x1280 viewport x DSF 1.5), as 5 segments of 300 frames with
  4 workers on one 4-vCPU runner: 4 headless Chromium (software WebGL) +
  4 libx264 `medium`/crf16 encodes contending for 4 cores, then a 5th
  segment alone in a second wave.
- Every run reinstalled everything with no cache: pip (incl.
  kokoro-onnx/onnxruntime even for edit-styles), `npm install`, Playwright
  Chromium + apt deps, apt ffmpeg, and the Kokoro model files (~330MB)
  downloaded in `make_video.sh`.
- Edit-style `compose()` rendered its segments (40 for a 30s
  marvel_beatsync) one ffmpeg at a time.
- `check-approvals` ran `pip install` uncached every 10 minutes.

## Layout now

| Workflow | Concurrency | Jobs |
| --- | --- | --- |
| generate-video | `generate-video` (own) | `prepare` (story+TTS) -> `render` matrix, 1 runner/segment, `fail-fast: false`, max-parallel 8 -> `publish` (stitch+draft) |
| edit-styles | `edit-styles` (own) | `make` (segments rendered in parallel in-process) -> `publish` |
| check-approvals | `autoshorts-state` | `check` |
| hanuman-studio | none (manual, as before) | `make` |

State safety: the only jobs that write `state/` (`pending.json`,
`offset.json`, `past_titles.json`) are the two `publish` jobs and
`check-approvals`, and all three share concurrency group
`autoshorts-state` with `queue: max` (so a queued publish is never cancelled
by a newer approval run, which is GitHub's default single-pending
behaviour). Publish jobs check out the branch tip after acquiring the lock,
so they read the latest committed state. Rendering jobs never touch
`state/`; `past_titles.json` updated during `prepare` travels via artifact
to `publish`. `draft_and_notify.py` now records `pending.json` before
sending the Telegram message, closing the fast-tap race where
`approvals.py` advanced the offset past a tap for a draft it had not seen.

Caches: pip (per-workflow requirement files in `pipeline/requirements-*.txt`),
Kokoro models, `~/.npm` + Playwright browsers + `engine/node_modules`.
ffmpeg/fonts apt installs are skipped when already present on the runner.

Encoder: segment render `medium`/crf16 -> `veryfast`/crf18, JPEG
screenshots q96 -> q90 (env overrides `X264_PRESET`, `X264_CRF`,
`X264_THREADS`, `JPEG_QUALITY`, `EDIT_WORKERS`, `EDIT_X264_PRESET`).
Resolution/fps unchanged (1080x1920, 30fps).

## Expected wall time (estimates, first runs will confirm)

- generate-video: prepare ~3-6 min (story LLM + TTS, cached installs) +
  one segment on its own runner ~5-12 min + publish ~2-4 min
  => roughly **12-22 min**, vs >60 min before. Actions minutes used go up
  (parallel runners), wall time goes down.
- edit-styles: starts immediately instead of queueing; compose parallelised
  (~2.5x on the segment phase in local synthetic tests) => typically
  **5-12 min** depending on clip downloads.
- check-approvals: unchanged cadence, cheaper per run (pip cache).

## Risks / notes

- Quota: matrix uses up to 8 concurrent runners for a few minutes; account
  concurrent-job limits may queue shards (still correct, just slower).
  Free-tier minutes: generate now bills prepare+shards+publish minutes.
- Quality: veryfast/crf18 vs medium/crf16 is slightly softer/larger at the
  same resolution; revert via env in the workflow if Bharat dislikes it.
- Approval publish (Instagram polling up to ~10 min) holds the state lock,
  so a draft publish can wait behind it; bounded by the 25-min timeout.
- Rollback: re-upload the previous YAMLs; code changes are backward
  compatible (`make_video.sh script.json out.mp4` still works locally).
