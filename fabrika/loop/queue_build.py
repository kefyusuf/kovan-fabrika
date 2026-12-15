"""KOVAN — evidence-backed work proposal builder (the queue feeds itself).

Rule: the factory does not generate WORK for itself; it generates PROPOSALS
backed by evidence. Proposals are written to `backlog-proposals.yaml` and wait
for human approval (C1/C2). Nothing enters the production queue unapproved.

Input: ledgers (recurring lessons, occupancy), the latest shift report
(breakage scenarios), skill status.
Output: backlog-proposals.yaml + oneri-raporu.md (every proposal has evidence).

Usage:
    python queue_build.py --runs runs --shift-runs vardiya-runs --out .
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import console

console.prepare()

from resources import find_resource  # noqa: E402
from skill import skills_tara  # noqa: E402


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s.strip()]


def _latest_shift_ledger(shift_runs: Path) -> dict | None:
    candidates = sorted(shift_runs.glob("*/ledger.jsonl"))
    if not candidates:
        return None
    breakage = None
    for record in _read_jsonl(candidates[-1]):
        payload = record.get("payload", {})
        if payload.get("type") == "kirilma_raporu":
            breakage = payload.get("veri", {})
    return breakage


def propose_items(runs: Path, shift_runs: Path) -> list[dict]:
    proposals: list[dict] = []

    # 1. Recurring lesson → skill coverage proposal (C1)
    fingerprints: Counter = Counter()
    gate_name: dict[str, str] = {}
    for lesson_file in sorted(runs.glob("*/lessons.jsonl")):
        for record in _read_jsonl(lesson_file):
            fp = record.get("fingerprint")
            if fp:
                fingerprints[fp] += 1
                gate_name.setdefault(fp, record.get("gate", "?"))
    for fp, count in fingerprints.most_common(2):
        if count >= 3:
            gate = gate_name.get(fp, "?")
            proposals.append(
                {
                    "id": f"O-{len(proposals) + 1:02}",
                    "baslik": f"{gate} kapısı tekrarını azaltacak beceri kapsamı",
                    "sinif": "C1",
                    "loc": 120,
                    "oncelik": 2,
                    "gerekce": f"Aynı hata sınıfı {count} kez tekrar etti; beceri kapsamı genişletilmeli.",
                    "kanit": {"fingerprint": fp, "seen": count, "gate": gate},
                }
            )

    # 2. Breakage scenario → gate profile proposal (C3)
    breakage = _latest_shift_ledger(shift_runs)
    if breakage and breakage.get("kirilma_senaryolari"):
        kinds = ", ".join(breakage["kirilma_senaryolari"])
        proposals.append(
            {
                "id": f"O-{len(proposals) + 1:02}",
                "baslik": f"Canlı profilde yakalanmayan türler için kapı: {kinds}",
                "sinif": "C3",
                "loc": 80,
                "oncelik": 1,
                "gerekce": "Kırmızı takım, canlı profilin bu hata türlerini kaçırdığını ölçtü.",
                "kanit": breakage,
            }
        )

    # 3. High occupancy → capacity plan (C1)
    summaries = sorted(runs.glob("*/ozet.json"))
    if summaries:
        latest = json.loads(summaries[-1].read_text(encoding="utf-8"))
        if float(latest.get("doluluk", 0)) > 0.85:
            proposals.append(
                {
                    "id": f"O-{len(proposals) + 1:02}",
                    "baslik": "Ertelenen işler için ayrı kapasite günü",
                    "sinif": "C1",
                    "loc": 60,
                    "oncelik": 3,
                    "gerekce": f"Son koşu doluluğu %{float(latest['doluluk']) * 100:.0f} — kuyruk büyüyor.",
                    "kanit": {"doluluk": latest.get("doluluk"), "ertelenen": latest.get("ertelenen")},
                }
            )

    # 4. No active skill → memory maintenance (C1)
    skills = skills_tara(find_resource("skills"))
    if skills and not any(s.get("durum") == "active" for s in skills):
        proposals.append(
            {
                "id": f"O-{len(proposals) + 1:02}",
                "baslik": "Beceri adaylarını insan onayına sun",
                "sinif": "C1",
                "loc": 40,
                "oncelik": 2,
                "gerekce": "Aday var, aktif beceri yok — öğrenme birikiyor ama kullanılmıyor.",
                "kanit": {"aday": len(skills)},
            }
        )
    return proposals


def write_items(proposals: list[dict], out: Path) -> tuple[Path, Path]:
    out.mkdir(parents=True, exist_ok=True)
    yaml_path = out / "backlog-proposals.yaml"
    items = [
        {
            "id": p["id"],
            "baslik": p["baslik"],
            "sinif": p["sinif"],
            "loc": p["loc"],
            "oncelik": p["oncelik"],
            "dokunur": [],
            "gerekce": p["gerekce"],
        }
        for p in proposals
    ]
    header_lines = ["# KOVAN — kanıtlı iş önerileri (insan onayı bekler)"]
    header_lines.append("# Onaylanmadan üretim kuyruğuna girmez. Kanıt: oneri-raporu.md")
    import yaml

    yaml_path.write_text(
        "\n".join(header_lines) + "\n" + yaml.safe_dump({"isler": items}, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    report_path = out / "oneri-raporu.md"
    lines = ["# İş Önerileri — kanıtlı", ""]
    lines += [
        f"## {p['id']} — {p['baslik']}\n\n"
        f"- Sınıf: **{p['sinif']}** · LOC: {p['loc']} · Öncelik: {p['oncelik']}\n"
        f"- Gerekçe: {p['gerekce']}\n"
        f"- Kanıt: `{json.dumps(p['kanit'], ensure_ascii=False)[:300]}`\n"
        for p in proposals
    ] or ["Öneri yok — tüm göstergeler normal."]
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return yaml_path, report_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="KOVAN kanıtlı iş önerisi üreticisi")
    parser.add_argument("--runs", default=str(Path.cwd() / "runs"))
    parser.add_argument("--shift-runs", default=str(Path.cwd() / "vardiya-runs"))
    parser.add_argument("--out", default=str(Path.cwd()))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    proposals = propose_items(Path(args.runs), Path(args.shift_runs))
    yaml_path, _report_path = write_items(proposals, Path(args.out))
    if args.json:
        print(json.dumps({"oneriler": proposals, "yaml": str(yaml_path)}, ensure_ascii=False, indent=2))
    else:
        print(f"Öneri: {len(proposals)}")
        for p in proposals:
            print(f"  {p['id']} [{p['sinif']}] {p['baslik']}")
        print(f"Dosya: {yaml_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
