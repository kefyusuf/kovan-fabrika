"""HTTP adapter tests — with a local fake server (no external network)."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from adapter_http import AdapterError, HttpAdapter  # noqa: E402
from runner import ChangeClass, Task  # noqa: E402


def _task():
    return Task("T1", "sinir hatasi", ChangeClass.C2, touches=("src/sicaklik.py",))


class _Handler(BaseHTTPRequestHandler):
    mode = "ok"

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        self.rfile.read(length)
        if _Handler.mode == "hata":
            self.send_response(500)
            self.end_headers()
            self.wfile.write(b"boom")
            return
        if _Handler.mode == "bozuk":
            body = json.dumps({"choices": [{"message": {"content": "selam, JSON yok"}}]}).encode()
        else:
            payload = json.dumps({"diff": "--- a/src/sicaklik.py", "not": "sinir duzeltildi"})
            body = json.dumps({"choices": [{"message": {"content": payload}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), _Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def test_egress_record_is_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            egress = Path(tmp) / "egress.jsonl"
            adapter = HttpAdapter(
                f"http://127.0.0.1:{self.port}", "anahtar", "m", egress_log=egress
            )
            adapter.propose(_task(), 1)
            records = [json.loads(s) for s in egress.read_text(encoding="utf-8").splitlines() if s]
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["sonuc"], "ok")
            self.assertIn("127.0.0.1", records[0]["host"])

    def test_ok_response_produces_diff(self):
        adapter = HttpAdapter(f"http://127.0.0.1:{self.port}", "anahtar", "m")
        candidate = adapter.propose(_task(), 1)
        self.assertTrue(candidate.diff.startswith("---"))
        self.assertNotIn("tests", candidate.signals)  # signals never come FROM the model

    def test_malformed_response_raises_adapter_error(self):
        _Handler.mode = "bozuk"
        adapter = HttpAdapter(f"http://127.0.0.1:{self.port}", "anahtar", "m", timeout=5)
        with self.assertRaises(AdapterError):
            adapter.propose(_task(), 1)
        _Handler.mode = "ok"

    def test_server_error_raises_after_two_attempts(self):
        _Handler.mode = "hata"
        adapter = HttpAdapter(f"http://127.0.0.1:{self.port}", "anahtar", "m", timeout=5)
        with self.assertRaises(AdapterError):
            adapter.propose(_task(), 1)
        _Handler.mode = "ok"

    def test_missing_server_fails_closed(self):
        adapter = HttpAdapter("http://127.0.0.1:1", "anahtar", "m", timeout=2)
        with self.assertRaises(AdapterError):
            adapter.propose(_task(), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
