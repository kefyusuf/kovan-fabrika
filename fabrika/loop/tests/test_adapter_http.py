"""HTTP adapter tests — with a local fake server (no external network)."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import ClassVar

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from adapter_http import AdapterError, HttpAdapter
from runner import ChangeClass, Task


def _task():
    return Task("T1", "sinir hatasi", ChangeClass.C2, touches=("src/sicaklik.py",))


class _Handler(BaseHTTPRequestHandler):
    mode = "ok"
    last_body: ClassVar[dict] = {}

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        try:
            _Handler.last_body = json.loads(raw.decode("utf-8"))
        except Exception:
            _Handler.last_body = {}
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

    def _son_kullanici_mesaji(self) -> str:
        messages = _Handler.last_body.get("messages", [])
        return next(m["content"] for m in messages if m["role"] == "user")

    def test_prompt_includes_touched_file_contents(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            (repo / "src").mkdir(parents=True)
            (repo / "src" / "sicaklik.py").write_text(
                "SENTINEL_ICERIK = 42\n", encoding="utf-8"
            )
            adapter = HttpAdapter(
                f"http://127.0.0.1:{self.port}", "anahtar", "m", repo=repo
            )
            adapter.propose(_task(), 1)
            icerik = self._son_kullanici_mesaji()
            system = next(
                m["content"] for m in _Handler.last_body["messages"] if m["role"] == "system"
            )
            self.assertIn("--- a/<dosya>", system)
            self.assertIn("import satirlarini da guncelle", system)
            self.assertIn("@@ -3,3 +3,3 @@", system)
            self.assertIn("+    return x + 2", system)
            self.assertGreaterEqual(int(_Handler.last_body["max_tokens"]), 4096)
            self.assertIn("SENTINEL_ICERIK = 42", icerik)
            self.assertIn("   1 | SENTINEL_ICERIK = 42", icerik)
            self.assertIn("src/sicaklik.py", icerik)

    def test_prompt_context_bounded_and_skips_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            (repo / "src").mkdir(parents=True)
            (repo / "src" / "sicaklik.py").write_text("x" * 30000, encoding="utf-8")
            adapter = HttpAdapter(
                f"http://127.0.0.1:{self.port}", "anahtar", "m", repo=repo
            )
            task = Task(
                "T2", "buyuk dosya", ChangeClass.C2,
                touches=("src/sicaklik.py", "yok/olmayan.py"),
            )
            adapter.propose(task, 1)
            icerik = self._son_kullanici_mesaji()
            self.assertLess(len(icerik), 16000)
            self.assertIn("kesildi", icerik)
            self.assertNotIn("yok/olmayan.py ---", icerik)

    def test_recount_fixes_wrong_hunk_counts(self):
        from adapter_http import recount_hunks

        wrong = (
            "--- a/sicaklik.py\n+++ b/sicaklik.py\n@@ -35 +36 @@\n"
            " # muhafaza: eval v1\n"
            " \n"
            "-def istatistik(degerler):\n"
            "+def istatistik(degerler):\n"
            "+    return 1\n"
        )
        fixed = recount_hunks(wrong)
        self.assertIn("@@ -35,3 +35,4 @@", fixed)
        self.assertIn("-def istatistik(degerler):", fixed)
        self.assertIn("+    return 1", fixed)

    def test_recount_preserves_correct_diff(self):
        from adapter_http import recount_hunks

        good = (
            "--- a/x.py\n+++ b/x.py\n@@ -1,2 +1,2 @@ def f():\n"
            " a\n"
            "-b\n"
            "+c\n"
        )
        self.assertEqual(recount_hunks(good), good)

    def test_recount_multiple_hunks_and_no_newline_marker(self):
        from adapter_http import recount_hunks

        diff = (
            "diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n"
            "@@ -1,1 +1,1 @@\n-a\n+b\n"
            "@@ -9,9 +9,9 @@\n c\n-d\n+e\n\\ No newline at end of file\n"
            "diff --git a/y.py b/y.py\n--- a/y.py\n+++ b/y.py\n"
            "@@ -1,1 +1,2 @@\n x\n+y\n"
        )
        fixed = recount_hunks(diff)
        self.assertIn("@@ -1,1 +1,1 @@", fixed)
        self.assertIn("@@ -9,2 +9,2 @@", fixed)
        self.assertIn("@@ -1,1 +1,2 @@", fixed)

    def test_recount_counts_blank_context_lines(self):
        from adapter_http import recount_hunks

        diff = (
            "--- a/x.py\n+++ b/x.py\n@@ -1,9 +1,9 @@\n"
            " a\n"
            "\n"
            "-b\n"
            "+c\n"
            " d\n"
        )
        fixed = recount_hunks(diff)
        self.assertIn("@@ -1,4 +1,4 @@", fixed)

    def test_recount_relocates_wrong_starts_via_repo(self):
        from adapter_http import recount_hunks

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "x.py").write_text("l1\nl2\nl3\nl4\nl5\n", encoding="utf-8")
            diff = (
                "--- a/x.py\n+++ b/x.py\n@@ -10,2 +10,2 @@\n"
                " l3\n"
                "-l4\n"
                "+NEW\n"
            )
            fixed = recount_hunks(diff, repo=repo)
            self.assertIn("@@ -3,2 +3,2 @@", fixed)

    def test_recount_relocation_uses_cumulative_delta(self):
        from adapter_http import recount_hunks

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "x.py").write_text("l1\nl2\nl3\nl4\nl5\nl6\n", encoding="utf-8")
            diff = (
                "--- a/x.py\n+++ b/x.py\n"
                "@@ -99,1 +99,3 @@\n"
                " l2\n"
                "+a\n"
                "+b\n"
                "@@ -99,1 +99,1 @@\n"
                " l5\n"
            )
            fixed = recount_hunks(diff, repo=repo)
            self.assertIn("@@ -2,1 +2,3 @@", fixed)
            # second hunk: old start relocated to line 5, new start = 5 + delta(2)
            self.assertIn("@@ -5,1 +7,1 @@", fixed)

    def test_recount_keeps_starts_when_sequence_not_found(self):
        from adapter_http import recount_hunks

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "x.py").write_text("l1\nl2\n", encoding="utf-8")
            diff = (
                "--- a/x.py\n+++ b/x.py\n@@ -10,2 +10,2 @@\n"
                " olmayan\n"
                "-satir\n"
                "+yeni\n"
            )
            fixed = recount_hunks(diff, repo=repo)
            self.assertIn("@@ -10,2 +10,2 @@", fixed)

    def test_recount_rebuilds_missing_new_side(self):
        from adapter_http import recount_hunks

        diff = (
            "--- a/x.py\n+++ b/x.py\n@@ -10,3 @@ def f():\n"
            " a\n"
            "-b\n"
            "+c\n"
            "+d\n"
        )
        fixed = recount_hunks(diff)
        self.assertIn("@@ -10,2 +10,3 @@ def f():", fixed)

    def test_missing_server_fails_closed(self):
        adapter = HttpAdapter("http://127.0.0.1:1", "anahtar", "m", timeout=2)
        with self.assertRaises(AdapterError):
            adapter.propose(_task(), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
