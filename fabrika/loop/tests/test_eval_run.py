"""Eval v1 kosucusu testleri — gercek ornek-repo uzerinde."""

from __future__ import annotations

import contextlib
import difflib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import eval_run
from eval_run import run_eval

REPO = Path(__file__).resolve().parent.parent / "ornek-repo"
HEDEF = REPO / "sicaklik.py"  # diff üretimi için salt-okunur kaynak (testler KLON üzerinde koşar)
SET = Path(__file__).resolve().parent.parent / "eval_set" / "sicaklik-v1.jsonl"


def _diff(yeni_metin: str) -> str:
    eski = HEDEF.read_text(encoding="utf-8").splitlines(keepends=True)
    yeni = yeni_metin.splitlines(keepends=True)
    return "".join(
        difflib.unified_diff(eski, yeni, fromfile="a/sicaklik.py", tofile="b/sicaklik.py", lineterm="\n")
    )


KIRIK = _diff(
    '"""Sıcaklık dönüşüm örnek modülü (KOVAN ornek-repo)."""\n'
    "\n\n"
    "def celsius_fahrenheit(c: float) -> float:\n"
    "    return c * 9 / 5 + 33\n"
    "\n\n"
    "def fahrenheit_celsius(f: float) -> float:\n"
    "    return (f - 32) * 5 / 9\n"
    "\n\n"
    "def ortalama(degerler: list[float]) -> float:\n"
    "    if not degerler:\n"
    '        raise ValueError("boş liste")\n'
    "    return sum(degerler) / len(degerler)\n"
)


class EvalRunTest(unittest.TestCase):
    def setUp(self):
        # Gerçek ornek-repo'ya dokunma: her test geçici KLON üzerinde koşar.
        self._t = tempfile.TemporaryDirectory()
        klon = Path(self._t.name) / "r"
        subprocess.run(
            ["git", "clone", "--quiet", str(REPO), str(klon)],
            capture_output=True, text=True, timeout=120,
        )
        self.REPO = klon

    def tearDown(self):
        self._t.cleanup()

    def test_runner_comes_from_kovan_home(self):
        # PILOT-3: the eval runner script resolves via resources, so a
        # $KOVAN_HOME copy must be the one executed.
        home = Path(self._t.name) / "home"
        runner_dir = home / "eval_set"
        runner_dir.mkdir(parents=True)
        marker = Path(self._t.name) / "runner-marker.txt"
        (runner_dir / "runner.py").write_text(
            "from pathlib import Path\n"
            f"Path(r'{marker}').write_text('ran', encoding='utf-8')\n"
            "print('KOSONUC={\"gecen\": 0, \"toplam\": 90, \"hatalar\": [\"sentinel\"]}')\n",
            encoding="utf-8",
        )
        with mock.patch.dict(os.environ, {"KOVAN_HOME": str(home)}):
            s = run_eval(self.REPO, SET)
        self.assertEqual(s["skor"], 0.0)
        self.assertTrue(marker.exists())

    def test_baseline_full_score(self):
        s = run_eval(self.REPO, SET)
        self.assertEqual(s["skor"], 1.0)
        self.assertEqual(s["toplam"], 90)

    def test_green_diff_no_effect(self):
        # Geçerli unified diff: dosyanın sonuna yalnızca bir gözlem satırı.
        mevcut = (self.REPO / "sicaklik.py").read_text(encoding="utf-8")
        s = run_eval(self.REPO, SET, _diff(mevcut + "# gozlem: eval v1\n"))
        self.assertEqual(s["skor"], 1.0)

    def test_repo_restored_after_successful_eval(self):
        # Live-smoke diagnosis: a successful eval left the model diff
        # applied in the target repo (docstring promises always-reset).
        mevcut = (self.REPO / "sicaklik.py").read_text(encoding="utf-8")
        s = run_eval(self.REPO, SET, _diff(mevcut + "# gozlem: eval v1\n"))
        self.assertEqual(s["skor"], 1.0)
        status = subprocess.run(
            ["git", "-C", str(self.REPO), "status", "--porcelain"],
            capture_output=True, text=True, timeout=60,
        ).stdout.strip()
        self.assertEqual(status, "")

    def _sentinel_home(self, script: str) -> Path:
        home = Path(self._t.name) / "home"
        runner_dir = home / "eval_set"
        runner_dir.mkdir(parents=True, exist_ok=True)
        (runner_dir / "runner.py").write_text(script, encoding="utf-8")
        return home

    def _clone_clean(self) -> bool:
        status = subprocess.run(
            ["git", "-C", str(self.REPO), "status", "--porcelain"],
            capture_output=True, text=True, timeout=60,
        ).stdout.strip()
        return status == ""

    def test_gecersiz_repo_sifir_skor(self):
        s = run_eval(Path(self._t.name) / "yok-repo", SET)
        self.assertEqual(s["skor"], 0.0)
        self.assertIn("geçersiz", s["hata"])

    def test_bos_set_sifir_skor(self):
        bos = Path(self._t.name) / "bos.jsonl"
        bos.write_text("", encoding="utf-8")
        s = run_eval(self.REPO, bos)
        self.assertEqual(s["skor"], 0.0)
        self.assertIn("set boş", s["hata"])

    def test_zaman_asimi_sifir_skor_ve_temiz_repo(self):
        home = self._sentinel_home("import time\ntime.sleep(10)\n")
        with mock.patch.dict(os.environ, {"KOVAN_HOME": str(home)}), \
                mock.patch.object(eval_run, "COMMAND_TIMEOUT", 1):
            s = run_eval(self.REPO, SET, _diff(
                (self.REPO / "sicaklik.py").read_text(encoding="utf-8") + "# goz\n"
            ))
        self.assertEqual(s["skor"], 0.0)
        self.assertIn("zaman aşımı", s["hata"])
        self.assertTrue(self._clone_clean())

    def test_kosucu_cikti_yoksa_hata_ve_temiz_repo(self):
        home = self._sentinel_home("print('selam, sonuc yok')\n")
        with mock.patch.dict(os.environ, {"KOVAN_HOME": str(home)}):
            s = run_eval(self.REPO, SET, _diff(
                (self.REPO / "sicaklik.py").read_text(encoding="utf-8") + "# goz\n"
            ))
        self.assertEqual(s["skor"], 0.0)
        self.assertIn("çıktı vermedi", s["hata"])
        self.assertTrue(self._clone_clean())

    def test_kosucu_bozuk_json_satiri_hata(self):
        home = self._sentinel_home(
            "print('KOSONUC={\"gecen\": 90, \"toplam\": 90, \"hatalar\": []}')\n"
            "print('KOSONUC=bozuk-json')\n"
        )
        with mock.patch.dict(os.environ, {"KOVAN_HOME": str(home)}):
            s = run_eval(self.REPO, SET)
        self.assertEqual(s["skor"], 0.0)
        self.assertIn("çıktı vermedi", s["hata"])

    def test_main_cli_exit_kodlari(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            kod = eval_run.main(["--repo", str(self.REPO), "--set", str(SET)])
        self.assertEqual(kod, 0)
        self.assertEqual(json.loads(buf.getvalue())["skor"], 1.0)

        kirik_dosya = Path(self._t.name) / "kirik.diff"
        kirik_dosya.write_text(KIRIK, encoding="utf-8")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            kod = eval_run.main([
                "--repo", str(self.REPO), "--set", str(SET),
                "--diff-file", str(kirik_dosya),
            ])
        self.assertEqual(kod, 1)
        self.assertTrue(self._clone_clean())

    def test_broken_diff_drops_score(self):
        s = run_eval(self.REPO, SET, KIRIK)
        self.assertLess(s["skor"], 0.9)
        self.assertGreater(len(s["hatalar"]), 0)

    def test_inapplicable_diff_zero(self):
        s = run_eval(self.REPO, SET, "--- a/yok/olmayan.py\n+++ b/yok/olmayan.py\n@@ -1 +1 @@\n-x\n+y\n")
        self.assertEqual(s["skor"], 0.0)
        self.assertIn("uygulanamaz", s.get("hata", ""))


if __name__ == "__main__":
    unittest.main(verbosity=2)