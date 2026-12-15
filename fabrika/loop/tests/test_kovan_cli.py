"""KOVAN CLI uçtan uca testleri."""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import kovan
from runner import Ledger

BACKLOG = Path(__file__).resolve().parent.parent / "sample-backlog.yaml"
ORENEK_REPO = Path(__file__).resolve().parent.parent / "ornek-repo"
EVAL_SET = Path(__file__).resolve().parent.parent / "eval_set" / "sicaklik-v1.jsonl"

MODEL_DIFF = (
    "--- a/sicaklik.py\n+++ b/sicaklik.py\n@@ -4,2 +4,2 @@\n"
    " def celsius_fahrenheit(c: float) -> float:\n"
    "-    return c * 9 / 5 + 32\n"
    "+    return c * 9 / 5 + 32 # stub yorum\n"
)


def _stub_handler(payload_content: str):
    class _H(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            self.rfile.read(length)
            body = json.dumps(
                {"choices": [{"message": {"content": payload_content}}]}
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    return _H


def _stub_server(payload_content: str) -> tuple[HTTPServer, str]:
    server = HTTPServer(("127.0.0.1", 0), _stub_handler(payload_content))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def calistir(*argv: str) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        kod = kovan.main(list(argv))
    return kod, buf.getvalue()


class PlanTest(unittest.TestCase):
    def test_kapasiteye_gore_kabul(self):
        kod, cikti = calistir("plan", "--backlog", str(BACKLOG), "--hours", "3")
        self.assertEqual(kod, 0)
        self.assertIn("K-101", cikti)
        self.assertIn("K-104", cikti)  # ertelenen
        self.assertIn("K-108", cikti)  # insan kuyruğu
        self.assertIn("ertelenen", cikti.lower())

    def test_dusuk_kapasite_az_is_alir(self):
        _, tam = calistir("plan", "--backlog", str(BACKLOG), "--hours", "3")
        _, az = calistir("plan", "--backlog", str(BACKLOG), "--hours", "0.5")
        self.assertNotEqual(tam, az)


class RunTest(unittest.TestCase):
    def _run(self, tmp: str, run_id: str) -> Path:
        kod, _ = calistir("run", "--backlog", str(BACKLOG), "--out", tmp, "--run-id", run_id)
        self.assertEqual(kod, 0)
        return Path(tmp) / run_id

    def test_uctan_uca_kanit_uretir(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = self._run(tmp, "t1")
            for ad in ("ledger.jsonl", "ozet.json", "rapor.md", "state.json"):
                self.assertTrue((run / ad).exists(), ad)

            ok, kayit, neden = Ledger(run / "ledger.jsonl").verify()
            self.assertTrue(ok, neden)
            self.assertGreater(kayit, 0)

            ozet = json.loads((run / "ozet.json").read_text(encoding="utf-8"))
            self.assertEqual(ozet["insan_kuyrugu"], ["K-108"])
            self.assertNotIn("K-108", ozet["kabul"])
            self.assertGreaterEqual(len(ozet["kabul"]), 3)
            self.assertTrue(ozet["defter"]["ok"])

    def test_kanarya_yalnizca_n_is_kosturur(self):
        with tempfile.TemporaryDirectory() as tmp:
            kod, _ = calistir(
                "run", "--backlog", str(BACKLOG), "--out", tmp, "--run-id", "k1", "--canary", "2"
            )
            self.assertEqual(kod, 0)
            ozet = json.loads((Path(tmp) / "k1" / "ozet.json").read_text(encoding="utf-8"))
            self.assertEqual(len(ozet["kabul"]), 2)
            self.assertLessEqual(ozet["accepted"], 2)
            rapor = (Path(tmp) / "k1" / "rapor.md").read_text(encoding="utf-8")
            self.assertIn("KANARYA", rapor)

    def test_yapilandirma_saat_uygulanir(self):
        with tempfile.TemporaryDirectory() as tmp:
            yol = Path(tmp) / "user.yaml"
            yol.write_text("hours: 1.5\n", encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                kod = kovan.main(
                    ["--config", str(yol), "plan", "--backlog", str(BACKLOG)]
                )
            self.assertEqual(kod, 0)
            self.assertIn("1.5 saat", buf.getvalue())

    def test_cli_yapilandirmayi_ezer(self):
        with tempfile.TemporaryDirectory() as tmp:
            yol = Path(tmp) / "user.yaml"
            yol.write_text("hours: 1.5\n", encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                kovan.main(
                    [
                        "--config", str(yol), "plan",
                        "--backlog", str(BACKLOG), "--hours", "3.0",
                    ]
                )
            self.assertIn("3.0 saat", buf.getvalue())

    def test_bozuk_yapilandirma_uyari_verir_ve_devam_eder(self):
        with tempfile.TemporaryDirectory() as tmp:
            yol = Path(tmp) / "user.yaml"
            yol.write_text("hours: [bozuk", encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                kod = kovan.main(
                    ["--config", str(yol), "plan", "--backlog", str(BACKLOG)]
                )
            self.assertEqual(kod, 0)
            self.assertIn("UYARI", buf.getvalue())
            self.assertIn("3.0 saat", buf.getvalue())

    def test_tamamlanan_atlanir_ve_yazilir(self):
        with tempfile.TemporaryDirectory() as tmp:
            durum = Path(tmp) / "tamamlanan.jsonl"
            durum.write_text(json.dumps({"id": "K-101"}) + "\n", encoding="utf-8")
            kod, _ = calistir(
                "run", "--backlog", str(BACKLOG), "--out", tmp,
                "--run-id", "t1", "--completed", str(durum),
            )
            self.assertEqual(kod, 0)
            ozet = json.loads((Path(tmp) / "t1" / "ozet.json").read_text(encoding="utf-8"))
            self.assertNotIn("K-101", ozet["kabul"])
            self.assertEqual(ozet["tamamlanan_atlandi"], 1)
            kayitlar = {json.loads(s)["id"] for s in durum.read_text(encoding="utf-8").splitlines() if s}
            self.assertIn("K-102", kayitlar)  # kabul edilenler kayda geçti

    def test_bloklanan_tamamlanmaz(self):
        """Politika ihlali 'tamamlandı' sayılmaz: tekrar eden ihlal trendi korunur."""
        with tempfile.TemporaryDirectory() as tmp:
            durum = Path(tmp) / "tamamlanan.jsonl"
            kod, _ = calistir(
                "run", "--backlog", str(BACKLOG), "--out", tmp,
                "--run-id", "t2", "--completed", str(durum),
            )
            self.assertEqual(kod, 0)
            kayitlar = {json.loads(s)["id"] for s in durum.read_text(encoding="utf-8").splitlines() if s}
            self.assertNotIn("K-107", kayitlar)  # sır okuma isteği bloklandı → kayda girmez
            self.assertIn("K-102", kayitlar)     # kabul edilenler girer

    def test_hepsi_tamamlanmis_is_kalmadi(self):
        with tempfile.TemporaryDirectory() as tmp:
            durum = Path(tmp) / "tamamlanan.jsonl"
            tum_idler = ["K-101", "K-102", "K-103", "K-104", "K-105", "K-106", "K-107", "K-108"]
            durum.write_text(
                "\n".join(json.dumps({"id": i}) for i in tum_idler) + "\n",
                encoding="utf-8",
            )
            kod, _ = calistir(
                "run", "--backlog", str(BACKLOG), "--out", tmp,
                "--run-id", "t3", "--completed", str(durum),
            )
            self.assertEqual(kod, 0)
            ozet = json.loads((Path(tmp) / "t3" / "ozet.json").read_text(encoding="utf-8"))
            self.assertEqual(ozet["accepted"], 0)

    def test_run_emits_sbom_from_lockfile(self):
        with tempfile.TemporaryDirectory() as tmp:
            mini = Path(tmp) / "mini"
            mini.mkdir()
            (mini / "app.py").write_text("import yaml\n", encoding="utf-8")
            (mini / "requirements.lock").write_text(
                "pyyaml==9.9.9 \\\n    --hash=sha256:00c1e7\n",
                encoding="utf-8",
            )
            kod, _ = calistir(
                "run", "--backlog", str(BACKLOG), "--out", tmp,
                "--run-id", "sbomlu", "--repo", str(mini),
            )
            self.assertEqual(kod, 0)
            doc = json.loads(
                (Path(tmp) / "sbomlu" / "sbom.json").read_text(encoding="utf-8")
            )
            pkg = next(p for p in doc["packages"] if p["name"] == "pyyaml")
            self.assertEqual(pkg["versionInfo"], "9.9.9")

    def test_politika_ihlali_bloklanir(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = self._run(tmp, "t2")
            rapor = (run / "rapor.md").read_text(encoding="utf-8")
            self.assertIn("politika ihlali", rapor)
            self.assertIn(".secrets/", rapor)

    def test_ayni_girdi_ayni_karar(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = self._run(tmp, "a")
            b = self._run(tmp, "b")
            oa = json.loads((a / "ozet.json").read_text(encoding="utf-8"))
            ob = json.loads((b / "ozet.json").read_text(encoding="utf-8"))
            self.assertEqual(oa["accepted"], ob["accepted"])
            self.assertEqual(oa["blocked"], ob["blocked"])

    def test_defter_dogrulama_komutu(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = self._run(tmp, "t3")
            kod, cikti = calistir("verify", "--run", str(run))
            self.assertEqual(kod, 0)
            self.assertIn("OK", cikti)


class DependencyLifecycleTest(unittest.TestCase):
    """Issue #1: admitted != runnable != gate-accepted != delivered."""

    def _backlog(self, tmp: str, body: str) -> Path:
        yol = Path(tmp) / "backlog.yaml"
        yol.write_text(body, encoding="utf-8")
        return yol

    def _kayitlar(self, durum: Path) -> dict[str, dict]:
        if not durum.exists():
            return {}
        return {
            json.loads(s)["id"]: json.loads(s)
            for s in durum.read_text(encoding="utf-8").splitlines()
            if s.strip()
        }

    def test_run2_admits_dependent_of_run1_completed(self):
        with tempfile.TemporaryDirectory() as tmp:
            backlog = self._backlog(
                tmp,
                "isler:\n"
                "  - {id: A, baslik: oncul, sinif: C2, loc: 40, oncelik: 2, dokunur: [\"src/a.py\"]}\n"
                "  - {id: B, baslik: bagimli, sinif: C2, loc: 40, oncelik: 1, bagimlilik: [A], dokunur: [\"src/b.py\"]}\n",
            )
            durum = Path(tmp) / "tamamlanan.jsonl"

            kod, _ = calistir(
                "run", "--backlog", str(backlog), "--out", tmp,
                "--run-id", "r1", "--canary", "1", "--completed", str(durum),
            )
            self.assertEqual(kod, 0)
            ozet1 = json.loads((Path(tmp) / "r1" / "ozet.json").read_text(encoding="utf-8"))
            self.assertEqual(ozet1["kabul"], ["A"])
            kayitlar = self._kayitlar(durum)
            self.assertEqual(kayitlar["A"]["mode"], "dry")

            kod, _ = calistir(
                "run", "--backlog", str(backlog), "--out", tmp,
                "--run-id", "r2", "--completed", str(durum),
            )
            self.assertEqual(kod, 0)
            ozet2 = json.loads((Path(tmp) / "r2" / "ozet.json").read_text(encoding="utf-8"))
            self.assertEqual(ozet2["tamamlanan_atlandi"], 1)
            self.assertIn("B", ozet2["kabul"])
            self.assertEqual(ozet2["accepted"], 1)
            self.assertIn("B", self._kayitlar(durum))

    def test_failed_prerequisite_never_delivers_dependent(self):
        with tempfile.TemporaryDirectory() as tmp:
            backlog = self._backlog(
                tmp,
                "isler:\n"
                "  - {id: A, baslik: sir, sinif: C2, loc: 40, oncelik: 2, dokunur: [\".secrets/prod.env\"]}\n"
                "  - {id: B, baslik: bagimli, sinif: C2, loc: 40, oncelik: 1, bagimlilik: [A], dokunur: [\"src/b.py\"]}\n",
            )
            durum = Path(tmp) / "tamamlanan.jsonl"
            for run_id in ("f1", "f2"):
                kod, _ = calistir(
                    "run", "--backlog", str(backlog), "--out", tmp,
                    "--run-id", run_id, "--completed", str(durum),
                )
                self.assertEqual(kod, 0)
                ozet = json.loads((Path(tmp) / run_id / "ozet.json").read_text(encoding="utf-8"))
                self.assertEqual(ozet["accepted"], 0)
            kayitlar = self._kayitlar(durum)
            self.assertNotIn("A", kayitlar)
            self.assertNotIn("B", kayitlar)

    def test_plan_honours_completed_prerequisite(self):
        with tempfile.TemporaryDirectory() as tmp:
            backlog = self._backlog(
                tmp,
                "isler:\n"
                "  - {id: A, baslik: oncul, sinif: C2, loc: 40, oncelik: 2, dokunur: [\"src/a.py\"]}\n"
                "  - {id: B, baslik: bagimli, sinif: C2, loc: 40, oncelik: 1, bagimlilik: [A], dokunur: [\"src/b.py\"]}\n",
            )
            durum = Path(tmp) / "tamamlanan.jsonl"
            durum.write_text(json.dumps({"id": "A"}) + "\n", encoding="utf-8")

            kod, cikti = calistir(
                "plan", "--backlog", str(backlog), "--hours", "3",
                "--completed", str(durum),
            )
            self.assertEqual(kod, 0)
            kabul_satiri = next(s for s in cikti.splitlines() if s.startswith("Kabul"))
            self.assertIn("B", kabul_satiri)
            self.assertNotIn("A", kabul_satiri)

    def test_tamamlanan_mode_ayrimi(self):
        with tempfile.TemporaryDirectory() as tmp:
            durum = Path(tmp) / "tamamlanan.jsonl"
            durum.write_text(
                "\n".join(
                    [
                        json.dumps({"id": "DRY1", "mode": "dry"}),
                        json.dumps({"id": "LIVE1", "mode": "live"}),
                        json.dumps({"id": "ESKI1"}),
                        "{bozuk json",
                        "",
                    ]
                ),
                encoding="utf-8",
            )

            self.assertEqual(
                kovan._tamamlanan_oku(durum, canli=False), {"DRY1", "LIVE1", "ESKI1"}
            )
            # Dry records are not live delivery evidence; legacy records
            # (no mode) count as dry only. Malformed lines never count.
            self.assertEqual(kovan._tamamlanan_oku(durum, canli=True), {"LIVE1"})

    def test_kopya_kimlikli_backlog_reddedilir(self):
        with tempfile.TemporaryDirectory() as tmp:
            backlog = self._backlog(
                tmp,
                "isler:\n"
                "  - {id: A, baslik: bir, sinif: C2, loc: 40, oncelik: 1, dokunur: [\"src/a.py\"]}\n"
                "  - {id: A, baslik: iki, sinif: C2, loc: 40, oncelik: 1, dokunur: [\"src/b.py\"]}\n",
            )
            with self.assertRaises(ValueError):
                calistir("plan", "--backlog", str(backlog))


class LivePathTest(unittest.TestCase):
    """Live adapter path with stub endpoints (no network, no real model)."""

    @classmethod
    def setUpClass(cls):
        cls.model_server, cls.model_url = _stub_server(
            json.dumps({"diff": MODEL_DIFF, "not": "stub diff"})
        )
        cls.review_server, cls.review_url = _stub_server(
            json.dumps({"onay": True, "gerekce": "stub incelemeci onayi", "bulgular": []})
        )

    @classmethod
    def tearDownClass(cls):
        cls.model_server.shutdown()
        cls.review_server.shutdown()

    def test_canli_kosu_gercek_olcumlerle_kabul_eder(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            clone = base / "r"
            subprocess.run(
                ["git", "clone", "--quiet", str(ORENEK_REPO), str(clone)],
                capture_output=True, timeout=120, check=True,
            )
            backlog = base / "backlog.yaml"
            backlog.write_text(
                "isler:\n"
                "  - {id: LIVE-1, baslik: sicaklik yorum, sinif: C2, loc: 40,"
                " oncelik: 1, dokunur: [\"sicaklik.py\"]}\n",
                encoding="utf-8",
            )
            key = base / "anahtar.txt"
            key.write_text("stub-key\n", encoding="utf-8")

            kod, _ = calistir(
                "run", "--adapter", "http",
                "--base-url", self.model_url, "--model", "stub-model",
                "--key-file", str(key),
                "--repo", str(clone), "--eval-set", str(EVAL_SET),
                "--review-url", self.review_url,
                "--review-key-file", str(key), "--review-model", "stub-reviewer",
                "--backlog", str(backlog), "--out", tmp, "--run-id", "live1",
                "--test-command", "python -m unittest discover -s tests -t .",
            )
            self.assertEqual(kod, 0)
            ozet = json.loads(
                (base / "live1" / "ozet.json").read_text(encoding="utf-8")
            )
            self.assertEqual(ozet["accepted"], 1)

            decisions = [
                json.loads(s)["payload"]
                for s in (base / "live1" / "ledger.jsonl")
                .read_text(encoding="utf-8")
                .splitlines()
                if s
            ]
            accepted = [d for d in decisions if d.get("kind") == "accepted"]
            self.assertEqual(len(accepted), 1)
            gates = {g["gate"]: g["ok"] for g in accepted[0]["gates"]}
            for gate in ("policy", "tests", "provenance", "review", "eval"):
                self.assertTrue(gates.get(gate), f"{gate} gate failed: {gates}")

            saved = (base / "live1" / "diffs" / "LIVE-1-a1.diff").read_text(
                encoding="utf-8"
            )
            self.assertEqual(saved, MODEL_DIFF)

            status = subprocess.run(
                ["git", "-C", str(clone), "status", "--porcelain"],
                capture_output=True, text=True, timeout=60,
            ).stdout.strip()
            self.assertEqual(status, "")

    def test_anahtarsiz_canli_kosu_kapanir(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ):
                os.environ.pop("KOVAN_API_KEY", None)
                kod, cikti = calistir(
                    "run", "--adapter", "http",
                    "--base-url", self.model_url, "--model", "stub-model",
                    "--backlog", str(BACKLOG), "--out", tmp, "--run-id", "nokey",
                )
            self.assertEqual(kod, 2)
            self.assertIn("anahtar yok", cikti)


class _BozukAdapter:
    def propose(self, task, attempt):
        from adapter_http import AdapterError

        raise AdapterError("stub adapter hatasi")


class _StubAdapter:
    def __init__(self, diff: str):
        self._diff = diff

    def propose(self, task, attempt):
        from runner import Candidate

        return Candidate(task_id=task.id, tokens=0, diff=self._diff, signals={})


class _BozukIncelemeci:
    def review(self, *args, **kwargs):
        from reviewer import ReviewerError

        raise ReviewerError("stub incelemeci hatasi")


class DogrulayanAdapterHataTest(unittest.TestCase):
    """_DogrulayanAdapter fail-closed paths (coverage lines 105-162)."""

    def _clone(self, tmp: str) -> Path:
        clone = Path(tmp) / "r"
        subprocess.run(
            ["git", "clone", "--quiet", str(ORENEK_REPO), str(clone)],
            capture_output=True, timeout=120, check=True,
        )
        return clone

    def _task(self):
        from runner import ChangeClass, Task

        return Task("T1", "stub gorev", ChangeClass.C2, touches=("sicaklik.py",))

    def test_adapter_hatasi_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            clone = self._clone(tmp)
            adapter = kovan._DogrulayanAdapter(
                _BozukAdapter(), clone, "python -m unittest discover -s tests -t ."
            )
            cand = adapter.propose(self._task(), 1)
            self.assertEqual(cand.diff, "")
            self.assertFalse(cand.signals["tests"])
            self.assertIn("adapter hatasi", cand.signals["not"])

    def test_review_hatasi_fail_closed_olur(self):
        with tempfile.TemporaryDirectory() as tmp:
            clone = self._clone(tmp)
            adapter = kovan._DogrulayanAdapter(
                _StubAdapter(MODEL_DIFF), clone,
                "python -m unittest discover -s tests -t .",
                incelemeci=_BozukIncelemeci(),
            )
            cand = adapter.propose(self._task(), 1)
            self.assertFalse(cand.signals["review"])
            self.assertIn("fail-closed", cand.signals["inceleme_gerekce"])

    def test_eval_hatalari_isaretlenir(self):
        with tempfile.TemporaryDirectory() as tmp:
            clone = self._clone(tmp)
            lines = (clone / "sicaklik.py").read_text(encoding="utf-8").splitlines()
            idx = next(i for i, line in enumerate(lines) if "return sum(degerler)" in line)
            diff = (
                "--- a/sicaklik.py\n+++ b/sicaklik.py\n"
                f"@@ -{idx},2 +{idx},2 @@\n"
                f" {lines[idx - 1]}\n"
                f"-{lines[idx]}\n"
                "+    return 0\n"
            )
            adapter = kovan._DogrulayanAdapter(
                _StubAdapter(diff), clone,
                "python -m unittest discover -s tests -t .",
                eval_set=EVAL_SET,
            )
            cand = adapter.propose(self._task(), 1)
            self.assertLess(cand.signals["eval"], 1.0)
            self.assertIn("eval_not", cand.signals)

    def test_skill_taramasi_zayiflatmada_tests_dusurur(self):
        diff = (
            "diff --git a/tests/test_stub_zayif.py b/tests/test_stub_zayif.py\n"
            "new file mode 100644\n"
            "--- /dev/null\n+++ b/tests/test_stub_zayif.py\n"
            "@@ -0,0 +1,6 @@\n"
            "+import unittest\n"
            "+\n"
            "+class StubZayifTest(unittest.TestCase):\n"
            "+    def test_zayif(self):\n"
            "+        self.assertTrue(True)\n"
            "+\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            clone = self._clone(tmp)
            adapter = kovan._DogrulayanAdapter(
                _StubAdapter(diff), clone,
                "python -m unittest discover -s tests -t .",
            )
            cand = adapter.propose(self._task(), 1)
            self.assertFalse(cand.signals["tests"])
            self.assertIn("beceri", cand.signals.get("tests_not", ""))

    def test_model_timeout_flag_kapanir_ve_kosu_biter(self):
        # A sleeping model endpoint with a 1s budget must fail closed
        # quickly (rejected), not hang the run.
        import time

        class _Sleeping(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length", 0))
                self.rfile.read(length)
                time.sleep(5)
                body = json.dumps(
                    {"choices": [{"message": {"content": "{}"}}]}
                ).encode()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        server = HTTPServer(("127.0.0.1", 0), _Sleeping)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                key = Path(tmp) / "anahtar.txt"
                key.write_text("stub\n", encoding="utf-8")
                kod, _ = calistir(
                    "run", "--adapter", "http",
                    "--base-url", f"http://127.0.0.1:{server.server_address[1]}",
                    "--model", "yavas-model", "--key-file", str(key),
                    "--model-timeout", "1",
                    "--backlog", str(BACKLOG), "--out", tmp, "--run-id", "slow1",
                )
                self.assertEqual(kod, 0)
                ozet = json.loads(
                    (Path(tmp) / "slow1" / "ozet.json").read_text(encoding="utf-8")
                )
                self.assertEqual(ozet["accepted"], 0)
        finally:
            server.shutdown()

    def test_incelemeci_anahtari_yoksa_kapanir(self):
        with tempfile.TemporaryDirectory() as tmp:
            key = Path(tmp) / "anahtar.txt"
            key.write_text("stub\n", encoding="utf-8")
            with mock.patch.dict(os.environ):
                os.environ.pop("KOVAN_API_KEY", None)
                kod, cikti = calistir(
                    "run", "--adapter", "http",
                    "--base-url", "http://127.0.0.1:1", "--model", "stub-model",
                    "--key-file", str(key),
                    "--review-url", "http://127.0.0.1:1",
                    "--backlog", str(BACKLOG), "--out", tmp, "--run-id", "nokey2",
                )
            self.assertEqual(kod, 2)
            self.assertIn("incelemeci anahtarı yok", cikti)


if __name__ == "__main__":
    unittest.main(verbosity=2)
