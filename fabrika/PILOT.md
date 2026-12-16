# KOVAN dry pilot — week 0 protocol

> Goal: run the factory on **real work in this repo** and measure
> whether the machine works end to end — before any live-model pilot.
> Dry mode is synthetic by design; this pilot measures capacity,
> queue progression and evidence plumbing, **not** real model quality.

## Inputs (decided 2026-12-15)

| Input | Value | Source |
|---|---|---|
| Target repo | `kovan-fabrika` itself (self-hosting) | maintainer choice |
| Review capacity | 3.0 focused hours/day | `user.yaml` convention |
| Mode | dry (offline, zero tokens), week 1 | maintainer choice |
| Backlog | `loop/pilot-backlog.yaml` (6 real remaining-work items, 1 dependency chain, 1 C3) | derived from EVIDENCE-UPDATE |
| State | `loop/state/pilot-tamamlanan.jsonl` (gitignored) | completed-file convention |

## Daily loop

```bash
cd fabrika/loop
python kovan.py plan --backlog pilot-backlog.yaml --hours 3 \
    --completed state/pilot-tamamlanan.jsonl
python kovan.py run --backlog pilot-backlog.yaml --hours 3 \
    --run-id pilot-<day> --completed state/pilot-tamamlanan.jsonl
```

Notes:

- Dry completion records carry `mode: dry` and never count as live
  delivery evidence (issue #1 semantics).
- A C3 item never consumes capacity; it lands in the human queue.
- Week-0 day 1 deliberately uses `--canary 1` so day 2 can prove the
  cross-run dependency (PILOT-2 waits on PILOT-1).

## Weekly measurement

```bash
python retro.py --runs runs --out reports --json
python kovan.py metrics --runs runs
```

Report, per SYSTEM.md §9 definitions:

- **GPK proxy** (retro): first-decision acceptance rate. In dry mode
  this is a *fixture* number (`kuru_senaryo` fails ~35% of first
  attempts by design) — it validates plumbing, not model quality.
- **Review-hours/PR ≤ 1.0 target**: estimated from `capacity.py`
  (LOC/500 + 0.25) until observed review time is recorded.
- Escaped regressions (KKA) and human-fix lines (DSP) stay
  "not measured" until live mode runs on real diffs.

## Exit criteria (to live pilot)

1. Queue progresses across ≥2 consecutive dry runs via the completed
   file (blocked/deferred never recorded as done).
2. Capacity plan matches the 3.0 h/day envelope; no item is deferred
   forever (dependency chain resolves across runs).
3. Retro/log-health/drill green on pilot artifacts.
4. Maintainer records the live-pilot go decision (BYOK key, target
   repo diffs, frozen eval set for that repo).

## Week 1 live (started 2026-12-16)

Go decision: maintainer chose the live pilot on 2026-12-16 (exit
criterion 4 satisfied). Local model only — no paid API:

| Input | Value |
|---|---|
| Endpoint | `http://localhost:11434/v1` (Ollama, OpenAI-compatible) |
| Producer model | `qwen3:8b` |
| Reviewer model | `qwen2.5:7b-instruct` (different weights: producer ≠ approver) |
| Key | dummy `local` in the gitignored `.anahtar` file |
| Target | fresh clone of `loop/ornek-repo` in a temp dir (never the checkout: measurement resets the target) |
| Backlog | `loop/pilot-live-backlog.yaml` (3 additive tasks, chain 1→2→3) |
| Verification | clone's real test suite + frozen 90-case eval set |

Measure per run: first-turn acceptance (GPK), revisions per task,
gate failure reasons, wall time; diffs persist under
`runs/<run-id>/diffs/`. Results are recorded in
EVIDENCE-UPDATE.md weekly; a run that leaves the clone dirty is a
stop-and-fix event, not data.

**Accumulation rule (learned week 1):** each task is measured
against the clone's HEAD — accepted diffs are reset, not carried.
For chained tasks (2 depends on 1), apply the accepted diffs from
`runs/<run-id>/diffs/` onto the clone and commit them as the new
pilot base between runs, or the dependent task measures against a
tree missing its prerequisite.

**Week-1 outcome (2026-12-16):** 2 of 3 chained tasks accepted live
(LIVEW1-1, LIVEW1-2); LIVEW1-3 (test-writing) rejected across
five runs, including two with the coder-tuned
`qwen2.5-coder:7b` and an explicit prompt import rule — both
models omit import-line updates for new names. Recorded in
EVIDENCE-UPDATE §45–§51. Week 2 candidates: split test tasks from
feature tasks in the backlog, or a stronger/cloud model for
test-editing work; feature-function tasks are proven viable
locally end to end.

## Week 2 live (started 2026-12-16)

Feature-only backlog (`loop/pilot-live-week2-backlog.yaml`): three
additive `sicaklik.py` tasks in a chain (median, fahrenheit→kelvin,
range dict). No test-file edits — week 1 proved local 8B models
omit import updates there (§51). Producer is `qwen2.5-coder:7b`
(coder-tuned, downloaded for week 2), reviewer stays
`qwen2.5:7b-instruct`. Accumulation protocol from week 1 applies:
one canary task per run, accepted diff committed to the clone
between runs, completed file carries the live records. Feature
correctness beyond the gates (existing suite + 90-case eval stay
green) is spot-checked by the operator with direct value probes,
recorded in the evidence log.

**Week-2 outcome (2026-12-16):** chain 0 of 3 — LIVEW2-1 rejected
in runs 13–15 across both local models (fabricated/omitted context
lines, one live provenance rejection that isolated replay could
not reproduce; §52–§54). Retries stopped on purpose: four
consecutive diffs failed on context fidelity despite recount,
relocation, line numbers and prompt examples — a model-capability
boundary, not pipeline mechanics. Week 3 candidates: a
stronger/cloud producer for feature tasks, or accept the local
ceiling and keep live runs to smoke-level verification.

**Cloud rerun (2026-12-16):** with a BYOK DeepSeek key
(`deepseek-chat` @ `https://api.deepseek.com`, local
`qwen2.5:7b-instruct` reviewer), all three week-2 tasks were
accepted on the first attempt in 47 s total (run `livew2-cloud1`),
against the accumulated clone base. Operator probes verified the
new functions' values directly, and the accumulated suite stayed
green. Local-vs-cloud week-2 record: 0/3 vs 3/3 first-turn —
producer model choice, not pipeline mechanics, is the week-2
limiter. Details in EVIDENCE-UPDATE §57.

## Week 3 live (started 2026-12-16)

Producer: cloud `deepseek-chat` (BYOK, §57 setup), reviewer local
`qwen2.5:7b-instruct`. Backlog
`loop/pilot-live-week3-backlog.yaml`: classification + weighted
average features, then tests for the accumulated week-1/2
functions. Target is the accumulated pilot clone (week-1 + week-2
accepted diffs committed as base); one canary task per run with
operator accumulation between runs, per the week-1 rule.

**Week-3 outcome (2026-12-16):** 2 of 3 tasks accepted first-turn
with the cloud producer (classification, weighted average);
the test-writing task was rejected in two runs — the model
unpacks `sicaklik_araligi`'s dict return as a tuple, a stable
semantic error imports alone don't fix. Retries stopped;
recorded in EVIDENCE-UPDATE §60.

## Kill / pause criteria

- Dry mechanics require code changes beyond config/backlog edits →
  stop and treat as product bugs, not pilot data.
- Any dry record leaking into live evidence → stop (mode separation
  is a hard invariant).
