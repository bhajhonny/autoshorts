"""Tiny local web UI (stdlib only):  python -m hanuman web   ->  http://127.0.0.1:8787
Keys are read from environment variables on the server; they are never typed into or sent to the browser."""
import json, mimetypes, os, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote

from . import studio

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Hanuman Video & Script Studio</title>
<style>
:root{--cream:#fff7e6;--gold:#c8891a;--red:#b3261e;--ink:#3a2a12}
body{font:16px system-ui,sans-serif;background:var(--cream);color:var(--ink);margin:0;padding:16px;max-width:880px;margin:auto}
h1{color:var(--red);margin:.2em 0}small{color:#7a6340}
form{display:grid;gap:10px;background:#fff;border:2px solid var(--gold);border-radius:14px;padding:16px}
label{display:grid;gap:4px;font-weight:600}input,select,textarea{font:inherit;padding:8px;border:1px solid #d9c08a;border-radius:8px}
.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
button{background:var(--red);color:#fff;border:0;border-radius:10px;padding:12px;font:inherit;font-weight:700;cursor:pointer}
.card{background:#fff;border:1px solid #e6d3a3;border-radius:12px;padding:12px;margin-top:12px}
.st{font-weight:700}.done{color:#1b7a3a}.failed{color:var(--red)}video{max-width:100%;max-height:360px;border-radius:8px}
</style>
<h1>🚩 Hanuman Video &amp; Script Studio</h1><small>Bal Hanuman · temples &amp; sacred places · Grok + Gemini</small>
<form id=f>
<label>Topic / Story<textarea name=topic rows=3 required placeholder="Bal Hanuman sweeps the temple courtyard before Ram's aarti"></textarea></label>
<div class=row>
<label>Spiritual location<input name=location list=locs value="Ancient Temple Courtyard"></label>
<datalist id=locs><option>Ancient Temple Courtyard<option>Morning River Ghat<option>Sacred Mountain Sanctuary<option>Temple Sanctum<option>Himalayan Grove</datalist>
<label>Aspect ratio<select name=aspect><option>9:16<option>16:9</select></label>
<label>Clip duration (s)<input name=duration type=number min=3 max=15 value=8></label>
<label>Provider<select name=provider><option value=hybrid>hybrid (Grok + Gemini)<option value=grok>grok<option value=gemini>gemini</select></label>
</div><div class=row>
<label>Scenes<input name=scenes type=number min=1 max=30 value=4></label>
<label>Language<select name=lang><option value=hi>Hindi<option value=en>English</select></label>
<label>Resolution<select name=resolution><option>720p<option>1080p<option>480p</select></label>
<label>Narration<select name=speech><option value=0>ambience only<option value=1>model speaks</select></label>
</div><button>Generate script + clips</button></form>
<div id=out></div>
<script>
let id=null,t=null;const out=document.getElementById('out');
document.getElementById('f').onsubmit=async e=>{e.preventDefault();const d=Object.fromEntries(new FormData(e.target));
 d.duration=+d.duration;d.scenes=+d.scenes;d.speech=d.speech==='1';
 const r=await fetch('/api/run',{method:'POST',body:JSON.stringify(d)});const j=await r.json();id=j.id;clearInterval(t);t=setInterval(poll,3000);poll()};
async function poll(){const r=await fetch('/api/status?id='+encodeURIComponent(id));if(!r.ok)return;const m=await r.json();
 let h=`<div class=card><span class="st ${m.status}">${m.status}</span> ${m.title||''} ${m.error?'<br>'+m.error:''}`+
 (m.final?`<br><video controls src="/runs/${id}/${m.final}"></video>`:'')+'</div>';
 for(const s of m.scenes||[]){h+=`<div class=card><b>Scene ${s.id}: ${s.title}</b> · <span class="st ${s.status}">${s.status}</span> ${s.provider||''}`+
  (s.error?`<br><small>${s.error}</small>`:'')+(s.clip?`<br><video controls src="/runs/${id}/${s.clip}"></video>`:'')+'</div>'}
 out.innerHTML=h;if(['done','failed','partial'].includes(m.status))clearInterval(t)}
</script>"""


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):  # quiet
        pass

    def _send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b))); self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            return self._send(200, PAGE, "text/html; charset=utf-8")
        if u.path == "/api/status":
            rid = os.path.basename(parse_qs(u.query).get("id", [""])[0])
            p = os.path.join(studio.OUT_ROOT, rid, "manifest.json")
            return self._send(200, open(p, "rb").read()) if rid and os.path.exists(p) else self._send(404, "{}")
        if u.path.startswith("/runs/"):
            root = os.path.realpath(studio.OUT_ROOT)
            p = os.path.realpath(os.path.join(root, unquote(u.path[6:])))
            if p.startswith(root + os.sep) and os.path.isfile(p):
                return self._send(200, open(p, "rb").read(), mimetypes.guess_type(p)[0] or "application/octet-stream")
        self._send(404, "{}")

    def do_POST(self):
        if self.path != "/api/run":
            return self._send(404, "{}")
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            cfg = studio.Config(topic=d["topic"], location=d.get("location", "Ancient Temple Courtyard"), aspect=d.get("aspect", "9:16"),
                                duration=int(d.get("duration", 8)), provider=d.get("provider", "hybrid"), scenes=int(d.get("scenes", 4)),
                                lang=d.get("lang", "hi"), resolution=d.get("resolution", "720p"), speech=bool(d.get("speech", False)))
            studio.validate(cfg)
        except (KeyError, ValueError, AssertionError, json.JSONDecodeError) as e:
            return self._send(400, json.dumps({"error": str(e)}))
        import datetime
        run_dir = os.path.join(studio.OUT_ROOT, f"{datetime.datetime.now():%Y-%m-%d_%H%M%S}_{studio.slug(cfg.topic)}")
        threading.Thread(target=lambda: _safe_run(cfg, run_dir), daemon=True).start()
        self._send(200, json.dumps({"id": os.path.basename(run_dir)}))


_run_lock = threading.Lock()   # logging handlers are process-wide, so run one job at a time (scenes inside a job are parallel)


def _safe_run(cfg, run_dir):
    with _run_lock:
        try:
            studio.run(cfg, run_dir=run_dir)
        except BaseException as e:
            mp = os.path.join(run_dir, "manifest.json")      # e.g. missing API keys fail before the manifest exists
            if not os.path.exists(mp):
                os.makedirs(run_dir, exist_ok=True)
                json.dump({"status": "failed", "error": str(e), "scenes": []}, open(mp, "w"))


def serve(port=8787):
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    print(f"Hanuman Studio UI: http://127.0.0.1:{port}  (Ctrl+C to stop)")
    srv.serve_forever()


if __name__ == "__main__":
    serve()
