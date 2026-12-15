"""Beceri yaşam döngüsü testleri (tmp kopya üzerinde)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import skill

GERCEK_TEST = "tests/skills/test_tests_kapisi.py"


def tmp_skill(tmp, durum="proposed", kanit=2, tests=GERCEK_TEST, onay="kurucu"):
    d = Path(tmp) / "skills" / "test-beceri"
    d.mkdir(parents=True)
    kanitlar = ", ".join("K-" + str(i) for i in range(1, kanit + 1))
    satirlar = [
        "---",
        "name: test-beceri",
        "version: 0.1.0",
        f"status: {durum}",
        f"evidence: [{kanitlar}]",
        f"tests: {tests}",
        f"onay: {onay}",
        "---",
        "icerik",
    ]
    (d / "SKILL.md").write_text("\n".join(satirlar), encoding="utf-8")
    return skill._frontmatter(d / "SKILL.md"), d / "SKILL.md"


class YasamTest(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = self._t.name

    def tearDown(self):
        self._t.cleanup()

    def test_test_yoksa_ret(self):
        b, _ = tmp_skill(self.tmp, tests="yok")
        ok, g = skill.aktiflesme_kontrolu(b)
        self.assertFalse(ok)
        self.assertIn("test dosyası yok", g)

    def test_test_dosyasi_bulunamazsa_ret(self):
        b, _ = tmp_skill(self.tmp, tests="tests/skills/olmayan.py")
        ok, g = skill.aktiflesme_kontrolu(b)
        self.assertFalse(ok)
        self.assertIn("bulunamadı", g)

    def test_kanit_yetersizse_ret(self):
        b, _ = tmp_skill(self.tmp, kanit=1)
        ok, g = skill.aktiflesme_kontrolu(b)
        self.assertFalse(ok)
        self.assertIn("kanıt yetersiz", g)

    def test_onay_yoksa_ret(self):
        b, _ = tmp_skill(self.tmp, onay="")
        ok, g = skill.aktiflesme_kontrolu(b)
        self.assertFalse(ok)
        self.assertIn("onay", g)

    def test_olcutler_tam_ise_onaylanir(self):
        b, dosya = tmp_skill(self.tmp)
        ok, g = skill.aktiflesme_kontrolu(b)
        self.assertTrue(ok, g)
        skill.durum_degistir(dosya, "active", "aktiflesme test")
        self.assertEqual(skill._frontmatter(dosya)["durum"], "active")

    def test_zaten_aktifse_ret(self):
        b, _ = tmp_skill(self.tmp, durum="active")
        ok, g = skill.aktiflesme_kontrolu(b)
        self.assertFalse(ok)
        self.assertIn("zaten aktif", g)

    def test_kullanim_ve_curume(self):
        d = Path(self.tmp) / "skills"
        d.mkdir(parents=True)
        for ad in ("a", "b"):
            sd = d / ad
            sd.mkdir()
            (sd / "SKILL.md").write_text(
                "---\nname: " + ad + "\nstatus: active\n---\n", encoding="utf-8"
            )
        skill.kullanim_yaz(d, "a")
        eski = datetime.now(UTC) - timedelta(days=100)
        with (d / "kullanim.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ad": "b", "ts": eski.isoformat()}) + "\n")
        r = skill.rapor(d, simdi=datetime.now(UTC))
        harita = {x["ad"]: x for x in r["beceriler"]}
        self.assertFalse(harita["a"]["cürüme_onerisi"])
        self.assertTrue(harita["b"]["cürüme_onerisi"])


class AktiflestirmeTest(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = self._t.name

    def tearDown(self):
        self._t.cleanup()

    def test_beceri_testi_duserse_ret(self):
        dusen = Path(self.tmp) / "dusen_test.py"
        dusen.write_text(
            "import unittest\n"
            "class DusTest(unittest.TestCase):\n"
            "    def test_dus(self):\n"
            "        self.assertEqual(1, 2)\n\n"
            "if __name__ == '__main__':\n"
            "    unittest.main()\n",
            encoding="utf-8",
        )
        b, _ = tmp_skill(self.tmp, tests=str(dusen))
        ok, g = skill.aktiflesme_kontrolu(b)
        self.assertFalse(ok)
        self.assertIn("beceri testi düşüyor", g)

    def test_aktiflestir_onayi_yazip_aktif_yapar(self):
        _, dosya = tmp_skill(self.tmp, onay="")
        ok, g = skill.aktiflestir(
            "test-beceri", "kurucu", skills_dir=Path(self.tmp) / "skills"
        )
        self.assertTrue(ok, g)
        veri = skill._frontmatter(dosya)
        self.assertEqual(veri["durum"], "active")
        self.assertEqual(veri["onay"], "kurucu")

    def test_aktiflestir_olmayan_beceri_ret(self):
        ok, g = skill.aktiflestir(
            "yok-boyle-beceri", "kurucu", skills_dir=Path(self.tmp) / "skills"
        )
        self.assertFalse(ok)
        self.assertIn("beceri yok", g)

    def test_frontmatter_eksik_alan_eklenir(self):
        d = Path(self.tmp) / "skills" / "eksik"
        d.mkdir(parents=True)
        dosya = d / "SKILL.md"
        dosya.write_text("---\nname: eksik\nstatus: proposed\n---\n govde\n", encoding="utf-8")
        skill._frontmatter_alan_yaz(dosya, "onay", "kurucu")
        self.assertEqual(skill._frontmatter(dosya)["onay"], "kurucu")


class AnaCliTest(unittest.TestCase):
    def test_list_activate_report(self):
        import contextlib
        import io
        from unittest import mock

        sahte = [{"ad": "demo", "durum": "proposed", "evidence_liste": [1, 2]}]
        with mock.patch.object(skill, "skills_tara", return_value=sahte):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(skill.ana(["list"]), 0)
            self.assertIn("demo", buf.getvalue())
            with mock.patch.object(
                skill, "aktiflestir", return_value=(True, "aktifleşti")
            ):
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    self.assertEqual(
                        skill.ana(["activate", "--name", "demo", "--approval", "k"]), 0
                    )
                self.assertIn("AKTİF", buf.getvalue())
            with mock.patch.object(
                skill, "aktiflestir", return_value=(False, "kanıt yetersiz")
            ):
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    self.assertEqual(
                        skill.ana(["activate", "--name", "demo", "--approval", "k"]), 1
                    )
                self.assertIn("RED", buf.getvalue())
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(skill.ana(["report"]), 0)
        self.assertIn("beceriler", buf.getvalue())


import json  # noqa: E402

if __name__ == "__main__":
    unittest.main(verbosity=2)