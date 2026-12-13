"""KOVAN — S1 runbook drill (the runnable form of GOVERNANCE §8).

Five steps:
  A1 Normal run: queue → capacity → gates → ledger.
  A2 Ledger verification: hash chain intact, records > 0.
  A3 Stopping: STOP file → the loop exits with "insan_durdurdu".
  A5 Chaos: interruption → resume (the runner continues where it left off).
  A4 Rollback: the temporary clone is dirtied → the repo returns to the
     start, the tree is clean.

Usage:
    python drill.py            # PASS/FAIL table
    python drill.py --json
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import console

console.prepare()

from runner import Ledger, Loop, ScriptedAdapter, Spec  # noqa: E402

BURASI = Path(__file__).resolve().parent
BACKLOG = BURASI / "sample-backlog.yaml"


def _step(name: str, passed: bool, note: str = "") -> dict:
    return {"ad": name, "gecti": bool(passed), "not": note}


def _porcelain(repo: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return result.stdout.strip()


def run_drill(repo: Path | None = None) -> dict:
    target = repo or (BURASI / "ornek-repo")
    steps: list[dict] = []
    tmp = Path(tempfile.mkdtemp(prefix="kovan-tatbikat-"))
    try:
        # A1 — normal run
        try:
            import kovan

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = kovan.main(
                    ["run", "--backlog", str(BACKLOG), "--out", str(tmp), "--run-id", "a1"]
                )
            summary = json.loads((tmp / "a1" / "ozet.json").read_text(encoding="utf-8"))
            steps.append(
                _step(
                    "A1 normal koşu",
                    code == 0 and len(summary.get("kabul", [])) >= 1,
                    f"kabul={len(summary.get('kabul', []))}",
                )
            )

            # A2 — ledger verification
            ok, count, reason = Ledger(tmp / "a1" / "ledger.jsonl").verify()
            steps.append(_step("A2 defter doğrulama", ok and count > 0, f"{count} kayıt {reason}"))
        except Exception as e:  # noqa: BLE001 — the drill reports the error too
            steps.append(_step("A1/A2 koşu", False, f"istisna: {e}"))

        # A3 — stop
        try:
            import kovan

            (tmp / "a3").mkdir(parents=True, exist_ok=True)
            (tmp / "a3" / "STOP").write_text("tatbikat", encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = kovan.main(
                    ["run", "--backlog", str(BACKLOG), "--out", str(tmp), "--run-id", "a3"]
                )
            summary = json.loads((tmp / "a3" / "ozet.json").read_text(encoding="utf-8"))
            steps.append(
                _step(
                    "A3 durdurma",
                    summary.get("stopped") == "insan_durdurdu",
                    f"stopped={summary.get('stopped')}",
                )
            )
            (tmp / "a3" / "STOP").unlink(missing_ok=True)
        except Exception as e:  # noqa: BLE001
            steps.append(_step("A3 durdurma", False, f"istisna: {e}"))

        # A5 — chaos: interruption → resume (the runner continues where it left off)
        try:
            items = [
                __import__("runner").Task("KA-1", "gorev bir", __import__("runner").ChangeClass.C1, estimate_tokens=1000),
                __import__("runner").Task("KA-2", "gorev iki", __import__("runner").ChangeClass.C1, estimate_tokens=1000),
            ]
            script = {
                "KA-1": [__import__("runner").Candidate("KA-1", 1000, signals={
                    "lint": True, "types": True, "tests": True, "provenance": True,
                    "review": True, "eval": 0.95, "cost_usd": 1.0})],
                "KA-2": [__import__("runner").Candidate("KA-2", 1000, signals={
                    "lint": True, "types": True, "tests": True, "provenance": True,
                    "review": True, "eval": 0.95, "cost_usd": 1.0})],
            }
            a5 = tmp / "a5"
            first = Loop(
                spec=Spec.defaults(),
                adapter=ScriptedAdapter(script),
                workdir=a5,
                backlog=items,
            )
            first.run(max_rounds=1)  # chaos: cut after the first round (KA-1 accepted)
            second = Loop(
                spec=Spec.defaults(),
                adapter=ScriptedAdapter(script),
                workdir=a5,
                backlog=items,
            )
            second.run(max_rounds=10, resume=True)
            complete = set(second.report.accepted) == {"KA-1", "KA-2"}
            steps.append(
                _step("A5 kaos/resume", complete and second.report.stopped == "is_kalmadi",
                      f"resume kabul={len(second.report.accepted)}")
            )
        except Exception as e:  # noqa: BLE001
            steps.append(_step("A5 kaos/resume", False, f"istisna: {e}"))

        # A4 — rollback: the temporary CLONE is dirtied, the real repo is untouched
        try:
            import verify

            clone = tmp / "a4-klon"
            clone_result = subprocess.run(
                ["git", "clone", "--quiet", str(target.resolve()), str(clone)],
                capture_output=True, text=True, timeout=120,
            )
            if clone_result.returncode != 0:
                steps.append(_step("A4 geri alma", False, "klon alınamadı"))
            else:
                temperature = clone / "sicaklik.py"
                temperature.write_text(
                    temperature.read_text(encoding="utf-8") + "\n# tatbikat kirliği\n",
                    encoding="utf-8",
                )
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    code = verify.main(["--repo", str(clone), "--rollback"])
                clean = _porcelain(clone) == ""
                dirt_removed = "# tatbikat kirliği" not in temperature.read_text(encoding="utf-8")
                steps.append(
                    _step("A4 geri alma", code == 0 and clean and dirt_removed,
                          f"porcelain={'temiz' if clean else 'kirli'}")
                )
        except Exception as e:  # noqa: BLE001
            steps.append(_step("A4 geri alma", False, f"istisna: {e}"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    return {"adimlar": steps, "gecildi": all(step["gecti"] for step in steps)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="KOVAN S1 runbook tatbikatı")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--repo", default="")
    args = parser.parse_args(argv)

    result = run_drill(Path(args.repo) if args.repo else None)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for step in result["adimlar"]:
            print(f"{'PASS' if step['gecti'] else 'FAIL'}  {step['ad']:24} {step['not']}")
        print("TATBİKAT:", "GEÇTİ" if result["gecildi"] else "DÜŞTÜ")
    return 0 if result["gecildi"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
