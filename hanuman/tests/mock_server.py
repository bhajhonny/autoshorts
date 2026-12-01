"""Fake xAI + Gemini endpoints so the whole pipeline can be tested offline (no keys, no cost)."""
import base64, json, subprocess, threading, re, os, tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
SCRIPT = {"title": "Bal Hanuman and the Morning Broom", "hook": "Who swept the temple before dawn?",
          "description": "A tiny seva story. #hanuman #bhakti #seva #shorts", "tags": ["hanuman"],
          "scenes": [{"title": f"Scene {i}", "beat": "story", "setting": "Ancient Temple Courtyard", "narration": "Bal Hanuman sweeps with love.",
                      "dialogue": [{"speaker": "Hanuman", "line": "Jai Shri Ram!"}], "action": "He sweeps the courtyard with a small broom.",
                      "camera": "slow push-in", "duration": 4, "ambience": "temple bells", "mood": "serene"} for i in range(1, 5)]}
STATE = {"hits": {}, "polls": {}, "lock": threading.Lock(), "log": []}


_MP4_LOCK = threading.Lock()


def make_mp4():
    p = os.path.join(tempfile.gettempdir(), "mock_clip.mp4")
    with _MP4_LOCK:
      if not os.path.exists(p):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x568:rate=24:duration=2", "-f", "lavfi",
                        "-i", "sine=frequency=440:duration=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", p + ".tmp.mp4"], check=True)
        os.replace(p + ".tmp.mp4", p)
    return open(p, "rb").read()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, obj, raw=False, headers=None):
        b = obj if raw else json.dumps(obj).encode()
        self.send_response(code)
        for k, v in (headers or {}).items(): self.send_header(k, v)
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def auth(self):
        a = self.headers.get("Authorization", "").replace("Bearer ", "") or self.headers.get("x-goog-api-key", "")
        return a

    def body(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n) or b"{}")

    def hit(self, tag):
        a = self.auth()
        with STATE["lock"]:
            STATE["hits"][(tag, a)] = STATE["hits"].get((tag, a), 0) + 1
            STATE["log"].append((tag, a))
            return STATE["hits"][(tag, a)]

    def do_POST(self):
        p, b, a = self.path, self.body(), self.auth()
        if a.endswith("BAD"):
            return self.send(401, {"error": "bad key"})
        if p == "/v1/chat/completions":
            self.hit("grok_text"); return self.send(200, {"choices": [{"message": {"content": json.dumps(SCRIPT)}}]})
        if p == "/v1/images/generations":
            self.hit("grok_image"); assert b["aspect_ratio"]; return self.send(200, {"data": [{"b64_json": base64.b64encode(PNG).decode()}]})
        if p == "/v1/videos/generations":
            n = self.hit("grok_video")
            if a == "xai-ONE" and n == 1:      # first account hits its rate limit once -> must rotate to xai-TWO
                return self.send(429, {"error": "rate limit"}, headers={"Retry-After": "1"})
            assert "reference_images" in b and b["duration"] <= 15
            rid = f"req-{len(STATE['polls'])}-{a}"; STATE["polls"][rid] = 0
            return self.send(200, {"request_id": rid})
        if re.match(r"/v1beta/models/.+:generateContent", p):
            self.hit("gem_text"); return self.send(200, {"candidates": [{"content": {"parts": [{"text": json.dumps(SCRIPT)}]}}]})
        if p == "/v1beta/interactions":
            self.hit("gem_video")
            assert b["response_format"]["type"] == "video" and "model" in b
            return self.send(200, {"id": "v1_abc", "status": "completed", "steps": [{"type": "model_output", "content": [
                {"type": "video", "mime_type": "video/mp4", "uri": f"http://127.0.0.1:{self.server.server_port}/v1beta/files/f123:download?alt=media"}]}]})
        self.send(404, {})

    def do_GET(self):
        p = self.path
        m = re.match(r"/v1/videos/(.+)", p)
        if m:
            rid = m.group(1); STATE["polls"][rid] += 1
            if STATE["polls"][rid] < 3: return self.send(200, {"status": "pending"})
            return self.send(200, {"status": "done", "video": {"url": f"http://127.0.0.1:{self.server.server_port}/dl.mp4", "duration": 4, "respect_moderation": True}})
        if p == "/dl.mp4": return self.send(200, make_mp4(), raw=True)
        if p == "/v1beta/files/f123":
            STATE["polls"]["f123"] = STATE["polls"].get("f123", 0) + 1
            return self.send(200, {"state": "PROCESSING" if STATE["polls"]["f123"] < 2 else "ACTIVE"})
        if p.startswith("/v1beta/files/f123:download"): return self.send(200, make_mp4(), raw=True)
        self.send(404, {})


def start():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv
