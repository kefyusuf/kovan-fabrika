"""Evidence-backed work proposal builder tests."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import queue_build
import yaml


def _setup(tmp: Path):
    runs = tmp / "runs"
    d = runs / "ornek-01"
    d.mkdir(parents=True)
    lessons = [
        {"task": "A", "gate": "tests", "detail": "başarısız", "fingerprint": "f1", "seen": 1},
        {"task": "B", "gate": "tests", "detail": "başarısız", "fingerprint": "f1", "seen": 1},
        {"task": "C", "gate": "tests", "detail": "başarısız", "fingerprint": "f1", "seen": 1},
    ]
    (d / "lessons.jsonl").write_text("\n".join(json.dumps(k) for k in lessons) + "\n", encoding="utf-8")
    summary = {"accepted": 2, "blocked": 0, "ertelenen": [], "doluluk": 0.9}
    (d / "ozet.json").write_text(json.dumps(summary), encoding="utf-8")

    shift = tmp / "vardiya-runs" / "v1"
    shift.mkdir(parents=True)
    breakage = {"payload": {"type": "kirilma_raporu", "veri": {"kirilma_senaryolari": ["tasarim_hatasi"]}}}
    (shift / "ledger.jsonl").write_text(json.dumps(breakage) + "\n", encoding="utf-8")
    return runs, shift


class QueueBuildTest(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmpdir.name)
        self.runs, self.shift_runs = _setup(self.tmp)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_recurring_lesson_proposal(self):
        proposals = queue_build.propose_items(self.runs, self.shift_runs)
        c1 = [p for p in proposals if p["sinif"] == "C1" and "test" in p["baslik"].lower()]
        self.assertTrue(c1)
        self.assertEqual(c1[0]["kanit"]["seen"], 3)

    def test_breakage_c3_proposal(self):
        proposals = queue_build.propose_items(self.runs, self.tmp / "vardiya-runs")
        c3 = [p for p in proposals if p["sinif"] == "C3"]
        self.assertTrue(c3)
        self.assertIn("tasarim_hatasi", c3[0]["baslik"])

    def test_high_occupancy_proposal(self):
        proposals = queue_build.propose_items(self.runs, self.shift_runs)
        self.assertTrue(any("kapasite" in p["baslik"].lower() for p in proposals))

    def test_yaml_written_with_reason_field(self):
        proposals = queue_build.propose_items(self.runs, self.shift_runs)
        yaml_path, _ = queue_build.write_items(proposals, self.tmp / "out")
        data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        self.assertTrue(all("gerekce" in item for item in data["isler"]))
        self.assertTrue((self.tmp / "out" / "oneri-raporu.md").exists())

    def test_beceriler_kovan_home_altindan_okunur(self):
        # skills resolve via resources: two proposed skills under
        # $KOVAN_HOME must be counted (aday=2); the module-dir skills
        # tree would report its single active skill instead.
        home = self.tmp / "home"
        for name in ("demo-bir", "demo-iki"):
            skill_dir = home / "skills" / name
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\nstatus: proposed\n---\n# Demo\n", encoding="utf-8"
            )
        with mock.patch.dict(os.environ, {"KOVAN_HOME": str(home)}):
            proposals = queue_build.propose_items(self.runs, self.shift_runs)
        aday = [p for p in proposals if "Beceri adaylarını" in p["baslik"]]
        self.assertTrue(aday, proposals)
        self.assertEqual(aday[0]["kanit"]["aday"], 2)

    def test_varsayilanlar_calisma_dizinine_yazilir(self):
        # --runs/--shift-runs/--out defaults anchor at the cwd.
        work = self.tmp / "work"
        (work / "runs").mkdir(parents=True)
        (work / "vardiya-runs").mkdir()
        old_cwd = Path.cwd()
        os.chdir(work)
        try:
            kod = queue_build.main([])
        finally:
            os.chdir(old_cwd)
        self.assertEqual(kod, 0)
        self.assertTrue((work / "backlog-proposals.yaml").exists())

    def test_empty_data_no_proposals(self):
        empty = self.tmp / "bosluk"
        empty.mkdir()
        proposals = queue_build.propose_items(empty, self.tmp / "v")
        self.assertEqual(proposals, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
