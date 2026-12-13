"""KOVAN — SBOM seed (SPDX 2.3 JSON).

What is measured: the import roots of the .py files in the target repo.
- stdlib → does not enter the SBOM (noted as part of the Python runtime);
- in-repo local module → does not enter the SBOM;
- third party → SPDX Package (installed version if any, else NOASSERTION).

Limitation: the version is read from the installed environment, not from a
file. S4 will connect a lock file (requirements/pyproject lock).

Usage:
    python sbom.py --repo ornek-repo [--output sbom.json]
"""

from __future__ import annotations

import argparse
import ast
import importlib.metadata as im
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import console

console.prepare()

SKIPPED_DIRS = {
    ".git", "__pycache__", ".venv", "venv", "node_modules", "target",
    "runs", "vardiya-runs", ".secrets",
}


def _root(module: str) -> str:
    return module.split(".")[0]


def _import_roots(path: Path) -> set[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (SyntaxError, ValueError):
        return set()
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots |= {_root(alias.name) for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            roots.add(_root(node.module))
    return roots


def scan_repo(repo: Path) -> dict:
    """Scans the repo: returns (third-party imports, local modules)."""
    if not repo.is_dir():
        raise ValueError(f"repo yok: {repo}")
    roots: set[str] = set()
    local: set[str] = set()
    for path in repo.rglob("*.py"):
        if any(part in SKIPPED_DIRS for part in path.parts):
            continue
        local.add(path.stem)
        if (path.parent / "__init__.py").exists():
            local.add(path.parent.name)
        roots |= _import_roots(path)
    third_party = sorted(m for m in roots if m not in sys.stdlib_module_names and m not in local)
    return {"third_party": third_party, "local": sorted(local), "all": sorted(roots)}


def _distribution_names(module: str) -> list[str]:
    try:
        return im.packages_distributions().get(module, [])
    except Exception:  # noqa: BLE001
        return []


def _version(module: str, lock: dict[str, str] | None = None) -> str:
    lock = lock or {}
    key = module.lower().replace("_", "-")
    if key in lock:
        return lock[key]
    for dist in _distribution_names(module):
        dist_key = dist.lower().replace("_", "-")
        if dist_key in lock:
            return lock[dist_key]
    try:
        return im.version(module)
    except Exception:  # noqa: BLE001 — package not installed
        for dist in _distribution_names(module):
            try:
                return im.version(dist)
            except Exception:  # noqa: BLE001
                pass
        return "NOASSERTION"


def lock_versions(repo: Path) -> dict[str, str]:
    """Reads pinned versions from requirements.txt / pyproject.toml."""
    versions: dict[str, str] = {}
    requirements = repo / "requirements.txt"
    if requirements.exists():
        for line in requirements.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith(("#", "-")) or "==" not in line:
                continue
            name, ver = line.split("==", 1)
            versions[name.strip().lower().replace("_", "-")] = ver.strip()
    pyproject = repo / "pyproject.toml"
    if pyproject.exists():
        try:
            import tomllib

            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
            for dep in (data.get("project", {}) or {}).get("dependencies", []) or []:
                dep = dep.strip()
                if "==" in dep:
                    name, ver = dep.split("==", 1)
                    versions[name.strip().lower().replace("_", "-")] = ver.strip()
        except Exception:  # noqa: BLE001 — a broken pyproject must not break the SBOM
            pass
    return versions


def _project_identity(repo: Path) -> dict:
    """Name/version of the target project — NOASSERTION without pyproject."""
    name, version = repo.name, "NOASSERTION"
    try:
        text = (repo / "pyproject.toml").read_text(encoding="utf-8")
        name_match = re.search(r'(?m)^\s*name\s*=\s*"([^"]+)"', text)
        version_match = re.search(r'(?m)^\s*version\s*=\s*"([^"]+)"', text)
        if name_match:
            name = name_match.group(1)
        if version_match:
            version = version_match.group(1)
    except OSError:
        pass
    return {"name": name, "version": version}


def build_spdx(repo: Path) -> dict:
    scan = scan_repo(repo)
    lock = lock_versions(repo)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    identity = _project_identity(repo)
    is_kovan = identity["name"] == "kovan-fabrika"
    root_package = {
        "name": identity["name"],
        "SPDXID": "SPDXRef-Package-hedef-proje",
        "versionInfo": identity["version"],
        "supplier": "Organization: KOVAN projesi" if is_kovan else "NOASSERTION",
        "downloadLocation": "NOASSERTION",
        "filesAnalyzed": False,
        "licenseConcluded": "Apache-2.0" if is_kovan else "NOASSERTION",
        "licenseDeclared": "Apache-2.0" if is_kovan else "NOASSERTION",
        "copyrightText": "NOASSERTION",
    }
    packages = [
        {
            "name": name,
            "SPDXID": f"SPDXRef-Package-{name}",
            "versionInfo": _version(name, lock),
            "supplier": "NOASSERTION",
            "downloadLocation": "NOASSERTION",
            "filesAnalyzed": False,
            "licenseConcluded": "NOASSERTION",
            "licenseDeclared": "NOASSERTION",
            "copyrightText": "NOASSERTION",
        }
        for name in scan["third_party"]
    ]
    return {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": repo.name,
        "documentNamespace": f"https://kovan.local/spdx/{repo.name}",
        "creationInfo": {"created": now, "creators": ["Tool: KOVAN-0.2"]},
        "packages": [root_package] + packages,
        "relationships": [
            {
                "spdxElementId": "SPDXRef-DOCUMENT",
                "relationshipType": "DESCRIBES",
                "relatedSpdxElement": root_package["SPDXID"],
            },
        ]
        + [
            {
                "spdxElementId": root_package["SPDXID"],
                "relationshipType": "DEPENDS_ON",
                "relatedSpdxElement": pkg["SPDXID"],
            }
            for pkg in packages
        ],
        "notlar": {
            "stdlib_importlar": sorted(
                m for m in scan["all"] if m in sys.stdlib_module_names
            ),
            "yerel_moduller": scan["local"],
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="KOVAN SBOM tohumu (SPDX 2.3)")
    parser.add_argument("--repo", required=True)
    parser.add_argument("--output", default="")
    args = parser.parse_args(argv)

    document = build_spdx(Path(args.repo))
    output = json.dumps(document, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"SBOM yazıldı: {args.output} ({len(document['packages'])} paket)")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
