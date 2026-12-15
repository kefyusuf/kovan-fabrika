"""SBOM seed tests (SPDX 2.3)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sbom import build_spdx

REPO = Path(__file__).resolve().parent.parent / "ornek-repo"


class SbomTest(unittest.TestCase):
    def test_example_repo_valid_spdx(self):
        doc = build_spdx(REPO)
        self.assertEqual(doc["spdxVersion"], "SPDX-2.3")
        self.assertEqual(doc["dataLicense"], "CC0-1.0")
        self.assertEqual(doc["SPDXID"], "SPDXRef-DOCUMENT")

    def test_stdlib_and_local_packages_excluded(self):
        doc = build_spdx(REPO)
        # Only the root package enters; stdlib/local modules are listed under notlar.
        names = [pkg["name"] for pkg in doc["packages"]]
        self.assertEqual(names, ["ornek-repo"])
        self.assertIn("sicaklik", doc["notlar"]["yerel_moduller"])
        self.assertIn("unittest", doc["notlar"]["stdlib_importlar"])

    def test_lock_versions_take_priority(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "mini"
            repo.mkdir()
            (repo / "app.py").write_text("import yaml\n", encoding="utf-8")
            (repo / "requirements.txt").write_text("pyyaml==9.9.9\n", encoding="utf-8")
            doc = build_spdx(repo)
            pkg = next(p for p in doc["packages"] if p["name"] == "pyyaml")
            self.assertEqual(pkg["versionInfo"], "9.9.9")

    def test_requirements_lock_versions_win_over_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "mini"
            repo.mkdir()
            (repo / "app.py").write_text("import yaml\n", encoding="utf-8")
            (repo / "requirements.lock").write_text(
                "pyyaml==9.9.9 \\\n    --hash=sha256:00c1e7\n",
                encoding="utf-8",
            )
            doc = build_spdx(repo)
            pkg = next(p for p in doc["packages"] if p["name"] == "pyyaml")
            self.assertEqual(pkg["versionInfo"], "9.9.9")
            refs = pkg.get("externalRefs", [])
            self.assertTrue(
                any(r["referenceLocator"] == "pkg:pypi/pyyaml@9.9.9" for r in refs)
            )

    def test_requirements_lock_beats_requirements_txt(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "mini"
            repo.mkdir()
            (repo / "app.py").write_text("import yaml\n", encoding="utf-8")
            (repo / "requirements.txt").write_text("pyyaml==1.0.0\n", encoding="utf-8")
            (repo / "requirements.lock").write_text(
                "pyyaml==2.0.0 \\\n    --hash=sha256:00c1e7\n",
                encoding="utf-8",
            )
            doc = build_spdx(repo)
            pkg = next(p for p in doc["packages"] if p["name"] == "pyyaml")
            self.assertEqual(pkg["versionInfo"], "2.0.0")

    def test_third_party_package_included(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "mini"
            repo.mkdir()
            (repo / "app.py").write_text("import yaml\n", encoding="utf-8")
            doc = build_spdx(repo)
            names = [pkg["name"] for pkg in doc["packages"]]
            self.assertIn("pyyaml", names)
            self.assertTrue(any(r["relatedSpdxElement"].endswith("yaml") for r in doc["relationships"]))

    def test_local_module_not_counted_as_third_party(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "mini"
            repo.mkdir()
            (repo / "yardimci.py").write_text("X = 1\n", encoding="utf-8")
            (repo / "app.py").write_text("import yardimci\n", encoding="utf-8")
            names = [pkg["name"] for pkg in build_spdx(repo)["packages"]]
            self.assertEqual(names, ["mini"])  # root only

    def test_root_package_supplier_filled(self):
        """NTIA minimum elements: root component + supplier + relationships."""
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "kovan-fabrika"
            repo.mkdir()
            (repo / "app.py").write_text("import yaml\n", encoding="utf-8")
            (repo / "pyproject.toml").write_text(
                '[project]\nname = "kovan-fabrika"\nversion = "0.2.1"\n',
                encoding="utf-8",
            )
            doc = build_spdx(repo)
            root = next(
                p for p in doc["packages"] if p["SPDXID"] == "SPDXRef-Package-hedef-proje"
            )
            self.assertEqual(root["name"], "kovan-fabrika")
            self.assertEqual(root["versionInfo"], "0.2.1")
            self.assertEqual(root["supplier"], "Organization: KOVAN projesi")
            self.assertEqual(root["licenseDeclared"], "Apache-2.0")
            third_party = next(p for p in doc["packages"] if p["name"] == "pyyaml")
            self.assertEqual(third_party["supplier"], "NOASSERTION")
            self.assertTrue(
                any(
                    r["relationshipType"] == "DESCRIBES"
                    and r["relatedSpdxElement"] == "SPDXRef-Package-hedef-proje"
                    for r in doc["relationships"]
                )
            )
            self.assertTrue(
                any(
                    r["relationshipType"] == "DEPENDS_ON"
                    and r["relatedSpdxElement"].endswith("yaml")
                    for r in doc["relationships"]
                )
            )

    def test_root_package_without_pyproject_is_noassertion(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "orn"
            repo.mkdir()
            root = next(
                p for p in build_spdx(repo)["packages"]
                if p["SPDXID"] == "SPDXRef-Package-hedef-proje"
            )
            self.assertEqual(root["name"], "orn")
            self.assertEqual(root["versionInfo"], "NOASSERTION")
            self.assertEqual(root["supplier"], "NOASSERTION")

    def test_output_file_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "sbom.json"
            code = _run_main(output)
            self.assertEqual(code, 0)
            data = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(data["spdxVersion"], "SPDX-2.3")


def _run_main(output: Path) -> int:
    from sbom import main

    return main(["--repo", str(REPO), "--output", str(output)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
