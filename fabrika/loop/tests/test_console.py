"""Console UTF-8 fix tests."""

from __future__ import annotations

import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from console import prepare  # noqa: E402


class ConsoleTest(unittest.TestCase):
    def test_string_io_is_safe(self):
        """StringIO does not support reconfigure — prepare must pass silently."""
        old = sys.stdout
        sys.stdout = io.StringIO()
        try:
            prepare()  # must not raise
        finally:
            sys.stdout = old
        self.assertTrue(True)

    def test_real_stream_becomes_utf8(self):
        """The real stdout (a pipe under the test run) switches to UTF-8; Turkish text is written."""
        old = sys.stdout
        try:
            prepare()
            self.assertEqual(sys.stdout.encoding, "utf-8")
            # Characters from the cp1252 trap can now be written:
            print("şğüı — Koşu tamam")
        finally:
            sys.stdout = old

    def test_stderr_switches_too(self):
        old = sys.stderr
        try:
            prepare()
            self.assertEqual(sys.stderr.encoding, "utf-8")
        finally:
            sys.stderr = old


if __name__ == "__main__":
    unittest.main(verbosity=2)
