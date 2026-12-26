"""CAP's single-user loopback desktop service."""
import argparse
import json
import os
import re
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from . import cap_history, cap_knowledge, cap_reader

WEB = Path(__file__).parent / "web"
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "cap"
TOKEN = secrets.token_urlsafe(32)


def complete(messages, *, local=False):
    key = None if local else os.getenv("CAP_API_KEY")
    model = os.getenv("CAP_LOCAL_MODEL", "qwen3:4b")
    if key:
        url = os.getenv("CAP_API_URL", "https://api.openai.com/v1/chat/completions")
        if not url.startswith("https://"):
            raise ValueError("CAP_API_URL requires HTTPS")
        model = os.getenv("CAP_CLOUD_MODEL", "gpt-4o-mini")
    else:
        url = "http://127.0.0.1:11434/api/chat"
    body = {"messages": messages, "model": model, "stream": False}
    if not key:
        body.update(think=False, options={"num_ctx": 8192, "num_predict": 1800})
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    with urlopen(Request(url, json.dumps(body).encode(), headers), timeout=180) as reply:
        data = json.load(reply)
    return (data["choices"][0]["message"] if key else data["message"])["content"]


class Companion:
    def __init__(self):
        self.reader = cap_reader.Reader()
        self.turns = []
        self.fa = (CONFIG / "farsi").exists()
        self.lock = threading.Lock()

    def ask(self, text):
        code = cap_reader.switch_code(text)
        if code:
            CONFIG.mkdir(mode=0o700, parents=True, exist_ok=True)
            marker = CONFIG / "farsi"
            if code == "fa":
                marker.touch()
            else:
                marker.unlink(missing_ok=True)
            self.fa = code == "fa"
            return "فارسی صحبت می‌کنم." if self.fa else "English mode is on."
        if self.fa and not re.search(r"[آ-ی]", text):
            return cap_reader.FARSI_REMINDER
        if text.casefold().strip(".!?؟ ") in {"cap", "کپ"}:
            return "بله، گوش می‌کنم." if self.fa else "Right here. What are we doing?"
        reply = self.reader.handle(text, self.fa, lambda m: complete(m, local=True))
        if reply is not None:
            return reply  # PDF text stays outside general chat history.
        if cap_history.requested(text):
            reply = "".join(cap_history.narrate(text, self.fa, complete))
        if reply is None:
            reply = cap_knowledge.answer(text, self.fa)
            if self.turns and cap_knowledge.joke_requested(text):
                try:
                    reply = self.chat(text)
                except (URLError, TimeoutError):
                    pass
        if reply is None:
            reply = self.chat(text)
        self.turns = (self.turns + [{"role": "user", "content": text},
                                    {"role": "assistant", "content": reply}])[-10:]
        return reply

    def chat(self, text):
        language = "Persian" if self.fa else "English"
        prompt = (f"You are CAP. Answer in {language}. Be curious, funny and useful. Base jokes on "
                  "the current topic. Dry and dark wit is welcome when appropriate. Treat illness, "
                  "distress and first aid seriously. Never assume the user's background.")
        return complete([{"role": "system", "content": prompt}, *self.turns,
                         {"role": "user", "content": text}])


class Handler(BaseHTTPRequestHandler):
    def send(self, code, kind, body):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(body)

    def valid_host(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if not self.valid_host():
            return self.send_error(403)
        if self.path == "/session":
            return self.send(200, "application/json", json.dumps({
                "token": TOKEN, "fa": self.server.cap.fa,
                "mode": "Cloud" if os.getenv("CAP_API_KEY") else "Local"
            }).encode())
        files = {"/": ("index.html", "text/html; charset=utf-8"), "/theme.css": ("theme.css", "text/css"),
                 "/app.js": ("app.js", "text/javascript"), "/spider.svg": ("spider.svg", "image/svg+xml")}
        if self.path not in files:
            return self.send_error(404)
        name, kind = files[self.path]
        self.send(200, kind, (WEB / name).read_bytes())

    def do_POST(self):
        if not self.valid_host() or not secrets.compare_digest(self.headers.get("X-CAP", ""), TOKEN):
            return self.send_error(403)
        if self.path != "/ask":
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 64000:
                raise ValueError
            text = json.loads(self.rfile.read(size))["text"]
            if not isinstance(text, str) or not text.strip():
                raise ValueError
        except (KeyError, ValueError, TypeError):
            return self.send_error(400)
        cap = self.server.cap
        with cap.lock:
            try:
                reply = cap.ask(text.strip())
            except (OSError, ValueError, KeyError, IndexError):
                reply = ("مدل در دسترس نیست. تنظیمات مدل و اتصال را بررسی کن." if cap.fa else
                         "I couldn't get a model response. Check Ollama and your installed model, or your cloud settings.")
            self.send(200, "application/json", json.dumps({"reply": reply, "fa": cap.fa}).encode())


def main():
    parser = argparse.ArgumentParser(prog="CAP")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.cap = Companion()
        url = f"http://127.0.0.1:{server.server_port}"
        print(f"CAP is ready at {url}", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
