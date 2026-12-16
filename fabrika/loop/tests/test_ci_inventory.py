"""CI inventory tests (issue #2 slice 1).

The workflow used to enumerate test files by hand, so a new test file
could silently never run in CI, and discovery silently missed
``tests/skills/`` (no ``__init__.py``). These tests pin the contract:
discovery-based CI over the declared Python matrix, and a discovery
inventory that covers every test file and matches the SYSTEM.md total.
"""

from __future__ import annotations

import re
import sys
import tomllib
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

ROOT = Path(__file__).resolve().parents[3]
LOOP = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "tests.yml"
SYSTEM = ROOT / "fabrika" / "SYSTEM.md"
PYPROJECT = ROOT / "fabrika" / "pyproject.toml"


def _discovered_ids() -> list[str]:
    suite = unittest.TestLoader().discover(
        start_dir=str(LOOP / "tests"), top_level_dir=str(LOOP)
    )
    ids: list[str] = []

    def walk(node: unittest.TestSuite) -> None:
        for item in node:
            if isinstance(item, unittest.TestSuite):
                walk(item)
            else:
                ids.append(item.id())

    walk(suite)
    return ids


class WorkflowContractTest(unittest.TestCase):
    def test_workflow_uses_unittest_discovery(self):
        self.assertIn("unittest discover", WORKFLOW.read_text(encoding="utf-8"))

    def test_workflow_matrix_covers_declared_pythons(self):
        data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        versions = [
            str(v)
            for v in data["jobs"]["tests"]["strategy"]["matrix"]["python-version"]
        ]
        self.assertEqual(versions, ["3.11", "3.12", "3.13"])

    def test_workflow_blocks_on_ruff_and_mypy(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("ruff check", text)
        self.assertIn("mypy", text)
        # Tool versions are pinned in requirements-ci.lock (LockfileTest).
        self.assertNotIn("continue-on-error", text)
        self.assertNotIn("|| true", text)

    def test_pyproject_declares_ruff_and_mypy_config(self):
        with PYPROJECT.open("rb") as fh:
            tool = tomllib.load(fh)["tool"]
        self.assertIn("ruff", tool)
        self.assertIn("lint", tool["ruff"])
        self.assertTrue(tool["ruff"]["lint"]["select"])
        self.assertIn("mypy", tool)
        self.assertEqual(str(tool["mypy"]["python_version"]), "3.11")
        self.assertTrue(tool["mypy"]["exclude"])

    def test_workflow_has_installed_smoke_job(self):
        data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        self.assertIn("installed-smoke", data["jobs"])
        self.assertIn("smoke_installed", WORKFLOW.read_text(encoding="utf-8"))

    def test_workflow_does_not_enumerate_test_files(self):
        found = re.findall(
            r"tests/(?:skills/)?test_\w+\.py", WORKFLOW.read_text(encoding="utf-8")
        )
        self.assertEqual(found, [])


class LockfileTest(unittest.TestCase):
    def test_lockfiles_exist_with_hashes_and_declared_versions(self):
        runtime = (ROOT / "fabrika" / "requirements.lock").read_text(encoding="utf-8")
        ci = (ROOT / "fabrika" / "requirements-ci.lock").read_text(encoding="utf-8")
        for text in (runtime, ci):
            self.assertIn("--hash=sha256:", text)
            match = re.search(r"^pyyaml==(\d+)\.(\d+)\.(\d+)", text, re.M)
            self.assertIsNotNone(match, "pyyaml must be pinned in both locks")
            self.assertEqual(int(match.group(1)), 6)  # declared range >=6,<7
        self.assertNotRegex(runtime, r"(?m)^ruff==")
        self.assertRegex(ci, r"(?m)^ruff==0\.17\.5")
        self.assertRegex(ci, r"(?m)^mypy==2\.4\.1")

    def test_workflow_installs_from_lockfile(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("requirements-ci.lock", text)
        self.assertNotIn("ruff==", text)  # pins live in requirements-ci.in/lock


class ReleaseWorkflowTest(unittest.TestCase):
    def test_release_workflow_builds_attests_and_publishes_github_release(self):
        path = ROOT / ".github" / "workflows" / "release.yml"
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        trigger = data.get(True) or data.get("on") or {}
        self.assertIn("v*", trigger["push"]["tags"])
        text = path.read_text(encoding="utf-8")
        self.assertIn("python -m build", text)
        self.assertIn("sbom.py", text)
        # SLSA L3 (ADR-F16): isolated generic generator, SHA-pinned,
        # fed by base64 subjects computed in the build job.
        self.assertIn("generator_generic_slsa3", text)
        self.assertIn("base64-subjects", text)
        self.assertNotIn("attest-build-provenance", text)
        self.assertEqual(
            data["jobs"]["provenance"]["permissions"]["id-token"], "write"
        )
        # The generator's nested upload-assets job declares
        # contents: write; GitHub validates that statically even
        # with upload-assets: false (run 49812107220 startup
        # failure), so the caller job must allow it.
        self.assertEqual(
            data["jobs"]["provenance"]["permissions"]["contents"], "write"
        )
        self.assertEqual(data["jobs"]["provenance"]["with"]["upload-assets"], False)
        # SHA-pinned refs fail the generator's fetch-by-tag builder
        # lookup ("Invalid ref ... Expected refs/tags/vX.Y.Z", run
        # 49812432342); compile-generator builds from the pinned
        # source instead, keeping the SHA pin.
        self.assertEqual(
            data["jobs"]["provenance"]["with"]["compile-generator"], True
        )
        self.assertIn("workflow_dispatch", trigger)
        self.assertIn("refs/tags/", data["jobs"]["release"]["if"])
        self.assertIn("gh release create", text)
        release_steps = data["jobs"]["release"]["steps"]
        create = next(s for s in release_steps if "gh release create" in s.get("run", ""))
        self.assertEqual(create["env"]["GH_REPO"], "${{ github.repository }}")
        self.assertNotIn("pypi-publish", text)  # no publishing in this slice
        self.assertEqual(data.get("permissions", {}).get("contents"), "read")

    def test_package_version_matches_changelog_release(self):
        with PYPROJECT.open("rb") as fh:
            version = tomllib.load(fh)["project"]["version"]
        self.assertEqual(version, "0.3.3")
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        match = re.search(r"(?m)^## \[(\d+\.\d+\.\d+)\]", changelog)
        self.assertIsNotNone(match, "CHANGELOG must have a released version heading")
        self.assertEqual(match.group(1), version)


class CoverageGateTest(unittest.TestCase):
    def test_workflow_runs_coverage_gate_with_configured_floor(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("coverage run", text)
        self.assertIn("coverage report", text)
        with PYPROJECT.open("rb") as fh:
            report_cfg = tomllib.load(fh)["tool"]["coverage"]["report"]
        self.assertGreaterEqual(int(report_cfg["fail_under"]), 85)

    def test_ci_lock_pins_coverage_runtime_lock_does_not(self):
        ci = (ROOT / "fabrika" / "requirements-ci.lock").read_text(encoding="utf-8")
        runtime = (ROOT / "fabrika" / "requirements.lock").read_text(encoding="utf-8")
        self.assertRegex(ci, r"(?m)^coverage==7\.18\.0")
        self.assertNotRegex(runtime, r"(?m)^coverage==")


class MypyScopeTest(unittest.TestCase):
    def test_mypy_scope_includes_the_test_suite(self):
        with PYPROJECT.open("rb") as fh:
            exclude = tomllib.load(fh)["tool"]["mypy"]["exclude"]
        for pattern in exclude:
            self.assertIsNone(
                re.search(pattern, "loop/tests/test_retro.py"),
                f"mypy exclude {pattern!r} still covers the test suite",
            )
        self.assertTrue(
            any(re.search(p, "loop/ornek-repo/x.py") for p in exclude),
            "fixture trees must stay excluded",
        )


class GateOrderDocTest(unittest.TestCase):
    def test_documented_gate_order_matches_configured_order(self):
        def ordered(path: Path) -> list[str]:
            gates = yaml.safe_load(path.read_text(encoding="utf-8"))["gates"]
            return [g["name"] for g in sorted(gates, key=lambda g: g["order"])]

        expected = ordered(LOOP / "gates.yaml")
        # Profiles may differ in blocking flags, never in decision order.
        self.assertEqual(ordered(LOOP / "gates-live.yaml"), expected)

        canonical = " → ".join(expected)
        for doc in (ROOT / "README.md", ROOT / "CONTRIBUTING.md"):
            self.assertIn(canonical, doc.read_text(encoding="utf-8"))

        section = (
            SYSTEM.read_text(encoding="utf-8").split("### Final gate set")[1].split("\n---\n")[0]
        )
        rows = re.findall(r"^\| \d+ \| `(\w+)`", section, re.M)
        self.assertEqual(rows, expected)


class DiscoveryInventoryTest(unittest.TestCase):
    def test_discovery_covers_every_test_file_and_matches_system_total(self):
        ids = _discovered_ids()
        stems = {
            part
            for i in ids
            for part in i.split(".")
            if part.startswith("test_")
        }
        files = {p.stem for p in (LOOP / "tests").rglob("test_*.py")}
        self.assertEqual(files - stems, set(), "test files missing from discovery")

        match = re.search(
            r"\*\*Total:\*\* (\d+) tests", SYSTEM.read_text(encoding="utf-8")
        )
        self.assertIsNotNone(match, "SYSTEM.md must record the test total")
        self.assertEqual(int(match.group(1)), len(ids))


if __name__ == "__main__":
    unittest.main(verbosity=2)
