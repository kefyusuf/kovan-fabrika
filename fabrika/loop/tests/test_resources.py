"""Resource resolution tests (issue #2 slice 3).

Installed wheels contain only .py modules; configuration resources
(goal.yaml, gates.yaml, user.yaml, ...) live outside the package.
Resolution order: $KOVAN_HOME, module directory (source checkout),
current working directory.
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from resources import MODULE_DIR, find_resource


class FindResourceTest(unittest.TestCase):
    def test_module_dir_fallback_finds_checkout_resources(self):
        self.assertEqual(
            find_resource("sample-backlog.yaml"),
            MODULE_DIR / "sample-backlog.yaml",
        )

    def test_kovan_home_takes_precedence(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            sentinel = home / "goal.yaml"
            sentinel.write_text("goal: {}\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"KOVAN_HOME": str(home)}):
                self.assertEqual(find_resource("goal.yaml"), sentinel)

    def test_cwd_fallback_finds_workdir_resources(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "work"
            work.mkdir()
            mine = work / "islerim.yaml"
            mine.write_text("isler: []\n", encoding="utf-8")
            old_cwd = Path.cwd()
            os.chdir(work)
            try:
                with mock.patch.dict(os.environ, {"KOVAN_HOME": ""}):
                    self.assertEqual(find_resource("islerim.yaml"), mine)
            finally:
                os.chdir(old_cwd)

    def test_missing_resource_returns_module_dir_path(self):
        self.assertEqual(
            find_resource("yok-boyle-bir-dosya.yaml"),
            MODULE_DIR / "yok-boyle-bir-dosya.yaml",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
