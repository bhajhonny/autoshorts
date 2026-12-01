"""Makes one finished video on THIS PC and saves it to the 'videos' folder. Run via make_video.bat (Windows)."""
import os, sys, json, math, shutil, subprocess, time, urllib.request, datetime, re
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENG, PIPE, OUTD = os.path.join(ROOT, "engine"), os.path.join(ROOT, "pipeline"), os.path.join(ROOT, "videos")
os.makedirs(OUTD, exist_ok=True)
PY = sys.executable
NODE = shutil.which("node"); FF = shutil.which("ffmpeg")
assert NODE, "Node.js not found - install it first (see steps)"; assert FF, "ffmpeg not found - install it first (see steps)"
WORKERS = int(os.environ.get("WORKERS", "3"))

def run(cmd, cwd=ENG, **kw):
    r = subprocess.run(cmd, cwd=cwd, **kw)
    if r.returncode: raise SystemExit(f"FAILED: {' '.join(map(str, cmd))[:120]}")

def get(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 1_000_000: return
    print("downloading", os.path.basename(dest), "(one time)...", flush=True)
    urllib.request.urlretrieve(url, dest)

print("1/5 writing story with free AI...", flush=True)
script = os.path.join(ROOT, "script.json")
if len(sys.argv) > 1 and os.path.exists(sys.argv[1]): shutil.copy(sys.argv[1], script); print("using your script", sys.argv[1])
else: run([PY, os.path.join(PIPE, "write_story.py"), script], cwd=ROOT)
shutil.copy(script, os.path.join(ENG, "script.json"))
title = json.load(open(script))["title"]

print("2/5 voice + music...", flush=True)
get("https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx", os.path.join(ENG, "kokoro.onnx"))
get("https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin", os.path.join(ENG, "voices.bin"))
run([PY, "story.py"])
total = json.load(open(os.path.join(ENG, "story.json")))["total"]
nseg = math.ceil(int(total * 30) / 300)

print(f"3/5 rendering {nseg} parts with {WORKERS} workers (this is the slow part, ~1 hour)...", flush=True)
for f in os.listdir(ENG):
    if re.match(r"(seg\d+|tmp_seg\d+)\.mp4$", f): os.remove(os.path.join(ENG, f))
server = subprocess.Popen([PY, "-m", "http.server", "8124"], cwd=ENG, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)
try:
    done = [0]
    def one(i):
        run([NODE, "render.js", str(i)], stdout=subprocess.DEVNULL)
        done[0] += 1; print(f"   part {done[0]}/{nseg} done", flush=True)
    with ThreadPoolExecutor(WORKERS) as ex: list(ex.map(one, range(nseg)))
finally:
    server.terminate()

print("4/5 joining + adding sound...", flush=True)
with open(os.path.join(ENG, "list.txt"), "w") as f:
    for i in range(nseg): f.write(f"file seg{i:02d}.mp4\n")
run([FF, "-v", "error", "-y", "-f", "concat", "-i", "list.txt", "-c", "copy", "v_all.mp4"])
safe = re.sub(r"[^A-Za-z0-9 _-]", "", title).strip().replace(" ", "_")[:60] or "video"
out = os.path.join(OUTD, f"{datetime.datetime.now():%Y-%m-%d_%H%M}_{safe}.mp4")
run([FF, "-v", "error", "-y", "-i", "v_all.mp4", "-i", "audio.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
     "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", "-movflags", "+faststart", out])
s = json.load(open(script))
open(out[:-4] + ".txt", "w", encoding="utf-8").write(s["title"] + "\n\n" + s["description"] + "\n\n#shorts\n\nTags: " + ", ".join(s.get("tags", [])))
print("5/5 DONE ->", out)
