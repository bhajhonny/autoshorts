#!/bin/bash
# usage: bash pipeline/make_video.sh script.json out.mp4
# (needs python deps: kokoro-onnx soundfile numpy; node deps in engine/)
set -euo pipefail
if [ $# -lt 2 ]; then echo "Usage: bash pipeline/make_video.sh <script.json> <out.mp4>" >&2; exit 2; fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT="$(realpath "$1")"
OUT="$(realpath -m "$2")"
W="$ROOT/engine"
cd "$W"
cp "$SCRIPT" script.json
# --fail so an HTTP error page is never saved as a model file; download to
# a temp name and move into place only on success.
for pair in "kokoro.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx" \
            "voices.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"; do
  set -- $pair
  if [ ! -s "$1" ]; then
    echo "Downloading $1 ..."
    curl -fL --retry 3 -o "$1.tmp" "$2"
    mv "$1.tmp" "$1"
  fi
done
if [ "${STYLE:-3d}" = "2d" ]; then export PAGE=d2.html DSF=1.5; fi
python3 story.py
python3 -m http.server 8124 >/dev/null 2>&1 &
HP=$!
trap 'kill "$HP" 2>/dev/null || true' EXIT
for _ in $(seq 1 30); do
  curl -sf -o /dev/null "http://localhost:8124/" && break
  sleep 0.5
done
N=$(python3 -c "import json,math;print(math.ceil(json.load(open('story.json'))['total']*30/300))")
if [ "$N" -lt 1 ]; then echo "story.json total is empty; nothing to render" >&2; exit 1; fi
rm -f seg*.mp4 tmp_*.mp4
NP=${PARALLEL:-3}
seq 0 $((N-1)) | xargs -P "$NP" -I{} node render.js {}
GOT=$(ls seg*.mp4 2>/dev/null | wc -l)
if [ "$GOT" -ne "$N" ]; then echo "Expected $N segments, got $GOT; a render worker failed" >&2; exit 1; fi
ls seg*.mp4 | sort | sed "s/^/file /" > list.txt
ffmpeg -v error -y -f concat -i list.txt -c copy v_all.mp4
ffmpeg -v error -y -i v_all.mp4 -i audio.wav -map 0:v -map 1:a -c:v copy -af loudnorm=I=-14:TP=-1.5:LRA=11 -c:a aac -b:a 192k -ar 44100 -shortest -movflags +faststart "$OUT"
echo "Wrote $OUT"
