"""S1 runbook drill tests."""

from __future__ import annotations

import io
import json
import contextlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import drill  # noqa: E402


class DrillTest(unittest.TestCase):
    def test_five_steps_pass(self):
        result = drill.run_drill()
        self.assertTrue(result["gecildi"], result["adimlar"])
        self.assertEqual(len(result["adimlar"]), 5)
        for step in result["adimlar"]:
            self.assertTrue(step["gecti"], step)

    def test_a3_honors_stop_file(self):
        result = drill.run_drill()
        a3 = next(step for step in result["adimlar"] if step["ad"] == "A3 durdurma")
        self.assertTrue(a3["gecti"])
        self.assertIn("insan_durdurdu", a3["not"])

    def test_json_output_fields(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = drill.main(["--json"])
        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertIn("gecildi", data)
        self.assertEqual(len(data["adimlar"]), 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
