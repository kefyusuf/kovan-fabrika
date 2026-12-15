"""Clean-environment installed-wheel smoke (issue #2 slice 3).

Builds the wheel from ``fabrika/``, installs it into a fresh venv
outside the checkout, then runs the installed ``kovan`` entry point
from a prepared workdir. The wheel contains only .py modules, so
this qualifies the runtime resource resolution in ``resources.py``:
configuration comes from ``$KOVAN_HOME``, the backlog from the
working directory, and outputs anchor at the explicit ``--out``.

Usage: python fabrika/loop/smoke_installed.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LOOP = Path(__file__).resolve().parent
FABRIKA = LOOP.parent
RESOURCES = ["goal.yaml", "gates.yaml", "gates-live.yaml", "compliance-allowlist.yaml"]
BACKLOG = (
    "isler:\n"
    "  - {id: SMK-1, baslik: smoke oncul, sinif: C0, loc: 40, oncelik: 1,"
    " dokunur: [\"docs/smoke.md\"]}\n"
    "  - {id: SMK-2, baslik: smoke bagimli, sinif: C2, loc: 40, oncelik: 1,"
    " bagimlilik: [SMK-1], dokunur: [\"src/smoke.py\"]}\n"
)


def run(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> str:
    print("+ " + " ".join(cmd), flush=True)
    result = subprocess.run(
        cmd, cwd=str(cwd), env=env, capture_output=True, text=True, timeout=900
    )
    if result.returncode != 0:
        print(result.stdout[-3000:])
        print(result.stderr[-3000:], file=sys.stderr)
        raise SystemExit(f"SMOKE FAIL rc={result.returncode}: {cmd[0]}")
    return result.stdout


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="kovan-smoke-"))
    print(f"smoke root: {tmp}")

    wheelhouse = tmp / "wheelhouse"
    wheelhouse.mkdir()
    run(
        [sys.executable, "-m", "pip", "wheel", str(FABRIKA), "-w",
         str(wheelhouse), "--no-deps", "-q"],
        tmp,
    )
    wheels = sorted(wheelhouse.glob("*.whl"))
    if len(wheels) != 1:
        raise SystemExit(f"SMOKE FAIL: expected one wheel, got {wheels!r}")

    venv = tmp / "venv"
    run([sys.executable, "-m", "venv", str(venv)], tmp)
    bin_dir = venv / ("Scripts" if os.name == "nt" else "bin")
    venv_python = bin_dir / ("python.exe" if os.name == "nt" else "python")
    kovan_exe = bin_dir / ("kovan.exe" if os.name == "nt" else "kovan")
    # Separate invocations: a hashed -r file turns on --require-hashes
    # for the whole command, which the just-built wheel cannot satisfy.
    run([str(venv_python), "-m", "pip", "install", "-q", str(wheels[0])], tmp)
    run(
        [str(venv_python), "-m", "pip", "install", "-q",
         "-r", str(FABRIKA / "requirements.lock")],
        tmp,
    )

    work = tmp / "work"
    work.mkdir()
    (work / "backlog.yaml").write_text(BACKLOG, encoding="utf-8")
    (work / "user.yaml").write_text("hours: 3.0\n", encoding="utf-8")
    resources = work / "resources"
    resources.mkdir()
    for name in RESOURCES:
        shutil.copy(LOOP / name, resources / name)

    env = {**os.environ, "KOVAN_HOME": str(resources)}
    plan_out = run([str(kovan_exe), "plan", "--backlog", "backlog.yaml"], work, env)
    if "SMK-1" not in plan_out or "SMK-2" not in plan_out:
        raise SystemExit(f"SMOKE FAIL: plan output missing tasks:\n{plan_out}")

    run(
        [str(kovan_exe), "run", "--backlog", "backlog.yaml", "--out", "runs",
         "--run-id", "smoke1", "--completed", "tamamlanan.jsonl"],
        work,
        env,
    )
    ozet = json.loads(
        (work / "runs" / "smoke1" / "ozet.json").read_text(encoding="utf-8")
    )
    if ozet.get("accepted") != 2:
        raise SystemExit(f"SMOKE FAIL: expected 2 accepted, ozet={ozet!r}")
    print("SMOKE PASS: installed kovan plan+run from a clean venv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
