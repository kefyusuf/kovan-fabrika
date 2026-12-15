"""KOVAN CLI uçtan uca testleri."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import kovan
from runner import Ledger

BACKLOG = Path(__file__).resolve().parent.parent / "sample-backlog.yaml"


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


if __name__ == "__main__":
    unittest.main(verbosity=2)
