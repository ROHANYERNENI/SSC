import http.client
import os
import subprocess
import threading
import unittest
import urllib.parse

from nadi.dashboard import Server, make_handler, render_queue
from nadi.engine import assess
from nadi.parser import parse
from nadi.queue import Queue

ROOT = os.path.join(os.path.dirname(__file__), "..")


class EmojiFreeTest(unittest.TestCase):
    def test_no_emoji_or_non_ascii_in_tracked_files(self):
        # plain ASCII everywhere, so no emoji can sneak back in
        try:
            files = subprocess.check_output(
                ["git", "ls-files"], cwd=ROOT, text=True).splitlines()
        except Exception:
            files = []
            for base, dirs, names in os.walk(ROOT):
                dirs[:] = [d for d in dirs
                           if d not in (".git", "__pycache__")]
                files += [os.path.relpath(os.path.join(base, n), ROOT)
                          for n in names]
        offenders = []
        for name in files:
            with open(os.path.join(ROOT, name), "rb") as f:
                data = f.read()
            if any(byte > 127 for byte in data):
                offenders.append(name)
        self.assertEqual(offenders, [])


class DashboardSecurityTest(unittest.TestCase):
    def setUp(self):
        self.db = os.path.join(ROOT, "test_security.db")
        if os.path.exists(self.db):
            os.remove(self.db)
        handler = make_handler(self.db, csrf_token="test-token",
                               rate_limit=5, post_rate_limit=3)
        self.server = Server(("127.0.0.1", 0), handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(
            target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        if os.path.exists(self.db):
            os.remove(self.db)

    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port,
                                          timeout=5)
        conn.request(method, path, body=body, headers=headers or {})
        resp = conn.getresponse()
        data = resp.read().decode()
        conn.close()
        return resp, data

    def post_form(self, path, fields):
        return self.request(
            "POST", path, urllib.parse.urlencode(fields),
            {"Content-Type": "application/x-www-form-urlencoded"})

    def test_security_headers_and_health(self):
        resp, body = self.request("GET", "/healthz")
        self.assertEqual(resp.status, 200)
        self.assertIn('"ok"', body)
        resp, _ = self.request("GET", "/")
        self.assertEqual(resp.status, 200)
        self.assertIn("frame-ancestors 'none'",
                      resp.getheader("Content-Security-Policy"))
        self.assertEqual(resp.getheader("X-Content-Type-Options"),
                         "nosniff")
        self.assertEqual(resp.getheader("X-Frame-Options"), "DENY")
        self.assertEqual(resp.getheader("Referrer-Policy"), "no-referrer")
        self.assertEqual(resp.getheader("Cache-Control"), "no-store")

    def test_xss_name_is_escaped(self):
        resp, _ = self.post_form("/add", {
            "csrf": "test-token",
            "name": "<script>alert(1)</script>",
            "text": "bukhar hai"})
        self.assertEqual(resp.status, 303)
        _, body = self.request("GET", "/")
        self.assertNotIn("<script>alert(1)</script>", body)
        self.assertIn("&lt;script&gt;", body)

    def test_csrf_token_required(self):
        resp, _ = self.post_form("/add", {
            "name": "Mallory", "text": "bukhar hai"})
        self.assertEqual(resp.status, 403)
        resp, _ = self.post_form("/add", {
            "csrf": "wrong", "name": "Mallory", "text": "bukhar hai"})
        self.assertEqual(resp.status, 403)

    def test_oversized_body_rejected(self):
        resp, _ = self.post_form("/add", {
            "csrf": "test-token", "name": "Big",
            "text": "x" * 20000})
        self.assertEqual(resp.status, 413)

    def test_rate_limit(self):
        codes = [self.request("GET", "/")[0].status for _ in range(7)]
        self.assertIn(429, codes)

    def test_sql_injection_stored_safely(self):
        evil = "Robert'); DROP TABLE patients;--"
        resp, _ = self.post_form("/add", {
            "csrf": "test-token", "name": evil, "text": "bukhar hai"})
        self.assertEqual(resp.status, 303)
        queue = Queue(self.db)
        waiting = queue.waiting()   # table still exists
        queue.close()
        self.assertEqual(waiting[0]["name"], evil)


class RenderTest(unittest.TestCase):
    def test_render_escapes_and_labels(self):
        queue = Queue(":memory:")
        parsed = parse("seene me dard, saans phool raha hai")
        result = assess(parsed.symptoms, parsed.negated,
                        parsed.duration_days, parsed.severity,
                        parsed.age, parsed.sex)
        queue.add("<b>Ramesh</b>", parsed, result)
        page = render_queue(queue, "tok")
        self.assertIn("&lt;b&gt;Ramesh&lt;/b&gt;", page)
        self.assertIn("[URGENT]", page)
        queue.close()


if __name__ == "__main__":
    unittest.main()
