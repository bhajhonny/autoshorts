#!/bin/bash
# usage: make_video.sh script.json out.mp4   (needs python deps: kokoro-onnx soundfile numpy; node deps in engine/)
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; SCRIPT="$(realpath "$1")"; OUT="$(realpath -m "$2")"; W="$ROOT/engine"
cd "$W"; cp "$SCRIPT" script.json
[ -f kokoro.onnx ] || curl -sL -o kokoro.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -f voices.bin ] || curl -sL -o voices.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
if [ "${STYLE:-2d}" = "2d" ]; then export PAGE=d2.html DSF=1.5; fi
python3 story.py
(python3 -m http.server 8124 >/dev/null 2>&1 &) ; sleep 1; HP=$!
N=$(python3 -c "import json,math;print(math.ceil(json.load(open('story.json'))['total']*30/300))")
rm -f seg*.mp4 tmp_*.mp4
NP=${PARALLEL:-3}
seq 0 $((N-1)) | xargs -P $NP -I{} node render.js {}
ls seg*.mp4 | sort | sed "s/^/file /" > list.txt
ffmpeg -v error -y -f concat -i list.txt -c copy v_all.mp4
ffmpeg -v error -y -i v_all.mp4 -i audio.wav -map 0:v -map 1:a -c:v copy -af loudnorm=I=-14:TP=-1.5:LRA=11 -c:a aac -b:a 192k -ar 44100 -shortest -movflags +faststart "$OUT"
pkill -f "http.server 8124" || true
