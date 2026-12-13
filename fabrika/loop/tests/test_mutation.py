"""Mutation testing tests — small mutant limit for speed."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import mutation  # noqa: E402

REPO = mutation.BURASI / "ornek-repo"
EVAL_SET = mutation.BURASI / "eval_set" / "sicaklik-v1.jsonl"
TEST_COMMAND = "python -m unittest discover -s tests -t ."


class MutationTest(unittest.TestCase):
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
