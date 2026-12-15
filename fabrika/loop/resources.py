"""KOVAN — runtime resource resolution for installed CLI use.

The wheel ships only .py modules (py-modules are declared in
pyproject.toml); configuration resources such as ``goal.yaml``,
``gates.yaml`` and ``user.yaml`` are not package data. Installed
entry points therefore resolve resources at runtime, in order:

1. ``$KOVAN_HOME`` — an explicit configuration directory;
2. this module's own directory (the source checkout layout);
3. the current working directory (a user-prepared workdir).

Outputs never default into the module directory: callers anchor
them under the working directory instead (see ``kovan run --out``).
"""

from __future__ import annotations

import os
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent


def candidate_dirs() -> list[Path]:
    """Directories searched for a resource, in precedence order."""
    dirs: list[Path] = []
    home = os.environ.get("KOVAN_HOME", "")
    if home:
        dirs.append(Path(home))
    dirs.append(MODULE_DIR)
    dirs.append(Path.cwd())
    return dirs


def find_resource(name: str) -> Path:
    """First existing ``name`` in the candidate dirs.

    Falls back to ``MODULE_DIR / name`` (which may not exist) so
    error messages keep pointing at the checkout layout.
    """
    for directory in candidate_dirs():
        candidate = directory / name
        if candidate.exists():
            return candidate
    return MODULE_DIR / name
