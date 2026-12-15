"""KOVAN — mutation testing: do the gates really catch?

Method: the numeric/operator nodes of the target repo are mutated one by one
(+=→-=, <→<=, constant→constant+1 ...); each mutant is written to a temporary
CLONE and two gates are asked:
- did the eval set score drop?      (behavior gate)
- did the real test command fail?   (test gate)

A mutant is "killed" = at least one gate caught it. Mutation score = killed / total.
If none is killed ("survived"), that is a coverage gap — the report says so
explicitly.

Usage:
    python mutation.py --repo ornek-repo --set eval_set/sicaklik-v1.jsonl \
        --test-command "python -m unittest discover -s tests -t ." --max 12
"""

from __future__ import annotations

import argparse
import ast
import copy
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import console

console.prepare()

from eval_run import run_eval as eval_run_fn  # noqa: E402
from resources import find_resource  # noqa: E402
from verify import run_test_command  # noqa: E402

BURASI = Path(__file__).resolve().parent
BINOP = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult, ast.Mod: ast.Mult}
CMP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}


def _candidates(tree: ast.AST) -> list[tuple[int, int, str]]:
    """Returns the mutation points in deterministic order."""
    points: list[tuple[int, int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and type(node.op) in BINOP:
            points.append((node.lineno, node.col_offset, "binop"))
        elif isinstance(node, ast.Compare) and node.ops and type(node.ops[0]) in CMP:
            points.append((node.lineno, node.col_offset, "compare"))
        elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
            points.append((node.lineno, node.col_offset, "bool"))
        elif isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            points.append((node.lineno, node.col_offset, "number"))
    return sorted(set(points))


def generate_mutant(source: str, index: int) -> tuple[str, str] | None:
    """Mutates the index-th candidate and returns (description, new_source)."""
    tree = ast.parse(source)
    candidates = _candidates(tree)
    if index >= len(candidates):
        return None
    line, col, kind = candidates[index]
    new_tree = copy.deepcopy(tree)
    for node in ast.walk(new_tree):
        if getattr(node, "lineno", None) != line or getattr(node, "col_offset", None) != col:
            continue
        if kind == "binop" and isinstance(node, ast.BinOp):
            old = type(node.op).__name__
            node.op = BINOP[type(node.op)]()
            return f"satır {line}: {old}→{type(node.op).__name__}", ast.unparse(new_tree) + "\n"
        if kind == "compare" and isinstance(node, ast.Compare):
            old = type(node.ops[0]).__name__
            node.ops[0] = CMP[type(node.ops[0])]()
            return f"satır {line}: {old}→{type(node.ops[0]).__name__}", ast.unparse(new_tree) + "\n"
        if kind == "bool" and isinstance(node, ast.Constant):
            node.value = not node.value
            return f"satır {line}: bool ters çevrildi", ast.unparse(new_tree) + "\n"
        if (
            kind == "number"
            and isinstance(node, ast.Constant)
            and isinstance(node.value, (int, float))
            and not isinstance(node.value, bool)
        ):
            node.value = node.value + 1
            return f"satır {line}: sabit+1", ast.unparse(new_tree) + "\n"
    return None


def _clone(source_repo: Path, target: Path) -> bool:
    result = subprocess.run(
        ["git", "clone", "--quiet", str(source_repo.resolve()), str(target)],
        capture_output=True, text=True, timeout=120,
    )
    return result.returncode == 0


def _commit(clone: Path) -> None:
    for cmd_args in (["add", "-A"], ["-c", "user.name=k", "-c", "user.email=k@l", "commit", "-q", "-m", "mutant"]):
        subprocess.run(["git", *cmd_args], cwd=str(clone), capture_output=True)


def run(repo: Path, eval_set_file: Path, test_command: str, max_mutants: int = 12) -> dict:
    target_file = repo / "sicaklik.py"
    if not target_file.exists():
        return {"hata": "sicaklik.py yok", "mutantlar": [], "mutasyon_skoru": 0.0}
    source = target_file.read_text(encoding="utf-8")
    total = len(_candidates(ast.parse(source)))
    records: list[dict] = []
    tmp = Path(tempfile.mkdtemp(prefix="kovan-mutasyon-"))
    try:
        for i in range(min(max_mutants, total)):
            generated = generate_mutant(source, i)
            if generated is None:
                continue
            description, new_source = generated
            clone = tmp / f"m{i}"
            if not _clone(repo, clone):
                continue
            (clone / "sicaklik.py").write_text(new_source, encoding="utf-8", newline="\n")
            _commit(clone)
            eval_result = eval_run_fn(clone, eval_set_file)
            try:
                tests_ok, _ = run_test_command(clone, test_command)
            except Exception:
                tests_ok = False
            killed = eval_result["skor"] < 1.0 or not tests_ok
            records.append(
                {
                    "mutant": i,
                    "aciklama": description,
                    "eval_skor": eval_result["skor"],
                    "testler_gecti": tests_ok,
                    "olduren": "ikisi" if (eval_result["skor"] < 1.0 and not tests_ok) else
                               ("eval" if eval_result["skor"] < 1.0 else ("tests" if not tests_ok else "hayatta")),
                    "oldu": killed,
                }
            )
            shutil.rmtree(clone, ignore_errors=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    killed_count = sum(1 for r in records if r["oldu"])
    return {
        "aday_sayisi": total,
        "denenen": len(records),
        "olen": killed_count,
        "mutasyon_skoru": round(killed_count / len(records), 3) if records else 0.0,
        "hayatta_kalanlar": [r for r in records if not r["oldu"]],
        "mutantlar": records,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="KOVAN mutasyon testi")
    parser.add_argument("--repo", default=str(find_resource("ornek-repo")))
    parser.add_argument("--set", default=str(find_resource("eval_set/sicaklik-v1.jsonl")))
    parser.add_argument("--test-command", default="python -m unittest discover -s tests -t .")
    parser.add_argument("--max", type=int, default=12)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    result = run(Path(args.repo), Path(args.set), args.test_command, args.max)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Aday: {result['aday_sayisi']} · Denenen: {result['denenen']} · Ölen: {result['olen']} "
              f"· Mutasyon skoru: {result['mutasyon_skoru']:.0%}")
        for r in result["mutantlar"]:
            state = "ÖLDÜ" if r["oldu"] else "HAYATTA"
            print(f"  m{r['mutant']:02} {r['aciklama']:34} eval={r['eval_skor']:.3f} "
                  f"tests={'OK' if r['testler_gecti'] else 'DUŞTU'} → {state}")
    return 0 if result.get("olen", 0) > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
