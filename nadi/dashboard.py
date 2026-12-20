"""A tiny web dashboard using only the standard library.

Meant to sit behind a reverse proxy (Caddy/nginx) that terminates
HTTPS, or on the clinic's own laptop. Binds localhost by default.
Defence in depth lives here too: escaping, CSRF tokens, rate
limits, size limits and security headers. See DEPLOY.md.
"""

import base64
import hashlib
import hmac
import html
import json
import os
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from .engine import assess
from .parser import parse
from .queue import Queue

LEVEL_COLOR = {"URGENT": "#c0392b", "HIGH": "#e67e22",
               "MEDIUM": "#d4ac0d", "LOW": "#27ae60"}

MAX_BODY = 16 * 1024        # a name + symptoms never needs more
MAX_NAME = 80
MAX_TEXT = 1000
MAX_PATH = 512

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="30">
<title>Nadi - clinic queue</title>
<style>
 body {{ font-family: system-ui, sans-serif; margin: 0; background: #f7f5f0;
        color: #222; }}
 header {{ background: #14532d; color: white; padding: 16px 20px; }}
 header h1 {{ margin: 0; font-size: 26px; }}
 header p {{ margin: 4px 0 0; opacity: .85; font-size: 14px; }}
 main {{ max-width: 820px; margin: 20px auto; padding: 0 14px; }}
 .card {{ background: white; border-radius: 12px; padding: 14px 18px;
         margin-bottom: 12px; box-shadow: 0 1px 4px rgba(0,0,0,.08);
         border-left: 8px solid #ccc; }}
 .card h2 {{ margin: 0 0 4px; font-size: 20px; }}
 .meta {{ color: #555; font-size: 14px; }}
 .reasons {{ margin: 8px 0 0; padding-left: 18px; font-size: 14px;
            color: #444; }}
 .badge {{ color: white; padding: 2px 10px; border-radius: 999px;
          font-size: 13px; font-weight: 600; }}
 form.add {{ background: white; border-radius: 12px; padding: 16px 18px;
            margin-bottom: 20px; box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
 input, textarea {{ width: 100%; padding: 10px; margin: 6px 0 12px;
   border: 1px solid #ccc; border-radius: 8px; font-size: 16px;
   box-sizing: border-box; }}
 button {{ background: #14532d; color: white; border: 0; padding: 10px 18px;
          border-radius: 8px; font-size: 16px; cursor: pointer; }}
 button.done {{ background: #eee; color: #333; padding: 6px 12px;
               font-size: 14px; float: right; }}
 footer {{ text-align: center; color: #777; font-size: 13px;
          padding: 18px; }}
</style></head><body>
<header><h1>Nadi</h1>
<p>Offline triage queue - sickest first, nobody forgotten.</p></header>
<main>
<form class="add" method="post" action="/add">
 <input type="hidden" name="csrf" value="{csrf}">
 <label>Patient name<input name="name" maxlength="80" required></label>
 <label>Symptoms (English / Hinglish / Telugu)
 <textarea name="text" rows="2" maxlength="1000" required
  placeholder="3 din se bukhar hai, thand lag rahi hai"></textarea></label>
 <button type="submit">Add to queue</button>
</form>
{cards}
</main>
<footer>Nadi is a triage aid, not a diagnosis.
Clinical judgement always wins.</footer>
</body></html>"""


def render_queue(queue, csrf_token=""):
    waiting = queue.waiting()
    if not waiting:
        cards = '<div class="card"><h2>Queue is empty.</h2></div>'
    else:
        parts = []
        for p in waiting:
            reasons = "".join(f"<li>{html.escape(r)}</li>"
                              for r in p["reasons"][:4])
            color = LEVEL_COLOR.get(p["level"], "#888")
            parts.append(f"""
<div class="card" style="border-left-color:{color}">
 <form method="post" action="/done/{int(p['id'])}">
  <input type="hidden" name="csrf" value="{html.escape(csrf_token)}">
  <button class="done" type="submit">Seen</button></form>
 <h2>{p['position']}. {html.escape(p['name'])}
  <span class="badge" style="background:{color}">
  [{html.escape(p['level'])}]</span></h2>
 <div class="meta">score {p['effective_score']} |
  waiting {p['waited_min']} min |
  likely: {html.escape(p['top_condition'] or '-')}</div>
 <ul class="reasons">{reasons}</ul>
</div>""")
        cards = "\n".join(parts)
    return PAGE.format(cards=cards, csrf=html.escape(csrf_token))


class RateLimiter:
    """Simple per-IP sliding window. Good enough for one clinic."""

    def __init__(self, limit, window=60):
        self.limit = limit
        self.window = window
        self.hits = {}
        self.lock = threading.Lock()

    def allow(self, key, now=None):
        now = time.monotonic() if now is None else now
        with self.lock:
            recent = [t for t in self.hits.get(key, [])
                      if now - t < self.window]
            if len(recent) >= self.limit:
                self.hits[key] = recent
                return False
            recent.append(now)
            self.hits[key] = recent
            return True


def clean(value, limit):
    # strip control characters, cap length
    value = "".join(c for c in value if c >= " " or c in "\n\t")
    return value.strip()[:limit]


def make_handler(db_path, csrf_token=None, password=None,
                 trust_proxy=False, https=False,
                 rate_limit=120, post_rate_limit=30):
    csrf_token = csrf_token or secrets.token_urlsafe(32)
    limiter = RateLimiter(rate_limit)
    post_limiter = RateLimiter(post_rate_limit)

    class Handler(BaseHTTPRequestHandler):
        timeout = 10            # slowloris: don't wait forever
        server_version = "Nadi"
        sys_version = ""

        # -- request line / header sanity (smuggling basics) --
        def parse_request(self):
            if len(self.raw_requestline) > 8192:
                self.send_error(414)
                return False
            if not super().parse_request():
                return False
            if self.request_version not in ("HTTP/1.0", "HTTP/1.1"):
                self.send_error(505)
                return False
            # duplicate Content-Length or CL + Transfer-Encoding
            # is how request smuggling starts; refuse both
            lengths = self.headers.get_all("Content-Length") or []
            if len(lengths) > 1 or (
                    lengths and self.headers.get("Transfer-Encoding")):
                self.send_error(400)
                return False
            return True

        def client_ip(self):
            if trust_proxy:
                forwarded = self.headers.get("X-Forwarded-For", "")
                if forwarded:
                    return forwarded.split(",")[0].strip()
            return self.client_address[0]

        def is_https(self):
            if https:
                return True
            return trust_proxy and self.headers.get(
                "X-Forwarded-Proto", "").lower() == "https"

        def authed(self):
            if not password:
                return True
            header = self.headers.get("Authorization", "")
            if not header.startswith("Basic "):
                return False
            try:
                decoded = base64.b64decode(header[6:]).decode()
            except Exception:
                return False
            given = decoded.split(":", 1)[-1]
            return hmac.compare_digest(
                hashlib.sha256(given.encode()).digest(),
                hashlib.sha256(password.encode()).digest())

        def do_GET(self):
            path = urlsplit(self.path).path
            if len(self.path) > MAX_PATH:
                return self._error(414)
            if path == "/healthz":
                return self._send(b'{"status": "ok"}',
                                  "application/json")
            if not limiter.allow(self.client_ip()):
                return self._error(429)
            if not self.authed():
                return self._error(401)
            queue = Queue(db_path)
            try:
                if path == "/api/queue":
                    body = json.dumps(queue.waiting()).encode()
                    self._send(body, "application/json")
                elif path == "/":
                    page = render_queue(queue, csrf_token)
                    self._send(page.encode(), "text/html; charset=utf-8")
                else:
                    self._error(404)
            finally:
                queue.close()

        def do_POST(self):
            path = urlsplit(self.path).path
            if len(self.path) > MAX_PATH:
                return self._error(414)
            if not post_limiter.allow(self.client_ip()):
                return self._error(429)
            if not self.authed():
                return self._error(401)
            ctype = self.headers.get("Content-Type", "")
            if not ctype.startswith("application/x-www-form-urlencoded"):
                return self._error(415)
            try:
                length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                return self._error(400)
            if length < 0 or length > MAX_BODY:
                return self._error(413)
            raw = self.rfile.read(length)
            try:
                form = parse_qs(raw.decode("utf-8"), max_num_fields=10)
            except (UnicodeDecodeError, ValueError):
                return self._error(400)
            token = form.get("csrf", [""])[0]
            if not hmac.compare_digest(token, csrf_token):
                return self._error(403)
            queue = Queue(db_path)
            try:
                if path == "/add":
                    name = clean(form.get("name", [""])[0], MAX_NAME)
                    text = clean(form.get("text", [""])[0], MAX_TEXT)
                    if name and text:
                        parsed = parse(text)
                        result = assess(parsed.symptoms, parsed.negated,
                                        parsed.duration_days,
                                        parsed.severity, parsed.age,
                                        parsed.sex)
                        queue.add(name, parsed, result)
                elif path.startswith("/done/"):
                    try:
                        queue.mark_done(int(path.split("/")[-1]))
                    except ValueError:
                        return self._error(400)
                else:
                    return self._error(404)
            finally:
                queue.close()
            self.send_response(303)
            self._security_headers()
            self.send_header("Location", "/")
            self.send_header("Content-Length", "0")
            self.end_headers()

        # anything else is not part of this app
        def _method_not_allowed(self):
            self._error(405)

        do_PUT = do_DELETE = do_PATCH = do_OPTIONS = _method_not_allowed

        def _security_headers(self):
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'; "
                "form-action 'self'; base-uri 'none'; "
                "frame-ancestors 'none'")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Cross-Origin-Opener-Policy", "same-origin")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header(
                "Permissions-Policy",
                "camera=(), microphone=(), geolocation=()")
            if self.is_https():
                self.send_header(
                    "Strict-Transport-Security",
                    "max-age=31536000; includeSubDomains")

        def _send(self, body, content_type):
            self.send_response(200)
            self._security_headers()
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _error(self, code):
            body = f"{code}\n".encode()
            self.send_response(code)
            self._security_headers()
            if code == 401:
                self.send_header("WWW-Authenticate",
                                 'Basic realm="Nadi", charset="UTF-8"')
            if code == 429:
                self.send_header("Retry-After", "60")
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def send_error(self, code, message=None, explain=None):
            # plain errors, no version banners, same headers
            try:
                self._error(code)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def log_message(self, *args):
            pass  # keep the terminal quiet

    return Handler


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64
    # cap concurrent connections so a flood can't eat all memory
    _slots = threading.BoundedSemaphore(32)

    def process_request(self, request, client_address):
        if not self._slots.acquire(blocking=False):
            request.close()
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self._slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._slots.release()


def serve(db_path="nadi.db", port=None, host=None):
    host = host or os.environ.get("NADI_HOST", "127.0.0.1")
    port = port or int(os.environ.get("NADI_PORT", "8000"))
    handler = make_handler(
        db_path,
        password=os.environ.get("NADI_DASHBOARD_PASSWORD") or None,
        trust_proxy=os.environ.get("NADI_TRUST_PROXY") == "1",
        https=os.environ.get("NADI_HTTPS") == "1")
    server = Server((host, port), handler)
    print(f"Nadi dashboard at http://{host}:{port}  (Ctrl+C to stop)")
    if host not in ("127.0.0.1", "localhost", "::1"):
        print("Warning: bound beyond localhost. Put HTTPS and a "
              "password (NADI_DASHBOARD_PASSWORD) in front of it.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
