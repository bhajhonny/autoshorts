#!/bin/bash
# Render a story video. Three modes:
#
#   bash pipeline/make_video.sh script.json out.mp4   # full local render
#   bash pipeline/make_video.sh --prepare script.json # TTS -> engine/story.json + engine/audio.wav
#   bash pipeline/make_video.sh --segments            # print segment count (after --prepare)
#   bash pipeline/make_video.sh --segment N           # render only segment N -> engine/segNN.mp4
#   bash pipeline/make_video.sh --stitch out.mp4      # concat engine/seg*.mp4 + audio -> out.mp4
#
# The split modes let GitHub Actions fan segments out over a matrix of
# runners (one 300-frame / 10s segment each, see engine/render.js) and stitch
# afterwards, instead of rendering every segment on one runner. Full mode is
# unchanged behaviour for local use (PARALLEL workers on this machine).
# Needs: python deps for --prepare (kokoro-onnx soundfile numpy), node deps
# in engine/ for segment rendering, ffmpeg for segment/stitch.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CALLER="$PWD"
W="$ROOT/engine"
cd "$W"
if [ "${STYLE:-3d}" = "2d" ]; then export PAGE=d2.html DSF=1.5; fi

download_models() {
  # --fail so an HTTP error page is never saved as a model file; download to
  # a temp name and move into place only on success. In CI the two files are
  # restored from actions/cache, so this is normally a no-op.
  for pair in "kokoro.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx" \
              "voices.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"; do
    set -- $pair
    if [ ! -s "$1" ]; then
      echo "Downloading $1 ..."
      curl -fL --retry 3 -o "$1.tmp" "$2"
      mv "$1.tmp" "$1"
    fi
  done
}

prepare() {  # $1 = script.json path
  download_models
  case "$1" in /*) cp "$1" script.json;; *) cp "$CALLER/$1" script.json;; esac
  python3 story.py
}

segment_count() {
  python3 -c "import json,math;print(math.ceil(json.load(open('story.json'))['total']*30/300))"
}

serve() {  # start the static server render.js loads the scene from
  python3 -m http.server 8124 >/dev/null 2>&1 &
  HP=$!
  trap 'kill "$HP" 2>/dev/null || true' EXIT
  for _ in $(seq 1 30); do
    curl -sf -o /dev/null "http://localhost:8124/" && break
    sleep 0.5
  done
}

render_segment() {  # $1 = segment index
  serve
  node render.js "$1"
}

stitch() {  # $1 = output mp4 path
  local out n got
  case "$1" in /*) out="$1";; *) out="$CALLER/$1";; esac
  n="$(segment_count)"
  got=$(ls seg*.mp4 2>/dev/null | wc -l)
  if [ "$got" -ne "$n" ]; then
    echo "Expected $n segments, got $got; a render worker failed" >&2
    exit 1
  fi
  ls seg*.mp4 | sort | sed "s/^/file /" > list.txt
  ffmpeg -v error -y -f concat -i list.txt -c copy v_all.mp4
  ffmpeg -v error -y -i v_all.mp4 -i audio.wav -map 0:v -map 1:a -c:v copy \
    -af loudnorm=I=-14:TP=-1.5:LRA=11 -c:a aac -b:a 192k -ar 44100 \
    -shortest -movflags +faststart "$out"
  echo "Wrote $out"
}

case "${1:-}" in
  --prepare)
    [ $# -ge 2 ] || { echo "Usage: $0 --prepare <script.json>" >&2; exit 2; }
    prepare "$2"
    ;;
  --segments)
    segment_count
    ;;
  --segment)
    [ $# -ge 2 ] || { echo "Usage: $0 --segment <N>" >&2; exit 2; }
    render_segment "$2"
    ;;
  --stitch)
    [ $# -ge 2 ] || { echo "Usage: $0 --stitch <out.mp4>" >&2; exit 2; }
    stitch "$2"
    ;;
  --*)
    echo "Unknown mode $1 (use --prepare/--segments/--segment/--stitch or <script.json> <out.mp4>)" >&2
    exit 2
    ;;
  *)
    if [ $# -lt 2 ]; then echo "Usage: bash pipeline/make_video.sh <script.json> <out.mp4>" >&2; exit 2; fi
    prepare "$1"
    N="$(segment_count)"
    if [ "$N" -lt 1 ]; then echo "story.json total is empty; nothing to render" >&2; exit 1; fi
    rm -f seg*.mp4 tmp_*.mp4
    serve
    NP=${PARALLEL:-3}
    echo "Rendering $N segments with $NP parallel workers"
    seq 0 $((N-1)) | xargs -P "$NP" -I{} node render.js {}
    stitch "$2"
    ;;
esac
