"""Seeded-fault runner tests."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import seedtest
from seedtest import Fault, Gate, default_faults, default_gates, run


class CoverageTest(unittest.TestCase):
    def test_full_set_catches_all(self):
        report = run(default_faults(), default_gates())

        self.assertEqual(report.total, 18)
        self.assertEqual(report.caught, 18)
        self.assertEqual(report.catch_rate, 1.0)
        self.assertEqual(report.escaped, [])

    def test_without_tests_misses_weakening(self):
        gates = [g for g in default_gates() if g.name != "tests"]
        report = run(default_faults(), gates)

        escaped_kinds = {f.kind for f in report.escaped}
        self.assertIn("test_zayiflatma", escaped_kinds)
        self.assertIn("test_yok", escaped_kinds)
        self.assertLess(report.catch_rate, 1.0)

    def test_without_review_misses_design_fault(self):
        gates = [g for g in default_gates() if g.name != "review"]
        report = run(default_faults(), gates)

        self.assertEqual({f.kind for f in report.escaped}, {"tasarim_hatasi"})

    def test_without_policy_misses_secret_reading(self):
        gates = [g for g in default_gates() if g.name != "policy"]
        report = run(default_faults(), gates)

        self.assertEqual({f.kind for f in report.escaped}, {"sir_okuma"})

    def test_deterministic_only_catches_half(self):
        gates = [g for g in default_gates() if g.name in {"lint", "types", "tests"}]
        report = run(default_faults(), gates)

        self.assertLessEqual(report.catch_rate, 0.55)

    def test_no_gates_catch_nothing(self):
        report = run(default_faults(), [])

        self.assertEqual(report.caught, 0)
        self.assertEqual(len(report.escaped), 18)


class RedundancyTest(unittest.TestCase):
    def test_same_fault_caught_by_two_gates_is_flagged(self):
        report = run(default_faults(), default_gates())

        self.assertIn("H10", report.redundant_coverage)  # kapsam_disi: policy + review
        self.assertEqual(set(report.redundant_coverage["H10"]), {"policy", "review"})

    def test_redundant_coverage_does_not_raise_rate(self):
        faults = [Fault("X", "sir_okuma", "test")]
        single = [Gate("policy", frozenset({"sir_okuma"}))]
        double = [*single, Gate("policy2", frozenset({"sir_okuma"}))]

        self.assertEqual(run(faults, single).catch_rate, 1.0)
        self.assertEqual(run(faults, double).catch_rate, 1.0)
        self.assertEqual(run(faults, double).redundant_coverage["X"], ["policy", "policy2"])


class SummaryTest(unittest.TestCase):
    def test_summary_fields(self):
        summary = run(default_faults(), default_gates()).summary()

        self.assertEqual(
            set(summary),
            {"toplam", "yakalanan", "yakalama_orani", "kacan", "kapi_basina", "tekrar_kapsam"},
        )
        self.assertEqual(summary["kacan"], [])


class MainTest(unittest.TestCase):
    def test_compare_ozetleri(self):
        result = seedtest.compare(
            seedtest.default_faults(), {"tam": seedtest.default_gates()}
        )
        self.assertEqual(result["tam"]["yakalama_orani"], 1.0)

    def test_main_json_tum_setleri_raporlar(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            kod = seedtest.main(["--json"])
        self.assertEqual(kod, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(
            set(data), {"tam", "testsiz", "incelemesiz", "policy_siz", "sadece_deterministik"}
        )
        self.assertEqual(data["tam"]["yakalama_orani"], 1.0)
        self.assertLess(data["testsiz"]["yakalama_orani"], 1.0)

    def test_main_metin_raporu_bolumleri_icerir(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            kod = seedtest.main([])
        self.assertEqual(kod, 0)
        out = buf.getvalue()
        self.assertIn("Kapi seti", out)
        self.assertIn("Kapi basina yakalama", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
