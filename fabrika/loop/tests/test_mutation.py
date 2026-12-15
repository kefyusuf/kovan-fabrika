"""Mutation testing tests — small mutant limit for speed."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import mutation

REPO = mutation.BURASI / "ornek-repo"
EVAL_SET = mutation.BURASI / "eval_set" / "sicaklik-v1.jsonl"
TEST_COMMAND = "python -m unittest discover -s tests -t ."


class MutationTest(unittest.TestCase):
    def test_defaults_resolve_from_kovan_home(self):
        # PILOT-3: --repo/--set defaults resolve via resources, so a
        # $KOVAN_HOME tree wins over the module directory.
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            subprocess.run(
                ["git", "clone", "--quiet", str(REPO), str(home / "ornek-repo")],
                capture_output=True, text=True, timeout=120, check=True,
            )
            (home / "eval_set").mkdir()
            shutil.copy(EVAL_SET, home / "eval_set" / "sicaklik-v1.jsonl")
            # Sentinel: empty module => zero mutation candidates, so a
            # run against $KOVAN_HOME is observably different from the
            # module-directory repo (which would try 1 mutant, rc 0).
            (home / "ornek-repo" / "sicaklik.py").write_text("", encoding="utf-8")
            subprocess.run(
                ["git", "-C", str(home / "ornek-repo"), "add", "-A"],
                capture_output=True, text=True, timeout=60, check=True,
            )
            subprocess.run(
                ["git", "-C", str(home / "ornek-repo"), "-c", "user.name=t",
                 "-c", "user.email=t@local", "commit", "-qm", "sentinel"],
                capture_output=True, text=True, timeout=60, check=True,
            )
            work = Path(tmp) / "work"
            work.mkdir()
            buf = io.StringIO()
            old_cwd = Path.cwd()
            os.chdir(work)
            try:
                with mock.patch.dict(os.environ, {"KOVAN_HOME": str(home)}), \
                        contextlib.redirect_stdout(buf):
                    kod = mutation.main(["--max", "1", "--json"])
            finally:
                os.chdir(old_cwd)
            self.assertEqual(kod, 1)
            self.assertEqual(json.loads(buf.getvalue())["denenen"], 0)

    def test_full_mutation_score(self):
        result = mutation.run(REPO, EVAL_SET, TEST_COMMAND, max_mutants=3)
        self.assertEqual(result["denenen"], 3)
        self.assertEqual(result["olen"], 3)
        self.assertEqual(result["mutasyon_skoru"], 1.0)

    def test_report_fields(self):
        result = mutation.run(REPO, EVAL_SET, TEST_COMMAND, max_mutants=2)
        self.assertIn("aday_sayisi", result)
        self.assertIn("hayatta_kalanlar", result)
        for record in result["mutantlar"]:
            self.assertIn("olduren", record)
            self.assertIn("eval_skor", record)
            self.assertIn("testler_gecti", record)

    def test_max_limit(self):
        result = mutation.run(REPO, EVAL_SET, TEST_COMMAND, max_mutants=1)
        self.assertEqual(result["denenen"], 1)

    def test_real_repo_untouched(self):
        before = (REPO / "sicaklik.py").read_text(encoding="utf-8")
        mutation.run(REPO, EVAL_SET, TEST_COMMAND, max_mutants=2)
        after = (REPO / "sicaklik.py").read_text(encoding="utf-8")
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main(verbosity=2)
