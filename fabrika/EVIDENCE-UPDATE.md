# Evidence Update — Concept Corrections After Deep Research

**Date:** October 22, 2026
**Source:** [`../arastirma/KOVAN-DERIN-ARASTIRMA-2026-10-22.md`](../arastirma/KOVAN-DERIN-ARASTIRMA-2026-10-22.md)
**Purpose:** The research validated some of the concept's sentences and turned
others into ones that need fixing. This file keeps, in one place, what changes
in which document.

---

## 1. Three corrections (claim → evidence)

### D1 — "The self-learning factory" phrase must be narrowed

**Old sentence:** "KOVAN is a factory that learns overnight and improves its
own structure."
**Problem:** Systems in the literature (DGM, SICA) do not change model
weights; they change the **skeleton** (agent code, tools, control flow,
prompts). DGM says "frozen pretrained FMs" in its own text; `DGM_outer.py` is
fixed, i.e. the search procedure does not evolve.
**New sentence:** "KOVAN is a factory that evolves **its skeleton, its
skills, and its gate set** under a frozen model. Weight learning is out of
scope."
**Impact:** README §3 (İ4), LEARNING §1 and §6.4, ADR-F03.

### D2 — Not "the spec requirement is fading" but "the approval gates are being lifted"

**Old sentence:** "Spec-driven tools reduce the spec requirement; it turns
into a spec-maintenance burden."
**Problem:** Primary documents show the artifact is preserved: Kiro "all
three artifacts without approval gates"; Spec Kit "independent entry points,
not mandatory phases"; GSD quick "skips research, discussion, plan-checker,
verifier" but produces `PLAN.md`+`SUMMARY.md`. The "maintenance burden"
rationale does not exist in the official documents. The single exception is
BMAD: "small changes go straight to build".
**New sentence:** "In 2026, tools made the **approval gates** conditional;
the spec artifact is mostly preserved. What was removed, if it was a gate,
was evidence."
**Impact:** PRD FR-02/FR-05, ADR-F05, LEARNING §3 (the funnel), QUALITY §2.

### D3 — The "night shift" is not a calendar gain, it is a WIP increase

**Old sentence:** "7 hours of night production, a morning report."
**Problem:** As production capacity grows, acceptance capacity stays fixed:
PR volume ×2, median review time +441.5%. Night production grows the morning
queue; the flow does not speed up.
**New sentence:** "The night shift takes on **as much work as the morning
review capacity**. Production above capacity grows debt, not quality."
**Impact:** README §3 (İ6), ORGANIZATION §6, ROADMAP H5–H6, `loop/goal.yaml`
(max_parallel_workers).

---

## 2. Four additions (not in the concept)

### E1 — The review budget formula

```
Weekly review load (hours)  = Σ_PR ( LOC_PR / 500 ) + 0.25 × PR_count
Queue delay (M/M/1)         = (ρ / (1-ρ)) × (1/μ)
WIP limit (Little)          = target cycle time × daily PR count
```

Calibration: 400 LOC ≈ 0.8–1.0 h (Cisco/SmartBear); with μ=10 PR/day,
ρ=0.625 → ~4 h (Google <4 h), ρ=0.80 → 9.6 h, ρ=0.89 → ~19 h (Faros 441%),
ρ=0.95 → 45.6 h. Queue *length* and queue *time* must not be confused.
**Where:** PRD §9 ("review-hours/PR" instead of BMP), QUALITY §4,
ORGANIZATION §8.

### E2 — The seeded error set

The only method that measures whether the gates really catch: inject known
errors into a PR and measure the gate's catch rate. The defect-catch rate of
agent-to-agent review is **unmeasured** today; the nearest data is
observational (73.8% of comments change code, but that is not "caught an
error").
**Where:** QUALITY §3.1 (a new set type: `seeded`), ROADMAP H3.

### E3 — Judge calibration

In LLM-as-judge, raw agreement inflates chance-corrected κ by 33.8–41.3
points; "85% agreement" ≈ κ 0.48. Therefore:
- The gate report gives **κ**, not raw agreement.
- Position/length bias is tested.
- The judge is never a single gate.
**Where:** QUALITY §2.2 and §7.

### E4 — Identity, isolation, rollback

- No secret goes into the agent environment; short-lived identity via OIDC,
  scoped to the repo/branch.
- File and network isolation go **together**; if one is missing, the other
  is useless.
- `soft-delete` + backup isolation + a rollback drill.
- The reference incident: a database deleted in 9 seconds; the root cause
  was backups reachable with the same token.
**Where:** GOVERNANCE §2, §4, §8; `loop/goal.yaml sandbox`.

---

## 3. The six principles validated

| Principle | Evidence status |
|---|---|
| İ1 No evidence, no work | **Validated** — benchmark retirement, κ inflation, test hacking |
| İ2 Two gears | **Validated** — the production/acceptance separation |
| İ3 The immutable core | **Validated** — DGM keeps the search procedure fixed |
| İ4 Learning = file | **Validated** — memory is literally files; the alternative is not pursued |
| İ5 The evaluator can game it | **Validated** — three independent evidence lines |
| İ6 Production = review capacity | **Validated and quantified** — the formula was added |

---

## 4. Document mapping (the corrections to be applied)

| Document | Section | Change |
|---|---|---|
| `README.md` | §3 İ4, İ6 | The D1 and D3 sentences |
| `PRD.md` | §7 FR-02, FR-05; §9 | D2; the review-hours metric |
| `ARCHITECTURE.md` | §8 | The WIP limit formula |
| `ORGANIZATION.md` | §6, §8 | Night capacity; the review-hour scorecard |
| `LEARNING.md` | §1, §6.4 | D1; the "skeleton evolution" definition |
| `QUALITY.md` | §2, §3, §4, §7 | E2, E3, review-hours |
| `GOVERNANCE.md` | §2, §4, §8 | E4 |
| `ROADMAP.md` | H3, H5–H6 | The seeded set; night capacity |

These corrections have **not yet been applied**; this file is the auditable
list of the changes to be applied. Application is a separate work item
(v0.2).

---

## 5. New open questions

1. **How is the seeded error set built?** From error injection over the past
   100 PRs, or synthetic?
2. **How is review time measured?** Can session time be extracted from
   GitHub event logs?
3. **Where does the human label for κ calibration come from?** Who is the
   labeler in a one-person setup?
4. **How is night capacity capped?** How many PRs can you review in the
   morning; has that number been measured?
5. **In which files is "skeleton evolution" allowed?** `skills/`, `kadro/`,
   `loop/` — which is C1, which C3?

---

## 6. The single decision proposal

Two items should be added to the v0.2 scope:
1. **The review budget + the review-hours metric** (caps the night capacity).
2. **The seeded error set** (measures whether the gates really catch).

Both can be added to the existing architecture; they need no new component.
And both establish the only measurable ground of the "factory" claim.

---

## 7. The live-profile deviation (S2 · November 4, 2026)

The real model connection (adapter_http.py) and the real verification layer
(verify.py) went live. Two records:

1. **The runner boolean-signal bug was fixed.** On a gate carrying a
   `signal` field, a boolean `False` was counted as the numeric `0.0` and
   passed the gate. Now a boolean signal is treated as boolean under all
   conditions; a regression test was added (test_runner:
   `test_bool_signal_with_signal_field_is_boolean`).
2. **The live profile (gates-live.yaml):** the review and eval gates are
   temporarily *advisory*. Rationale: in S2 these gates produce no signal.
   This is not a loosening but a deferral: every line carries a dated
   rationale and, in S3 (eval v1 ≥50 cases + an independent reviewer), they
   return to blocking. The gate was **not removed**; a gate producing no
   signal already fails closed.

---

## 8. The S3 update (November 4, 2026)

1. **Eval v1 is live and blocking.** `eval_set/sicaklik-v1.jsonl` — a frozen
   90-case set (the golden values come from the existing reference behavior;
   the set catches behavior change, it does not prove mathematical
   correctness). `eval_run.py` applies the diff to the repo and runs the
   set, blocking at a 0.90 threshold. The broken-formula diff dropped the
   score below 0.90 (verified in a test). In the live profile, eval is now
   `blocking: true`.
2. **The set-writer error was also caught:** in the first set the `ortalama`
   cases produced 7 inconsistencies because of argument unpacking; the score
   dropped to 0.922. The set was fixed → 90/90. Lesson: the eval set must
   also pass the gate.
3. **The independent reviewer contract:** `reviewer.py` — a second model
   endpoint, a structured decision JSON, approval without a rationale
   auto-rejected. When `--inceleme-url` is given, the review gate escalates
   to programmatic blocking and the decisions land in the report; without
   it, it stays advisory.
4. **The night line runs (dry mode).** `shift.py`: sourced notes from
   local sources (15 claims), skill candidates from recurring lessons
   (seen ≥ 2), a seedtest-based break report (the type the live profile
   missed: a design error), a measurement-planned ADR draft from ledger
   statistics, and a 5-section morning report. C2 is closed at night; when
   a model connects, the same line switches to the adapter, the file
   contract does not change.
5. **The loop goal went live (November 4, 2026).** `kovan.py durum` — the
   cross-metrics of all runs (accept/block/reject, revisions, average
   occupancy, the most-falling gates, recurring lessons, the shift count).
   A **KOVAN-Gece** task was installed into Windows Task Scheduler: every
   night at 23:00 local python, dry mode (zero tokens); outputs go under
   `runs/` and `vardiya-runs/` + a log side file. Removal: `task-remove.ps1`.
   When the model key arrives, an `--adapter http` line is added inside
   `night-run.ps1`; the line stays the same. The task was verified by running
   it once by hand (gece-20261104-2026 / vardiya-20261104-2026; both ledgers
   sound).
7. **The provenance signal was tied to a real measurement.** `compliance.py`:
   extracts the new import roots from the diff; stdlib is free, third-party
   is free only if it is on the `compliance-allowlist.yaml` list, and a
   dependency-file change is REJECT (C3). This way all four blocking gates
   in the live profile (policy, tests, provenance, eval) run on real
   measurement; review is conditional (the reviewer), cost warns. SBOM
   (SPDX) and copy-code detection are in S4.

---

## 9. S4 first step — the "careful turn" (November 4, 2026)

No existing test broke (93 → 103, all green); the ornek-repo working tree is
clean; the previous two ledgers unchanged.

1. **The SBOM seed (`sbom.py`):** the repo's .py files are scanned with
   `ast` (no exec); stdlib and local modules do not enter the SBOM,
   third parties become SPDX 2.3 Packages (version if installed, otherwise
   NOASSERTION). ornek-repo: packages = 0 (only stdlib + local).
2. **Copy suspicion (compliance.py):** a Copyright/SPDX header in the added lines
   → provenance False, rationale "human decision". seedtest's `kopya_kod`
   error type is now tied to a measurable signal.
3. **`verify.py --geri-al`:** turns the repo back to HEAD and reports
   cleanliness.
4. **`kovan.py --kanarya N`:** only the first N of the accepted tasks run;
   the rest are counted as having spent capacity (honest accounting) and the
   report heading gets a CANARY stamp.
5. **Reading versions from the lock file:** `sbom.py` prioritizes the pinned
   versions in requirements/pyproject; the module→distribution mapping is
   resolved with `packages_distributions()` (yaml → PyYAML).
6. **Duplicate function detection (uyum):** if the function names added by
   the diff intersect with those in the repo, it lands in `uyum_not` — not
   blocking, a review signal. Not fail-closed: the information layer.
7. **The egress record (adapter_http):** if `--egress-log` is given, every
   external call is written to JSONL (ts, host, model, result) — the first
   concrete piece of the GOVERNANCE §4 audit item.

---

## 10. The first autonomous night + the first system-caught defect (November 5, 2026)

**KOVAN-Gece ran by itself at 04.11.2026 23:00** (LastTaskResult 0):
- kovan: 4 accepted / 1 block (K-107, policy) / 1 revision; ledger 6 records
  sound;
- vardiya: 15 sourced claims, a skill candidate, a break report, an ADR
  draft, a morning report;
- No C2 was written (compliant with constitution art. 3).

**The defect the system caught itself:** the skill candidate was being
regenerated every night (3 copies had accumulated). A recurring lesson is
not recurring "new learning" — distillation was made idempotent: candidates
are written to a shared directory, not written if present, and
`beceri_adayi_zaten_var` lands in the ledger. Regression test: over two runs
the file count does not grow, and the report writes "Zaten adaydı".

---

## 13. The release package (November 10, 2026)

1. **Security: dirty-tree protection.** `verify.uygula` now REFUSES to
   apply if `git status --porcelain` is dirty — in live mode it cannot wipe
   the user's uncommitted work with `reset --hard` (fail-closed, tested).
2. **Installation:** `fabrika/pyproject.toml` + entry points
   (`kovan/vardiya/tatbikat/beceri`). Evidence: after
   `pip install -e fabrika --no-build-isolation`, `kovan plan` ran from the
   repo root; the capacity valve correctly deferred K-103 at hour=2. Note:
   since py-modules live under `loop/`, the `package-dir` mapping was
   needed.
3. **Configuration:** `loop/user.yaml` — user defaults apply to all
   subcommands, CLI overrides. The argparse trap (the subparser default
   overriding the main default) was documented with a test.
4. **README.en.md** (an English quick start + security warnings) and **CI**
   (`.github/workflows/tests.yml`: 15 test files + the drill).
5. **.gitignore:** run evidence, logs, and key files excluded.

**The public-use target:** a self-hosted, bring-your-own-key developer.
A hosted service (SaaS) is the X2 non-goal (GOVERNANCE).

---

## 12. The S4 closing pieces (November 10, 2026)

1. **Copy-code block detection (level 2):** `uyum.kopya_blok_tara` — the
   diff is applied to a temporary clone; the new function bodies are
   compared against the repo's functions using a **structure signature**
   (an identifier/number/text-masked token sequence). Threshold: ≥12 lines,
   similarity ≥0.90; excluding its own former self. Evidence demo: a copy of
   the `istatistik` function with renamed variables scored 1.0 → provenance
   False. Live profile: copy suspicion makes provenance False (fail-closed,
   a human decision is required).
2. **The S1 runbook drill (`drill.py`):** a normal run, ledger
   verification, stopping with STOP, rollback on a dirty clone — 4/4 PASS.
   The CRLF comparison bug in A4's first version was fixed with the
   `git status --porcelain` criterion.
3. **Canary accounting:** `--kanarya N` reduces the running tasks to N; the
   remaining tasks are counted as having spent capacity (they enter the
   ledger as deferred).
4. **The weekly retro automation (`retro.py`):** computes the GPK proxy from
   the ledger (the first decision counts as the first pass if it is
   accepted), extracts the gate trend, and produces **runnable mechanical
   checks** (the ORGANIZATION §6 rule). Known limit: the GPK proxy mixes all
   runs — run-based separation is S3b.
5. **An A5 chaos step for the drill:** interruption → resume; the runner
   does not repeat an accepted task and retries the dropped one in the next
   shift (the fail-closed behavior was proven with the drill — 5/5 PASS).

**Remaining:** input only — the API key (live measurement) and a real
backlog (GPK/MBB). Also, mutation testing is live: **all** of the first
6 mutants were killed by eval and the real test run — the "gates catch"
claim is now enforcement-proven (a continuation of §12, November 10, 2026).

---

## 11. The first skill was activated (November 5, 2026)

**First the system twice REFUSED to approve itself** (art. 2 working):
`AKTİFLEŞTİRME RED: insan onay notu yok`. Then the founder was asked for the
decision (ask_user) and the approval was recorded.

- **The skill:** `tests-kapisi-tekrar-dusmesi` v0.2.0 — the procedure was
  turned into real code: `skill.test_zayiflatma_tespiti(diff)` (5 test
  cases: deletion, `assert True` weakening, a legitimate swap, outside
  tests/, file deletion).
- **Conditional execution:** the runner applies the skill only while
  `status: active`; a proposed skill cannot affect the pipeline (the code
  counterpart of art. 6).
- **Live simulation evidence:** the patch passing with `assert True` →
  `tests=False`, note: "beceri taraması: assertion zayıflatıldı", a usage
  record landed in `kullanim.jsonl` (ÖVD is now measurable).
- **The life cycle:** proposed → active → stale (90 days) → archived;
  activation criteria: the skill's test passes + evidence ≥ 2 tasks + human
  approval. The decay report: `skill.py report`.

**The learning loop closed end-to-end for the first time:** error → lesson →
skill candidate → human approval → active skill → enforcement in the
pipeline → the usage counter. No weight learning; **file learning** (İ4).

---

## 14. Queue progress live (November 10–16, 2026)

**Real autonomous-operation data:** between November 4–15, **10 night runs**
(Scheduler, LastTaskResult always 0) + **the first weekly retro (W46)** +
the first drill run. Total: 34 accepted / 8 blocked, all ledgers sound.

This week's three fixes:
1. **The drill log encoding bug:** Windows redirection produced a
   UnicodeEncodeError on a Turkish character; the task looked "successful"
   but the log was cut short. Fixed with `PYTHONIOENCODING=utf-8` +
   `Out-File -Encoding utf8`; verified with a manual run (5/5 PASS, the log
   is readable).
2. **Source rotation for the night line:** instead of the same 15 sources
   every night, the read ones are written to history
   (kaynak-gecmisi.jsonl) and the unread ones are scanned; when all are
   exhausted, they are re-read with an explicit "TEKRAR TARAMA" (rescan)
   mark. In the first turn, a resolved-path bug in the rotation code
   silently led to 0 sources being read — caught from the board, fixed,
   tested.
3. **The completion-aware queue:** with `--tamamlanan`, accepted tasks are
   recorded and skipped the next night — the queue advances. The fix:
   blocked tasks were also being recorded (the recurring-violation trend
   would have been lost); only accepted tasks are recorded, blocked ones
   are retried the next night (fixed with a test).

**ÖVD's first real data:** a single active skill (tests-kapisi-tekrar-
dusmesi), the usage counter in kullanim.jsonl. The number is still singular;
at the end of the 30-day window, ÖVD = usage / 30 will be measurable.

---

## 15. The print crash of the night runs — root cause and closure (November 16, 2026)

**Symptom:** 10 nights with sound ledgers, the summaries and reports
written; but every night's log had
`UnicodeEncodeError: 'charmap' codec can't encode 'ş'` and
`state/tamamlanan.jsonl` had never been created (the queue was not
advancing).

**Root cause:** when stdout is attached to a PIPE, Python uses the legacy
encoding (cp1252); a Turkish-character `print` kills the process on the last
line. Since all artifacts were written BEFORE the print, the run looked
"successful" — but the exit code was broken and the next step/log was cut
short. Also, `--tamamlanan` was never passed in the old gece-kos version;
that is why the record file did not exist.

**The fix:**
1. `console.py` + 11 CLI entries get `console.hazirla()`: stdout/stderr
   `encoding="utf-8", errors="replace"`. Output is not lost, the process
   does not die.
2. `night-run.ps1` / `week-run.ps1`: `PYTHONIOENCODING=utf-8` +
   `Out-File -Encoding utf8` (the Turkish log is now readable).
3. The `--tamamlanan` path is first taken into a variable and passed
   explicitly.
4. `console` was added to pyproject.toml py-modules (so it is not missing
   from the install).

**Evidence (end-to-end, with the entry the Scheduler uses):**
`night-run.ps1` was run by hand → `runs/gece-20261116-0941`: 5 accepted / 8,
4 accepted + 1 block, ledger OK; `state/tamamlanan.jsonl` was created
(236 bytes, only the accepted ones); the log is **clean** (no Traceback,
Turkish readable). From 23:00 tonight, the queue will advance.

**Lesson:** "artifacts exist" ≠ "the run succeeded". Exit code and log
integrity must enter the board — with this fix, the night report now checks
those too.

---

## 16. Queue progress evidence + the log-integrity net + publish prep (November 16, 2026)

**Queue progress (§15's promise, now real):** `night-run.ps1` was run by hand
→ `state/tamamlanan.jsonl` grew from 5 to 6 records (K-106 accepted and
recorded); blocks/deferrals still do not enter the record (the art. 4 rule
is preserved). The system no longer lives the same night twice: completed
tasks are not selected again.

**The night status ledger (a new safety net):** `night-run.ps1` now checks
both runs' **exit codes** and whether their logs contain a **crash
signature**, writing to `state/gece-durum.log`. The first record:
`20261116-1353 | kovan-cikis: 0 temiz: EVET | vardiya-cikis: 0 temiz: EVET`.

**The retro mechanical check — `python retro.py --log-saglik`:** scans
runs\*.log; reports those containing Traceback/UnicodeEncodeError, exits 1
if anything is broken. Critical finding: the old PowerShell logs had been
written **UTF-16 (with BOM)** — UTF-8 reading could not see "Traceback"
(NULs land between the characters). BOM detection was added and tested
(including a UTF-16 test; retro 6→11 tests). The live scan caught 9 broken
logs; they were moved to `runs/arsiv/` as evidence (outside the scan scope,
kept on disk).

**Publish prep:**
1. `pip install -e fabrika --no-build-isolation` → kovan-fabrika 0.2.1
   installed (editable, loop/); `kovan --help` and `vardiya --help` exit 0.
   Note: the CLI files (backlog etc.) resolve relative to cwd — the entry
   point giving `plan` in an empty directory is expected behavior.
2. CI: `test_queue_build.py` + `test_console.py` added to the test list
   (19 files); the "Log integrity scan" step entered (`--log-saglik`).
3. `.gitignore`: `fabrika/loop/state/` and `fabrika/loop/reports/` added
   (runtime state does not enter the repo; the ledger/evidence stays
   local).
4. Version 0.2.0 → 0.2.1.

**Lesson:** the monitoring chain must be completed — even if artifacts
(summary/report) are written, the exit code + log integrity + queue progress
are separate signals; now all three are recorded (gece-durum.log →
retro --log-saglik → tamamlanan.jsonl).

---

## 17. The industry-norm closure (November 16, 2026)

The norm audit found five gaps; all were closed this turn:

1. **Norm files** (all under fabrika/, Turkish at the time): CHANGELOG.md
   (Keep a Changelog + SemVer; 0.1.0→0.2.1), SECURITY.md (disclosure +
   the BYOK/egress design decisions), CONTRIBUTING.md (the turn norm,
   gate-order immutability, the art. 2 PR rule), CODE_OF_CONDUCT.md (the
   Contributor Covenant 2.1 model). At the repo root,
   `.github/PULL_REQUEST_TEMPLATE.md` + `ISSUE_TEMPLATE/` (bug + feature,
   with norm checklists). LICENSE copied into the package directory as
   Apache-2.0.
2. **pyproject PEP 639:** `license = "Apache-2.0"` (SPDX expression) +
   `license-files = ["LICENSE"]`; 9 classifiers; the `pyyaml>=6,<7` range
   pin; build-system setuptools>=77. **Learned:** once the license
   expression is used, the License classifier is rejected as an *error* by
   setuptools 77+ — the classifier was removed. Evidence:
   `pip install -e fabrika` exit 0; metadata: License-Expression
   Apache-2.0, Requires-Dist pyyaml<7,>=6.
3. **SBOM NTIA hardening:** the root package (the target project's
   name/version from pyproject, else NOASSERTION), a `supplier` for every
   package, DOC→root DESCRIBES + root→package DEPENDS_ON relationships.
   sbom 6→8 tests.
4. **Versioning:** 0.2.1 entered into the changelog; the SemVer norm
   written down.

**Result:** the five gaps in the norm-audit table closed; 162/162 tests.
The only remaining one-line job: `project.urls` — added when the real
GitHub repo address is created (no invented URL was written).

---

## 18. The project-identity decision — ADR-F13 (November 17, 2026)

Name research was done and the decision was recorded as ADR-F13: the brand
**KOVAN**, repo/PyPI **`kovan-fabrika`**, CLI `kovan`. Evidence: bare
"kovan" is taken on GitHub (vertexclique/kovan; boratanrikulu/kovan —
conceptual collision) and the Kovan testnet buries the searches; "fabric"
is polluted in the AI space (danielmiessler/Fabric etc.); a full-string
search for "kovan-fabrika" is empty. pyproject was already compliant; the
only pending item was `project.urls` (once the GitHub repo address is
created). The decision was also written into workspace memory.

---

## 19. Release: the kovan-fabrika repo is on GitHub (November 17, 2026)

**The ADR-F13 decision went into effect.** With the git identity registered
on the machine (kefyusuf; the token used in memory, never printed), the
repo was created and pushed:

- **Repo:** https://github.com/kefyusuf/kovan-fabrika (public, main)
- **Structure:** the repo root = the root README + LICENSE +
  CHANGELOG/SECURITY/CONTRIBUTING/CoC + .github (CI, PR/issue templates);
  the package lives under `fabrika/` — all existing paths (the CI
  working-directory, pip install -e fabrika, .gitignore) stayed unchanged.
- **Excluded:** runtime evidence (runs/, state/, reports/, vardiya-runs/,
  logs, .anahtar*, egress, kullanim.jsonl) and the ornek-repo's git
  history.
- **The security scan:** a credential/token pattern scan across 157 files
  came back clean.
- **The fresh-clone solution:** the tests expect ornek-repo to be a git
  repo; a "Sample repo preparation" step (init+commit) entered CI, and a
  fresh-clone note was added to CONTRIBUTING.
- **§17's last gap closed:** `project.urls` (Homepage/Repository/Changelog)
  entered pyproject; the CI badge on the root README.
- **CI:** the tests workflow started after the push (run 44078529278).

---

## 20. The release CI: the portability fix (November 17, 2026)

The first CI run (run 44078596115) **failed with 3 tests** — all vardiya:
the tests and the night queue depended on non-published workspace files
(`arastirma/…`); inside a fresh clone those files do not exist.

**The fix (the intent preserved, the mechanical dependency removed):**
1. `source-queue.yaml`: the 6 file sources are now inside the repo —
   fabrika/README, SYSTEM, ADR, PRD, QUALITY, EVIDENCE-UPDATE (+ the same
   2 URLs). A fresh clone + CI + local behave the same.
2. The `test_vardiya` rotation tests were made hermetic: a temporary root +
   temporary markdown (with a URL line); the dependency on document
   content — beyond `kaynak_tara`'s "produces records only from URL-carrying
   lines" fact — was removed (the root monkeypatched, finally-restored).
3. `test_verify`/`test_eval_run` expect a real git repo: a "Sample repo
   preparation" step in CI (init+commit), a fresh-clone note in
   CONTRIBUTING.

**Known limitation (accepted):** the new queue's factory documents are
URL-poor (2 URL lines) — the night scan's "sourced claim" output is limited
to the links in EVIDENCE/SYSTEM. When a real backlog + live mode arrive,
the queue will be filled with real targets; feeding the scanner with
invented URLs would violate the evidence-first norm.

**Result:** 162/162 local. The CI re-run was being watched.

**Closure (same day):** a third run with two more fixes — `sys.path.insert`
in `test_console.py` (locally the pip install masked it; on CI
ModuleNotFoundError) and the missing `test_simulation.py` added to the CI
list. The CI result: **success** (run 44081160418) — 20 test files (167
tests) + the retro smoke + log integrity + the S1 drill, green on a fresh
Linux clone. The SYSTEM.md totals row was updated to 167.

---

## 21. The post-release careful audit + the release flow (November 17, 2026)

**CI double-green:** the docs push (a2b95f7) also succeeded — run
44081360845. The badge is active.

**Dependabot security alerts:** opened via the repo API (vulnerability
alerts). Branch protection was deliberately NOT enabled: the stored
credential token's admin scope is unknown; in the single-developer initial
period, a direct push to main is the norm (the art. 2 reviewer rule will be
evaluated once the PR flow starts).

**The night line — the first real evidence of queue progress:** the
November 16/17 runs gave `kabul 0 | blok 1 | dur is_kalmadi` — the
completed ones (K-101…K-106) are NOT SELECTED AGAIN; the only remaining
task waits at the human gate (C1/C3). `state/gece-durum.log` has two clean
records (exit 0, logs YES). The system does not fake work with empty tasks —
an honest standstill.

**The release flow was formalized:** source editing in `Default\fabrika`;
`sync-yayin.ps1` (the project root) mirrors only the tracked file set into
`kovan-fabrika\` (except the evidence directories; the norm files go to the
root, the copies inside fabrika/ are deleted). First-run evidence: with no
changes, git came back CLEAN. The flow: edit → sync → commit → push.

**Remaining thresholds:** the API key (the live line), a real backlog,
optional branch protection.

---

## 22. Capacity lifecycle: dependency readiness across runs (issue #1 · December 15, 2026)

**Finding (from issue #1):** the planner removed completed IDs before
admission, but `accept()` counted only same-round admissions as satisfied
dependencies — a dependent of an already-delivered prerequisite was
deferred forever. `BacklogIsi.task()` dropped dependencies and `Loop`
re-sorted by priority alone, so admission never proved execution
readiness; a single priority-ordered pass could also defer a dependent
before its prerequisite was considered.

**Definitions adopted:** *admitted* (capacity valve accepts) ≠ *runnable*
(dependencies satisfied at execution time) ≠ *gate-accepted* (loop
report) ≠ *delivered* (recorded in the completed file). Only delivered
work satisfies a dependency in a later run. Completion records gained a
`mode` field: `dry` records are not live delivery evidence, legacy
records without `mode` count as dry only, live runs accept only
`mode == "live"`. The >400 LOC and 85% utilization rules are documented
as advisory; the valve enforces capacity, WIP and dependencies only.

**TDD evidence (vertical slices, red → green per slice):** slice 1
capacity (completed prerequisite, higher-priority dependent, missing /
cyclic dependency, duplicate IDs) — red: 2 failures + 1 error, then
23/23 green. Slice 2 runner (prerequisite order, blocked prerequisite
never proposes the dependent, previous-run completion, unknown
dependency waits) — red: `Loop` has no `completed` seam, then 27/27
green. Slice 3 CLI (run1→run2 via a disposable completed file,
failed prerequisite never delivers the dependent in either run,
`plan --completed`, dry/live record separation, duplicate backlog IDs)
— red: dependent ran despite the blocked prerequisite (`accepted=1`),
then 18/18 green.

**Result (local):** full suite green — 20 test files, 183 tests
counted mechanically this revision; retro smoke + log-integrity + S1
drill + compileall all exit 0. Ruff on the touched files shows the
same 24 pre-existing findings as before the change (baseline belongs
to the distribution-assurance work, issue #2). Turkish runtime payload
keys (`id`, `ts`) are unchanged; `mode` is additive.

**PR flow:** branch `fix/1-capacity-dependency-lifecycle` → PR #4.
CI on the PR head (4405638) succeeded — run 49496899131, all 20 test
files + retro smoke + log integrity + S1 drill green on a fresh Linux
clone. Merged under the maintainer's recorded merge-on-green decision
(see the PR body's m.2 note).

---

## 23. CI test inventory: discovery + Python matrix (issue #2 slice 1 · December 15, 2026)

**Finding:** CI enumerated 20 test files by hand, so a new test file
could silently never run; it also exercised only Python 3.12 although
the package declares >=3.11 with 3.11–3.13 classifiers. Worse, plain
discovery (the command the test files themselves recommend) found
only 176 tests: `tests/skills/` had no `__init__.py`, so its 5 gate
tests were invisible to discovery, and two `def test_` lines in
test_verify are fixture strings, not runner tests. The honest
mechanical count was therefore neither 167 (stale) nor 183 (grep).

**Fix (TDD):** a new inventory test pins the contract first — workflow
must use `unittest discover`, matrix must equal the declared
3.11/3.12/3.13, workflow must not enumerate test files, and discovery
must cover every test file and match the SYSTEM.md total. Red: 4/4
failing on the old workflow. Green: `tests/skills/__init__.py` added,
workflow switched to discovery over the matrix, totals corrected to
the discovered 185 (21 test files). Local evidence: `python -m
unittest discover -s tests -t .` — Ran 185 tests, OK; retro smoke,
log-integrity and the S1 drill exit 0; ruff clean on the new files.

**Scope:** this closes the discovery/matrix/count items of issue #2.
Still open under #2: the installed-distribution decision and clean-
environment qualification, gate-order documentation reconciliation
(with an ADR if semantics change), and ruff/mypy baseline wiring.

**PR flow:** branch `fix/2-ci-discovery-matrix` → PR #5. CI succeeded
on all three matrix versions (3.11 / 3.12 / 3.13) — run 49519800451.
Merged under the maintainer's recorded merge-on-green decision.

---

## 24. Lint/type baselines in CI (issue #2 slice 2 · December 15, 2026)

**Finding:** the factory's own gates.yaml declares lint and types
blocking, but CI ran neither tool. Measured baseline: 135 ruff
findings under default rules; mypy could not even start (duplicate
module names from `eval_set/runner.py` and the sample repo), and on
the 19 loop modules it reported 21 errors in 10 files.

**Baseline adopted (pyproject, pinned CI tools ruff 0.17.5 / mypy
2.4.1):** ruff select E/F/I/UP/SIM/RUF with E501 ignored (no
formatter adopted yet) and RUF001–003 ignored (they flag Turkish
runtime strings, which are a product contract); fixture trees
excluded. Mypy at python_version 3.11 over the loop modules; tests
and fixture trees excluded for now, PyYAML override documented.

**TDD evidence:** two inventory tests were added first (workflow
blocks on ruff+mypy with pinned versions and no `continue-on-error` /
`|| true`; pyproject declares both configs) — red on the old workflow,
green after. Clearing the baseline: 94 safe autofixes plus manual
fixes, including three real defects — a possibly-None regex match in
the night scan (`shift.py`), int token types mixed into compliance
structure signatures, and dead mask/skip computations. `ChangeClass`
became a `StrEnum`; `ScriptedAdapter` now takes a `Mapping`.

**Result (local):** discovery Ran 187 tests OK (21 files); `ruff
check .` clean; `mypy` clean on 19 files; retro/log-health/drill/
compileall exit 0.

**PR flow:** branch `fix/2-ruff-mypy-baseline` → PR #6. CI succeeded
on 3.11 / 3.12 / 3.13 with the new lint/type steps — run 49524650229.
Merged under the maintainer's recorded merge-on-green decision.

---

## 25. Installed CLI resource resolution (issue #2 slice 3 · December 15, 2026)

**Finding:** the wheel builds but contains zero data files (23 entries,
all .py). Installed entry points assumed the source checkout layout —
defaults pointed into the module directory (`BURASI/user.yaml`,
`Spec.load(BURASI)`, outputs under `BURASI/runs`) — so a clean
installation could not run `kovan plan`/`run` at all.

**Decision (maintainer, 2026-12-15):** keep the flat module layout and
script mode; resolve resources at runtime instead of migrating to a
package. New `resources.find_resource` searches `$KOVAN_HOME`, then
the module directory, then the working directory. Entry points
kovan/shift/skill/drill use it for config/backlog/spec/allowlist/
source/skills defaults; outputs anchor at the explicit `--out` or
the working directory, never the module directory. Diagnostic tools
without entry points (retro, mutation, simulation, eval_run) still
assume the source layout — recorded as a limitation.

**TDD evidence:** `test_resources` (precedence $KOVAN_HOME > module >
cwd, missing-resource fallback) was red before `resources.py` existed;
an inventory test pins the new `installed-smoke` CI job. Local
evidence: discovery Ran 192 tests OK; ruff and mypy clean (21 files);
`smoke_installed.py` PASS on Windows — wheel built, installed into a
fresh venv outside the checkout, installed `kovan plan` and `run`
executed from a prepared workdir with `$KOVAN_HOME` resources.

**PR flow:** branch `fix/2-installed-resources` → PR #7. CI green
including the new `installed-smoke` job — run 49525827131 (tests on
3.11/3.12/3.13 plus smoke). Merged under the maintainer's recorded
merge-on-green decision.

---

## 26. Gate-order reconciliation (issue #2 slice 4 · December 15, 2026)

**Finding:** three documents stated three gate orders. The executed
decision order (identical in `gates.yaml`, `gates-live.yaml` and
`runner.Spec.defaults()`) is policy → lint → types → tests →
provenance → review → eval → cost; profiles differ only in
`blocking` flags. README/CONTRIBUTING claimed tests/provenance came
before lint/types, and SYSTEM §5 listed gates in fault-ownership
order. QUALITY.md already matched the executed order. SYSTEM's live
note also still called eval warning-only although eval v1 blocks at
0.90.

**Decision (ADR-F14):** `gates.yaml` order is canonical; documents
were reconciled to it with no semantic change. Decision order is
distinguished from measurement collection: live signals are collected
in the adapter's `propose` (real test run, eval, review) before gate
decisions, so fail-fast does not short-circuit measurement cost;
dry signals are fixtures. Order changes require an ADR; profile
blocking changes keep the dated-rationale rule.

**TDD evidence:** a gate-order inventory test (parsed from
`gates.yaml`, asserted against both profiles, README, CONTRIBUTING
and the SYSTEM §5 table) was red on the old documents, green after
reconciliation. Local evidence: discovery Ran 193 tests OK; ruff and
mypy clean.

**PR flow:** branch `fix/2-gate-order-docs` → PR #8. CI green
including installed-smoke — run 49526855663. Merged under the
maintainer's recorded merge-on-green decision.

---

## 27. Hashed dependency lockfiles (issue #9 slice 1 · December 15, 2026)

**Finding:** the only runtime dependency was a floating range and CI
installed it unpinned; tool pins lived in the workflow YAML. Nothing
about a CI environment was reproducible from the repo alone.

**Fix:** pip-compile locks committed under `fabrika/` —
`requirements.lock` (compiled from `pyproject.toml`: pyyaml 6.0.5,
75 wheel/sdist hashes) and `requirements-ci.lock` (from the new
`requirements-ci.in`: pyyaml, ruff 0.17.5, mypy 2.4.1 and transitive
deps, 331 hashes, universal resolution incl. environment markers).
CI installs `-r fabrika/requirements-ci.lock`; the installed-wheel
smoke installs the runtime lock into its clean venv.

**TDD evidence:** inventory tests pin both locks (hashes present,
pyyaml within the declared range, tools pinned at 0.17.5/2.4.1,
runtime lock tool-free) and the workflow's lock-based install — red
before the locks existed. Local evidence: fresh venv installs the CI
lock hash-checked (ruff 0.17.5 / mypy 2.4.1 verified); discovery Ran
195 tests OK; ruff/mypy clean; `smoke_installed.py` PASS (its two-step
install learned from pip's require-hashes mode rejecting the
just-built wheel in the same command).

**PR flow:** branch `fix/9-lockfiles` → PR #10. CI green on
3.11/3.12/3.13 installing from the hashed CI lock, plus
installed-smoke — run 49530614308. Merged under the maintainer's
recorded merge-on-green decision.

---

## 28. SBOM from lockfile (issue #9 slice 2 · December 15, 2026)

**Finding:** `sbom.py` took versions from the installed environment
(its docstring called this the S4 limitation), ignored
`requirements.lock`, named packages by import root (`yaml`), and —
despite the README claim — `kovan run` emitted no SBOM at all.

**Fix:** version sources in priority order: `requirements.lock` >
`requirements.txt` > `pyproject.toml` `==` pins > environment.
Packages are named by distribution with `pkg:pypi/<dist>@<version>`
external references when a version is known. `kovan run` now writes
`sbom.json` into every run directory (dry mode: this package's own
tree, which resolves pyyaml 6.0.5 from the committed lock).
**Format decision:** SPDX 2.3 only for now; CycloneDX dual output is
deferred until a consumer (e.g. release attestation) requires it —
recorded in the `sbom.py` docstring.

**TDD evidence:** lockfile-priority tests (9.9.9 lock beats
environment, 2.0.0 lock beats requirements.txt 1.0.0) and a CLI test
(run emits sbom.json with the lock version) were red before; after
the fix discovery Ran 198 tests OK, ruff/mypy clean, and
`sbom.py --repo fabrika` prints pyyaml 6.0.5 with its purl.

**PR flow:** branch `fix/9-sbom-lockfile` → PR #11. CI green
including installed-smoke — run 49531804065. Merged under the
maintainer's recorded merge-on-green decision.

---

## 29. Tag-driven release workflow (issue #9 slice 3 · December 15, 2026)

**Finding:** version 0.2.1 was declared in pyproject/CHANGELOG but no
git tag or GitHub Release ever existed, so the SemVer claim was
unverifiable and no artifact carried provenance.

**Fix:** `.github/workflows/release.yml` (tag-triggered): verify the
tag matches the pyproject version, build wheel+sdist with locked
tools (`build==1.6.1`, `setuptools==84.2.1` added to
`requirements-ci.lock`, `--no-isolation`), generate the SPDX SBOM,
write `SHA256SUMS`, attach SLSA build provenance via
`attest-build-provenance` (Build L2), and publish a GitHub Release
with notes. Top-level permissions are `contents: read`; write scopes
exist only inside the attest/release jobs. No package-index
publishing. Package version bumped 0.2.1 → 0.3.0 (new functionality
since 0.2.1); CHANGELOG `[Unreleased]` emptied above `[0.3.0]`.

**TDD evidence:** inventory tests pin the release workflow (tag
trigger, build+SBOM+attest+GitHub Release steps, no index publish,
read-only top-level permissions) and version↔CHANGELOG agreement —
red first. Local evidence: the exact build steps simulated with the
locked venv produced `kovan_fabrika-0.3.0` wheel+sdist and an SBOM
listing pyyaml 6.0.5; discovery Ran 200 tests OK; ruff/mypy clean.
The release workflow itself cannot run until a tag is pushed; that
step is staged separately behind maintainer approval.

**PR flow:** branch `fix/9-release-workflow` → PR #12. CI green
including installed-smoke — run 49533106092. Merged under the
maintainer's recorded merge-on-green decision; no tag pushed yet.

---

## 30. First tagged release: v0.3.0 (December 15, 2026)

**First attempt failed honestly:** run 49533742415 built and attested
the artifacts, then the release step failed — `gh` found no git
repository because that job has no checkout. PR #13 added the
explicit `GH_REPO` binding (inventory-tested), the maintainer
approved re-tagging, the tag was deleted (no release existed yet)
and re-pushed on the fix commit.

**Successful run:** 49534206023 on tag `v0.3.0` — build (tag↔version
verified), SBOM, checksums, attest and release jobs all green.
Published GitHub Release assets, verified after download:

- `kovan_fabrika-0.3.0-py3-none-any.whl` — sha256 71be207e…513a
- `kovan_fabrika-0.3.0.tar.gz` — sha256 91353e56…23f9
- `sbom.json` — sha256 d506ab16…7fc03 (kovan-fabrika 0.3.0, pyyaml 6.0.5)
- `SHA256SUMS` — matches all three artifacts above

`gh attestation verify` on the wheel exits 0 (SLSA Build L2
provenance from the release workflow). Nothing was published to a
package index. This is the first git tag and first GitHub Release
in the project's history; the SemVer claim is now verifiable.

---

## 31. Dry pilot week 0 — first real-backlog runs (December 15, 2026)

**Setup (maintainer decisions):** target = this repo itself
(self-hosting), capacity 3.0 focused hours/day, dry mode first.
Backlog `loop/pilot-backlog.yaml`: six real remaining-work items
(duplicate-file quarantine → dependent retro guard, resources for
diagnostic tools, mypy test scope, coverage gate, C3 decisions),
protocol in `PILOT.md`. No sample work was invented.

**Day 1 (plan + canary run):** plan accepted PILOT-1…5 at 84%
occupancy with PILOT-6 (C3) in the human queue. Canary-1 run
accepted PILOT-1 only; completed file recorded it with
`mode: dry`.

**Day 2 (completed file carried over):** plan admitted PILOT-2
through the completed prerequisite (the issue #1 lifecycle on real
work) plus PILOT-3/4/5 at 71%. Run result: 3 accepted (PILOT-2/3/4),
1 blocked — PILOT-5 hit the policy gate (`yasak yol:
.github/workflows/`), because `goal.yaml` forbids workflow paths.
That block is the constitution working as designed; the item was
reclassified C1 → C3 in the backlog. Retro GPK proxy over the two
pilot ledgers: 2/5 first-turn acceptance = 40% — a synthetic dry
fixture number (by-design first-attempt failures), **not** model
quality. Post-correction plan: queue empty except the human queue
(PILOT-5, PILOT-6), occupancy 0%.

**Status vs PILOT.md exit criteria:** (1) queue progresses across
runs without recording blocked/deferred as done ✓; (2) dependency
chain resolves across runs ✓; (3) retro computed from pilot
ledgers, full suite green (202 tests) ✓; (4) live-pilot go decision
still pending with the maintainer (BYOK key + real diffs). Next
real work items are the pilot backlog itself, in order, starting
with the human decisions.

**PR flow:** branch `fix/pilot-week0` → PR #15. CI green
including installed-smoke — run 49536734877. Merged under the
maintainer's recorded merge-on-green decision.

---

## 32. Workspace hygiene: duplicate inventory + retro guard (PILOT-1/2 · December 15, 2026)

**Inventory before any deletion (normalized line-ending compare):**
of 21 in-scope `(2)` files, only 4 were byte-identical to their
tracked counterpart (`feature_request (2).md` and the three
`ornek-repo` .py twins); 18 are divergent older snapshots — tracked
files have grown since — including 6 Turkish originals with no
same-name counterpart (ARASTIRMA, KALITE, MIMARI, OGRENME,
ORGANIZASYON, YOL-HARITASI). Blind deletion would have destroyed
the only copies of the originals.

**Deleted (verified identical only):** those 4 files plus 3
regenerable `__pycache__` (2).pyc copies. The three `ornek-repo`
twins **regenerated during subsequent test-suite runs** (today's
mtimes; source not isolated — a sync client is suspected), which is
exactly why deletion alone is not the defense.

**Retained pending maintainer diff-review:** the 18 divergent `(2)`
copies; the nested `kovan-fabrika/` mirror (deletion attempts were
refused by preservation asserts — e.g. its `CODE_OF_CONDUCT.md` has
lines not in the tracked copy); `sync-yayin.ps1` (mirror flow is
superseded by tag-driven releases, §29–30, but the script stays
locally until the review); `.scratch/` (one-off migration scripts);
`arastirma/` (research sources cited by ADRs); `graft/` (tool index,
regenerable). All are now covered by `.gitignore` so they can never
be committed by accident.

**Guard (PILOT-2, TDD):** `retro.kopya_dosya_taramasi` scans the
working tree for ` (2)` names (excluding .git/graft/mirror/runtime
dirs) and `uret` emits a mechanical check when any exist — verified
live: first scan after deletion reported the 18 divergent copies
and the check appeared in the retro report. Full suite Ran 205
tests OK; ruff/mypy clean.

**PR flow:** branch `fix/pilot-hygiene-guard` → PR #16. CI green
including installed-smoke — run 49538160767. Merged under the
maintainer's recorded merge-on-green decision.

---

## 33. Diagnostic tools on resources resolution (PILOT-3 · December 15, 2026)

**Finding:** retro, mutation, simulation and eval_run still assumed
the source-checkout layout (recorded as a limitation in §25) —
defaults pointed into the module directory and the eval runner
script came from `BURASI/eval_set/runner.py`.

**Fix:** retro reads skills via `find_resource("skills")` and its
`--runs/--shift-runs/--out` defaults anchor at the working
directory; mutation resolves `--repo`/`--set` defaults via resources;
simulation's `--out` defaults under the working directory; eval_run
loads its runner script via `find_resource("eval_set/runner.py")`.
Checkout behavior is unchanged (module directory is candidate #2).

**TDD evidence:** one behavioral test per tool, each red first —
sentinel eval runner under `$KOVAN_HOME` must be the script executed
(marker file + score 0); sentinel empty mutation repo under
`$KOVAN_HOME` must yield 0 candidates/rc 1 (proving the home repo,
not the module repo, was mutated); simulation report must land in
the cwd `simulasyon-runs/`; retro must read a demo skill from
`$KOVAN_HOME/skills` and write reports under cwd by default. Full
suite Ran 210 tests OK; ruff/mypy clean. `queue_build` keeps its
source-layout defaults for now (same pattern, next pilot item).

**PR flow:** branch `fix/pilot-3-diagnostic-resources` → PR #17. CI
green including installed-smoke — run 49540081579. Merged under the
maintainer's recorded merge-on-green decision.

---

## 34. Mypy scope completed to the full test suite (PILOT-4 · December 15, 2026)

**Measurement first:** running mypy over an explicit list of all 23
test files reported exactly **1 error** (a helper in
`test_simulation.py` annotated `-> dict` while returning a tuple) —
the expected typing debt did not exist at default strictness
because the suite is deliberately loosely annotated.

**Decision:** complete PILOT-4 in one step instead of the planned
two-step widening. `tests/` removed from the `[tool.mypy]` exclude
(fixture/sample trees remain excluded); an inventory test pins that
no exclude pattern covers the suite while fixtures stay excluded.

**TDD evidence:** the scope test was red on the old exclude; after
the change CI's `mypy .` checks 46 source files (21 product/tool
modules + test suite) cleanly, discovery Ran 211 tests OK, ruff
clean. The one annotation fix is behavior-free.

**PR flow:** branch `fix/pilot-4-mypy-tests-scope` → PR #18. CI
green including installed-smoke — run 49541504773. Merged under the
maintainer's recorded merge-on-green decision.

---

## 35. Coverage baseline gate (PILOT-5 · December 15, 2026)

**Measurement first:** full suite under coverage measured 91% over
all files and **86% over product modules** (2,437 statements,
349 missed; tests/fixtures omitted). Per-file lows: seedtest 67%,
eval_run 71%, skill 75%, kovan 77% (its live-adapter wiring is
deliberately unexercised by dry tests).

**Fix:** CI now runs the suite via `coverage run --rcfile` and a
second `coverage report` step fails below `fail_under = 85` in
`[tool.coverage.report]` — a ratchet floor one point under the
measured baseline, to be raised as coverage grows. `coverage==7.18.0`
pinned in `requirements-ci.lock`. The first local gate run caught
`demo.py` (56 statements, a demo driver no test imports) dragging
the total to 84%; it is omitted alongside `smoke_installed.py` as a
manual driver, not a library module. Workflow edit approved by the
maintainer (PILOT-5 is C3 because `.github/workflows/` is a
forbidden path for autonomous changes). Verified locally with the
exact CI commands: 213 tests OK, report TOTAL 86%, rc 0.

**PR flow:** branch `fix/pilot-5-coverage-gate` → PR #19. CI green
including the coverage gate on 3.11/3.12/3.13 and installed-smoke —
run 49544881277. Merged under the maintainer's recorded merge-on-green
decision (workflow edit explicitly approved).

---

## 36. Branch protection enabled; index publishing deferred (PILOT-6 · December 15, 2026)

**Decisions (maintainer, December 15):** enable check-based branch
protection on `main` without a review requirement; defer PyPI
publishing (GitHub Release remains the sole channel). Recorded as
ADR-F15.

**Applied and verified via the GitHub API:** `PUT …/branches/main/protection`
returned the active rule — strict required contexts
`tests (3.11)`, `tests (3.12)`, `tests (3.13)`, `installed-smoke`;
`required_pull_request_reviews: null`; `enforce_admins: false`;
force pushes and deletions disabled. A follow-up `GET` confirmed
the same values. This reverses §21's deliberate no-protection
posture because its stated precondition ("evaluated once the PR
flow starts") is now met — 19 PRs merged with CI evidence.

**Effect:** direct pushes to `main` are now platform-blocked; the
PR → green CI → merge flow used throughout this log is enforced by
GitHub rather than convention. The admin bypass and the solo
m.2 exception remain recorded risks until a second maintainer
joins (ADR-F15 re-evaluation trigger).

**PR flow:** branch `docs/pilot-6-decisions` → PR #20, itself merged
under the new protection rule. CI green including installed-smoke —
run 49545873753.

---

## 37. queue_build on resources resolution (follow-up to §33 · December 15, 2026)

**Finding:** §33 moved retro/mutation/simulation/eval_run onto
`resources` but left `queue_build` — the same pattern — on
source-layout defaults (`BURASI/skills`, `BURASI/runs`,
`BURASI` as output directory).

**Fix:** skills resolve via `find_resource("skills")`;
`--runs/--shift-runs/--out` default under the working directory.
Checkout behavior unchanged.

**TDD evidence:** two behavioral tests, red first — a
`$KOVAN_HOME/skills` tree with two proposed skills must be counted
(`aday=2`; the module tree's single active skill would also have
suppressed the proposal, so the count is the discriminating signal),
and default outputs must land in the cwd. Full suite Ran 215 tests
OK; ruff/mypy clean. With this, every tool in `loop/` resolves
resources the same way; no BURASI-anchored defaults remain outside
fixture/demo paths.

**PR flow:** branch `fix/queue-build-resources` → PR #21. CI green
including installed-smoke — run 49547642179. Merged under branch
protection (ADR-F15) with the maintainer's merge-on-green decision.

---

## 38. Live smoke series (Ollama qwen3:8b) and the fixes it forced · December 15, 2026

**Setup:** local Ollama OpenAI-compatible endpoint
(`http://localhost:11434/v1`, model `qwen3:8b`, dummy `local` key in
the gitignored `.anahtar`), target `ornek-repo`, one-task backlog
(comment on the exact `return c * 9 / 5 + 32` line), real test
command + frozen 90-case eval set. Five attempts:

| Run | Conditions | Outcome |
|---|---|---|
| live-smoke-1 | blind prompt (no file content) | rejected: tests fail |
| live-smoke-2 | + file context | rejected: tests fail |
| live-smoke-3 | + diff-format rule, 4096 tokens | rejected: patch inapplicable |
| live-smoke-4 | + CRLF normalize, `--unidiff-zero` | **accepted** (policy/tests/provenance/eval OK) but left `ornek-repo` dirty |
| live-smoke-5 | + eval reset fix | rejected (model variance), repo clean |

**Diagnoses (each isolated before fixing):** (1) model emitted
`--- sicaklik.py` headers and zero-length hunks — prompt now pins
`a/`/`b/` headers, hunk counts and exact indentation; (2) thinking
model truncated at the 1200-token default before the JSON answer —
default raised to 4096; (3) off-by-one hunk line numbers — context
is now line-numbered; (4) CRLF working trees reject LF diffs byte-wise
and zero-context hunks need `--unidiff-zero` — `apply_patch` now
LF-normalizes diff targets (clean tree only, callers reset) and
applies with `--unidiff-zero`; (5) `eval_run` never reset the repo
after a successful eval, violating its own docstring — every exit
path now resets (found because smoke-4's accepted diff stayed
applied). Known remaining gap: generated diffs are not persisted in
run artifacts, so post-hoc diagnosis needs a probe call.

**TDD evidence:** prompt-context tests (sentinel content, line
numbers, bounds, missing-file skip), CRLF-file + zero-context apply
test, eval-reset regression test — each red first. Full suite Ran
219 tests OK; ruff/mypy clean; live acceptance (smoke-4) and clean
repo after rejection (smoke-5) both observed end to end.

**PR flow:** branch `fix/live-prompt-context` → PR #22. CI green
including installed-smoke and the coverage gate — run 49555606861.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 39. Proposed diffs persisted per run · December 15, 2026

**Gap:** generated diffs were not stored anywhere in run artifacts,
so diagnosing a live rejection required a fresh probe call (§38).

**Fix:** `Loop._run_task` now writes every non-empty candidate diff
to `diffs/<task>-a<attempt>.diff` in the run directory (task ids
sanitized), for dry and live adapters alike; `ozet.json` records
`"diffs": "diffs"` when the directory exists. Empty diffs are not
written.

**TDD evidence:** accepted-diff persistence and empty-diff-skip
tests were red first. Verified live (smoke-6, same local model):
attempt 1 diff (blank-line replacement) preserved, attempt 2 diff
accepted — both files present in `runs/live-smoke-6/diffs/`,
`ornek-repo` clean afterwards. Post-fix live attempts: 2 accepted
of 3 (smoke-4, smoke-6) with model variance reported honestly.
Full suite Ran 221 tests OK; ruff/mypy clean.

**PR flow:** branch `fix/live-diff-artifacts` → PR #23. CI green
including installed-smoke and the coverage gate — run 49557826204.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 40. Live-path CLI tests; coverage ratchet to 87 · December 15, 2026

**Gap:** the live branch of `cmd_run` (adapter construction,
reviewer escalation, `_DogrulayanAdapter` measurement wiring) had
no unit coverage — `kovan.py` sat at 77% with lines 355–388
unexecuted, exercised only by manual live smokes (§38).

**Fix:** CLI-level tests against stub model/reviewer HTTP servers
(no network): a cloned sample repo is measured for real — test
command, provenance, 90-case eval, escalated blocking review gate —
asserting acceptance with all five signals OK, the diff artifact
persisted, and the target repo clean afterwards; plus the keyless
fail-closed path (exit 2 before any run). These are characterization
tests over already-working code (they passed on first run), locking
the live path against regression.

**Measured effect:** `kovan.py` 77% → 93% statements; product total
86% → 89% (2,500 statements). Coverage floor ratcheted
`fail_under` 85 → 87 in `pyproject.toml`. Full suite Ran 223 tests
OK under coverage; ruff/mypy clean (46 files).

**PR flow:** branch `fix/live-path-tests` → PR #24. CI green
including installed-smoke and the coverage gate at the raised
floor on 3.11/3.12/3.13 — run 49576137213. Merged under branch
protection (ADR-F15) with the maintainer's merge-on-green decision.

---

## 41. Error-path tests; coverage ratchet to 88 · December 15, 2026

**Added tests:** `_DogrulayanAdapter` fail-closed paths (inner
adapter error → `tests: False` with empty diff; reviewer error →
`review: False` fail-closed; eval findings recorded with
`eval_not`), the keyless-reviewer CLI exit (2), the active-skill
weakening scan dropping `tests` to False, and `seedtest.main` /
`compare` text+JSON reports. Measured effect: `kovan.py` 93% → 96%,
`seedtest.py` 67% → 99%, product total 89% → 90% (2,507 statements);
`fail_under` ratcheted 87 → 88.

**Bug found by the new skill test:** `test_zayiflatma_tespiti`
reset its target detection on the `--- /dev/null` header of
new-file diffs, so weak assertions in a *newly added* test file
were never scanned. The `+++ b/<path>` header is now authoritative
for target detection; `/dev/null` no longer resets it.

**PR flow:** branch `fix/error-path-coverage` → PR #25. CI green
including installed-smoke and the coverage gate at 88 on
3.11/3.12/3.13 — run 49578562585. Merged under branch protection
(ADR-F15) with the maintainer's merge-on-green decision.

---

## 42. Skill lifecycle tests; coverage ratchet to 90 · December 15, 2026

**Added tests:** the failing-skill-test branch of
`aktiflesme_kontrolu`, `aktiflestir` happy path (approval written
back to frontmatter) and missing-skill rejection,
`_frontmatter_alan_yaz` field insertion, and the `skill` CLI
(list/activate success+failure/report). One test fixture initially
passed vacuously (a generated test file without a `__main__` guard
exits 0) — caught during development and fixed in the fixture.

**Measured effect:** `skill.py` 76% → 98% (remaining misses: the
activation-failure return inside `aktiflestir`, the unreachable
final CLI return, and the `__main__` guard line); product total
90% → 92% (2,507 statements); `fail_under` ratcheted 88 → 90.
Full suite Ran 236 tests OK; ruff/mypy clean (46 files).

**PR flow:** branch `fix/skill-lifecycle-tests` → PR #26. CI green
including installed-smoke and the coverage gate at 90 on
3.11/3.12/3.13 — run 49581030854. Merged under branch protection
(ADR-F15) with the maintainer's merge-on-green decision.

---

## 43. eval_run error-path tests; coverage ratchet to 91 · December 15, 2026

**Added tests:** invalid-repo and empty-set zero scores, runner
timeout (patched 1 s budget against a sleeping sentinel runner —
score 0 and repo clean), missing runner output, malformed final
`KOSONUC=` line, and CLI exit codes (0 on full score, 1 on broken
diff, repo clean afterwards). Sentinel runners are injected via
`$KOVAN_HOME/eval_set/runner.py`, the same seam as the prompt
context work.

**Measured effect:** `eval_run.py` 69% → 98% (only the `__main__`
guard line remains); product total holds at 92% with misses down
209 → 190; `fail_under` ratcheted 90 → 91. Full suite Ran 242 tests
OK under coverage; ruff/mypy clean (46 files).

**PR flow:** branch `fix/eval-error-paths` → PR #27. CI green
including installed-smoke and the coverage gate at 91 on
3.11/3.12/3.13 — run 49600677587. Merged under branch protection
(ADR-F15) with the maintainer's merge-on-green decision.

---

## 44. Release v0.3.1 · December 15, 2026

Version bump PR #28 (0.3.0 → 0.3.1, CHANGELOG `[0.3.1]` collecting
PILOT-3…6, live-path fixes and coverage ratchets), then tag
`v0.3.1` on the merge commit. Release run 49602889018 succeeded on
the first attempt (build → attest → release): assets verified by
download — wheel sha256 `4547a04e…`, sdist `479f7378…`, sbom
`c2678f31…`, all matching `SHA256SUMS`; SBOM lists kovan-fabrika
0.3.1 + pyyaml 6.0.5; `gh attestation verify` exits 0 (SLSA Build
L2). Published: https://github.com/kefyusuf/kovan-fabrika/releases/tag/v0.3.1

**PR flow:** branch `docs/release-evidence-v031` → PR #29. CI green
including installed-smoke — run 49603209074. Merged under branch
protection (ADR-F15) with the maintainer's merge-on-green decision.

---

## 45. Live pilot week 1, run 1: timeouts and hunk arithmetic · December 16, 2026

**Setup:** local Ollama (`qwen3:8b` producer, `qwen2.5:7b-instruct`
reviewer, dummy key), fresh clone of `ornek-repo` as target,
three chained additive tasks (`pilot-live-backlog.yaml`), real test
command + 90-case eval. Protocol in `PILOT.md` §Week 1 live.

**Run `livew1-1` result: 0 accepted.** Attempt 1 timed out twice at
the adapter's 60 s budget (egress log shows two timeouts, then the
revision attempt answered in ~43 s). Attempt 2's diff is
functionally right — it appends `celsius_kelvin` with a test
function — but its hunk headers miscount lines (`@@ -35 +36 @@`
with a multi-line body), so `git apply` rejects it and the tests
gate fails closed. With LIVEW1-1 rejected, the loop correctly
stopped at `bagimlilik_bekliyor`: LIVEW1-2/3 were never proposed.
Target clone verified clean afterwards; diffs from attempt 2 are
preserved in `runs/livew1-1/diffs/` (attempt 1 produced none).

**Follow-up slice (already scoped):** make the model timeout
configurable (CLI flag, raised default for local endpoints) and
recount hunk headers adapter-side from the diff body — both are
deterministic adapter engineering, then rerun week 1. Live GPK so
far (post-fix smokes): 2 accepted of 3 single-task runs (§38–39);
week-1 multi-task acceptance: 0 of 1 chain completed.

**PR flow:** branch `pilot/live-week1` → PR #30. CI green
including installed-smoke and the coverage gate — run 49661717855.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 46. Live adapter robustness: timeout, hunk recount, fail-closed errors · December 16, 2026

**Fixes (each diagnosed from live runs, TDD):**

- `--model-timeout` (and `model_timeout` user.yaml key) drives both
  producer and reviewer HTTP timeouts — local models routinely
  exceed the old hardcoded 60 s.
- `adapter_http.recount_hunks` recomputes hunk counts from the diff
  body (models miscount them; git apply rejects the result) and
  normalizes blank context lines to proper space-prefixed form.
  Verified against the persisted run-2 diff: counts corrected, and
  isolated application still failed on a missing blank context line
  in the model output — a model error beyond header repair,
  correctly rejected by the gates.
- `Loop` converts adapter exceptions into fail-closed candidates
  (`tests` signal absent) instead of crashing the run — the raw
  HTTP adapter path previously propagated `AdapterError` through
  the runner despite the documented contract.
- `apply_patch` now tries plain apply before `--unidiff-zero`
  (context search tolerates wrong start lines; zero-context diffs
  use the fallback).

**Live week-1 run 3** (`--model-timeout 300`, fresh clone): no
timeouts; LIVEW1-1 accepted on attempt 2 with policy/tests/
provenance/review/eval all OK; LIVEW1-2 rejected on both attempts;
LIVEW1-3 correctly never proposed; clone clean; both diffs
persisted. Post-fix live record across attempts: single-task
smokes 2 accepted of 3 runs (§38–39), week-1 chain 1 of 3 tasks
accepted. Full suite Ran 248 tests OK; ruff/mypy clean.

**PR flow:** branch `fix/live-timeout-recount` → PR #31. CI green
including installed-smoke and the coverage gate — run 49665753168.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 47. Hunk relocation and week-1 run 3 · December 16, 2026

**Adapter repair:** `recount_hunks` now optionally takes the repo
and relocates each hunk: the old-side line sequence is searched in
the target file (nearest occurrence to the stated start wins) and
new starts follow from the cumulative per-file delta; a missing
`+side` in the header is rebuilt. Blank context lines are emitted
as proper space-prefixed lines. `apply_patch` tries plain apply
(context search) before the `--unidiff-zero` fallback. Isolated
verification: the persisted run-2 diff still does not apply even
recounted — its context fabricates a comment line that does not
follow the referenced code — while unit tests pin relocation,
cumulative deltas, missing-side rebuild and not-found preservation.

**Live week-1 run 3** (fresh clone, `--model-timeout 300`): no
timeouts; LIVEW1-1 accepted on attempt 2 (policy/tests/provenance/
review/eval OK), LIVEW1-2 (kelvin_celsius) rejected on both
attempts, LIVEW1-3 never proposed (`bagimlilik_bekliyor`); clone
clean. Protocol finding: tasks are measured independently from
HEAD (accepted diffs reset), so chained tasks must accumulate
accepted diffs onto the clone between runs — recorded in
`PILOT.md`. SYSTEM test breakdown corrected to measured per-file
counts. Full suite Ran 252 tests OK; ruff/mypy clean.

**PR flow:** branch `fix/hunk-relocation` → PR #32. CI green
including installed-smoke and the coverage gate — run 49669054965.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 48. Live week-1 accumulation runs (run 4 anomaly, run 6) · December 16, 2026

**Accumulation executed:** run-3's accepted LIVEW1-1 diff applied
to a fresh clone and committed as pilot base; completed file seeded
with an operator `mode: live` record for LIVEW1-1.

**Run 4 anomaly (investigated, not a code bug):** its ledger
contained LIVEW1-1 decisions before LIVEW1-2's. Dry and stub-live
replications with identical arguments run only LIVEW1-2, and a
clean-directory rerun (run 6) also ran only LIVEW1-2 — the run-4
ledger had been appended across a reused run directory during the
sandboxed execution. Capacity/canary/completed logic verified
correct by replication; no product change resulted.

**State pollution incident (contained by design):** a dry
diagnostic replication appended a `mode: dry` LIVEW1-2 record to
the pilot completed file. Live runs ignore dry records (verified:
run 6 still proposed LIVEW1-2), and the polluted line was removed
by the operator. Dry/live separation contained the mistake exactly
as designed in §22/§45.

**Run 6 result: LIVEW1-2 rejected on both attempts.** Isolated
replay on an accumulated clone shows both persisted diffs fail to
apply: attempt 1 invents a `# Tests` context line that does not
exist in the file; attempt 2 deletes `celsius_kelvin`'s return
line before adding the new function. Relocation cannot repair
fabricated context — these are model-quality rejections, correctly
fail-closed, with the clone left clean. Week-1 live record:
1 of 3 chained tasks accepted (LIVEW1-1, §47 run 3); LIVEW1-3
remains unreached because its prerequisites were never accepted
in accumulation.

**PR flow:** branch `pilot/live-week1-run4` → PR #33. CI green
including installed-smoke and the coverage gate — run 49672371974.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.
---

## 49. Few-shot diff prompt and week-1 completion · December 16, 2026

**Prompt fix:** the adapter system prompt gained a canonical
unified-diff example (`--- a/<file>` / `+++ b/<file>`, correct hunk
counts, indented context) plus an explicit "copy context lines
verbatim; invent none" rule, locked by a prompt-content assertion.
Diagnosis behind it (§47–48): the local model miscounts hunk
headers, drops indentation, and fabricates context lines —
recount/relocation repairs counts and starts but cannot invent
missing context.

**Accumulated live pilot (runs 7–8):** run-3's accepted LIVEW1-1
diff was committed to a fresh clone as pilot base and the
completed file seeded with its live record. Run 7
(`--canary 1`): LIVEW1-2 accepted on attempt 1 — clean insertion
diff, all blocking gates OK — then accumulated the same way.
Run 8: LIVEW1-3 (add tests for both kelvin functions) produced no
parseable diff on either attempt (egress `ok` responses without
usable JSON/diff), rejected fail-closed, clone clean.

**Week-1 live record:** 2 of 3 chained tasks accepted
(LIVEW1-1 attempt 2 in run 3, LIVEW1-2 attempt 1 in run 7);
first-turn acceptance 1 of 3 tasks. Remaining limiting factor is
model diff discipline at temperature 0.2 with an 8B local model,
not pipeline mechanics — every rejection above was correctly
measured and preserved as an artifact where a diff existed.

**PR flow:** branch `fix/live-fewshot-prompt` → PR #34. CI green
including installed-smoke and the coverage gate — run 49707192570.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 50. Live week-1 closeout: W1-3 retries exhausted · December 16, 2026

**Run 9:** LIVEW1-3 attempt 1 produced a diff adding kelvin test
methods without the required imports — and its second hunk did not
apply at all on an accumulated clone (context mismatch); attempt 2
produced no parseable diff. Rejected fail-closed.

**Run 10:** both attempts produced diffs, both correctly rejected:
attempt 1 again omits the import update for the new kelvin names
(NameError under the real test run); attempt 2 misplaces the new
methods after the `unittest.main()` guard. Clone clean afterwards
both times; every diff preserved under `runs/livew1-9|10/diffs/`.

**Week-1 live record (final):** 2 of 3 chained tasks accepted
(LIVEW1-1 in run 3 attempt 2, LIVEW1-2 in run 7 attempt 1);
first-turn acceptance 1 of 3. Retrying W1-3 beyond two further
attempts was stopped deliberately: the failure mode is stable
(model does not maintain import lists when editing test files),
not variance. The accepted diffs live only as run artifacts and
pilot-clone commits — merging them into this repo remains a
separate human step, as does any live run against this repo
itself (its dirty-by-design worktree with retained `(2)` copies
would make `apply_patch` refuse, correctly).

**PR flow:** branch `docs/week1-closeout` → PR #35. CI green
including installed-smoke and the coverage gate — run 49711282153.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 51. Week-1 closeout retries: coder model and the import rule · December 16, 2026

**Coder model run (run 11):** `qwen2.5-coder:7b` (pulled locally)
produced structurally clean test diffs for LIVEW1-3 on both
attempts — and both omitted the import update, failing the real
test run with NameError. **Import-rule run (run 12):** the system
prompt gained rule (7) — update import lines when using new names
(locked by a prompt assertion) — and the coder model still omitted
it on both attempts. Two different local 8B models, same stable
failure mode: test-file maintenance that requires touching the
import block is beyond these models' current diff discipline,
while additive feature functions (with the §47–49 repairs) pass.

**PR flow:** branch `pilot/live-week2-coder` → PR #36. CI green
including installed-smoke and the coverage gate — run 49713283546.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

**Week-1 final live record:** LIVEW1-1 accepted (run 3, attempt 2),
LIVEW1-2 accepted (run 7, attempt 1), LIVEW1-3 rejected across
three runs (9, 11, 12) with diffs preserved where produced.
Chain acceptance 2/3; first-turn acceptance 1/3 tasks. Retrying
W1-3 further was stopped on purpose: four consecutive attempts
across two models failing at the same import step is a capability
boundary, not variance. Week-2 candidates recorded in `PILOT.md`:
split test tasks from feature tasks, or a stronger/cloud model
for test-editing work.

---

## 52. Hunk missing-side rebuild and week-2 run 1 · December 16, 2026

**Repair:** model diffs sometimes omit the `+start,count` side of a
hunk header entirely (`@@ -10,3 @@`), which recount passed through
unchanged and `git apply` reads as a corrupt patch (diagnosed from
the preserved run-4 diff). The hunk regex now accepts the missing
side and rebuilds it from the relocated old start plus cumulative
delta.

**Live week-2 run 1** (coder producer, accumulated clone,
`--model-timeout 300`): LIVEW2-1 (median helper) rejected —
attempt 1's diff does not apply on the accumulated base; attempt 2
applies and passes the real tests in isolation but was rejected
live at the provenance gate, while the identical diff measures
provenance-clean in isolation. The discrepancy cannot be post-hoc
resolved because gate signals (`uyum_not`) are not persisted —
the same diagnostics gap as §39, one level down. LIVEW2-2/3 never
proposed; clone clean; both diffs preserved. Week-2 continues
after this slice; retrying unchanged was not pursued.

**PR flow:** branch `pilot/live-week2` → PR #37. CI green
including installed-smoke and the coverage gate — run 49714977131
(first two runs failed on a miscounted test total and on the
week-2 backlog file itself not being committed — both caught by
CI and fixed in-branch). Merged under branch protection (ADR-F15)
with the maintainer's merge-on-green decision.

---

## 53. Gate signal notes in the ledger; week-2 run 2 · December 16, 2026

**Gap:** §52's live provenance rejection could not be diagnosed
from artifacts because gate details were generic (`başarısız`)
while the producing layer's notes (`uyum_not`, `tests_not`,
`eval_not`, reviewer rationale) lived only in memory.

**Fix:** `Loop._run_gate` now appends the relevant signal note to
failing gate details (tests ← `tests_not`/`not`, provenance ←
`uyum_not`, eval ← `eval_not`, review ← `inceleme_gerekce`),
persisted in ledger decision records and reports. Unit-tested for
tests and provenance notes.

**Live week-2 run 2** (coder producer, accumulated base,
`--model-timeout 300`): LIVEW2-1 rejected on both attempts, and
the ledger now shows why — `uygulanamaz: patch failed` on both:
attempt 1's context omits the `# muhafaza: eval v1` line that
follows `ortalama` in the accumulated file; attempt 2's context
sequence likewise does not exist in the file. Header recount and
relocation cannot repair fabricated or omitted context lines;
these are correctly fail-closed rejections with full artifact
evidence (diffs preserved, clone clean). Week-2 chain remains at
0 of 3 accepted; the limiting factor is local-model diff context
fidelity, not pipeline mechanics.

**PR flow:** branch `fix/gate-signal-notes` → PR #38. CI green
including installed-smoke and the coverage gate — run 49716335196.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 54. Week-2 closeout: the local-model diff-fidelity ceiling · December 16, 2026

**Run 15 (coder producer, accumulated base):** LIVEW2-1 rejected
on both attempts, and gate signal notes (§53) now show why
directly in the ledger: attempt 1 — `patch failed: sicaklik.py:12`
(context omits the `# muhafaza: eval v1` line following `ortalama`
in the accumulated file); attempt 2 — the same class of failure
corroborated by the persisted diff (a context line missing its
leading space truncates recount's hunk body). Runs 13–15 across
two local 8B models produced four inapplicable diffs for this one
additive function; recount, relocation, line-numbered context,
few-shot format and the import rule are all in place and
unit-proven — the remaining failures are fabricated or omitted
context lines, which no header repair can invent.

**Week-2 record:** 0 of 3 chained tasks accepted; LIVEW2-2/3 never
proposed. Retries stopped deliberately after run 15 (three runs,
same failure class). Pilot state is consistent: completed file
holds only the two genuine live acceptances (LIVEW1-1/2), the
clone is clean, and every produced diff is preserved under
`runs/livew*/diffs/`. The pipeline — capacity, gates, measurement,
provenance, review, persistence, recovery — is verified end to
end live; the ceiling is the local models' diff fidelity on
multi-feature accumulated files. Week-3 levers, in order: cloud
producer (BYOK decision), stronger local coder model, or
single-function tasks with smaller context surfaces.

**PR flow:** branch `docs/week2-closeout` → PR #40. CI green
including installed-smoke and the coverage gate — run 49717776974.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 55. Fresh-clone single-task trial: accumulation was not the cause · December 16, 2026

**Hypothesis tested:** week-2 rejections might come from the
accumulated clone's hybrid file structure (kelvin functions and
their test functions interleaved with `# muhafaza` markers).
LIVEW2-1 was rerun alone (canary 1) against a fresh `ornek-repo`
clone with the coder producer, no completed-file history.

**Result: rejected again, both attempts inapplicable.** The
ledger's signal notes show `patch failed: sicaklik.py:12` twice.
Attempt 1's context inserts a blank line between `ortalama`'s
return and the `# muhafaza: eval v1` marker that follows it in the
file, so its old-side sequence exists nowhere and relocation
correctly declines to move it; attempt 2 duplicates the marker
comment inside the added block and rewrites `istatistik`'s median
branch. The fresh file fails the same way the accumulated one
did — the limiter is the local models' context fidelity around
this file's marker comments, not accumulation complexity.

**Week-2 final record:** 0 of 3 tasks accepted (LIVEW2-1 rejected
in runs 13, 14, and fresh-clone 16; LIVEW2-2/3 never proposed).
All diffs preserved under `runs/livew*/diffs/`; every clone left
clean. The pipeline side (recount, relocation, CRLF/zero-context
apply, gates, persistence, recovery) is verified; closing the
remaining gap needs a stronger producer (cloud BYOK or a larger
local coder model) — a maintainer decision, not another retry.

**PR flow:** branch `docs/week2-fresh-trial` → PR #41. CI green
including installed-smoke and the coverage gate — run 49718889062.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 56. README refresh · December 16, 2026

While the maintainer locates a cloud API key for the week-2 rerun,
both READMEs were audited against current reality and corrected:
test count 255 → the measured 252 (the §47 breakdown correction
had left the root README map line stale), evidence range §1–§21 →
§1–§55, ADR range → F01–F15, live mode now documents local
OpenAI-compatible endpoints with a dummy key, releases
(tag-driven, latest v0.3.1) are stated up front, and the inner
README's status table no longer claims "no real model connection /
no eval set" (live adapter + frozen 90-case eval are proven,
§38–55) — cost measurement is honestly marked partial.

**PR flow:** branch `docs/readme-refresh` → PR #42. CI green
including installed-smoke and the coverage gate — run 49772276557.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 57. Cloud producer rerun: week-2 chain completes 3/3 first-turn · December 16, 2026

**Setup:** maintainer supplied a DeepSeek API key (placed in the
gitignored `.anahtar` by the operator; contents never displayed).
Producer `deepseek-chat` @ `https://api.deepseek.com`, reviewer
stays local `qwen2.5:7b-instruct` (different weights, no extra
cost), accumulated pilot clone as target, same week-2 backlog and
completed file as the local runs (§52).

**Run `livew2-cloud1` (47 s): all three tasks accepted on attempt
1** — LIVEW2-1 (median), LIVEW2-2 (fahrenheit→kelvin),
LIVEW2-3 (range dict); policy/tests/provenance/review/eval all OK
(eval 1.0 on the frozen 90-case set), lint/types/cost warning-only
(no live signals, by profile design). Three egress-ok producer
calls; completed file appended all three ids with `mode: live`;
clone clean afterwards.

**Independent verification:** applying the three persisted diffs
sequentially onto a fresh accumulated clone succeeds; direct
value probes pass (`medyan_hesapla([1,2,3,4]) == 2.5`,
`fahrenheit_kelvin(32) == 273.15`, range dict exact, empty-list
ValueError), and the accumulated suite stays green.

**Comparison:** local 8B producers accepted 1 of 3 week-1 tasks
and 0 of 3 week-2 tasks across seven runs (§51–55, mostly
diff-context fidelity); the cloud producer accepted 3 of 3
first-turn. The pipeline is producer-agnostic and verified; the
remaining lever is purely which producer the maintainer pays for
per task class.

**PR flow:** branch `docs/week2-cloud-evidence` → PR #43. CI green
including installed-smoke and the coverage gate — run 49799791577.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 58. Compliance local-import false positive; W1-3 cloud acceptance · December 16, 2026

**Cloud rerun diagnosis:** the first cloud LIVEW1-3 attempts
produced clean diffs (imports updated, methods placed correctly,
real tests passing) and were still rejected — at provenance:
`izin listesinde olmayan üçüncü taraf import: sicaklik`. The
compliance signal excluded only stdlib and allowlisted imports,
with no repo-local module exemption, so any diff touching a local
import line was a false-positive foreign-import rejection.

**Fix:** `signal()` now derives local module roots from the target
repo (file stems + package directories, skipping runtime/output
dirs) and excludes them from the foreign check — the same local
definition the SBOM scan uses. Unit-tested with a repo-local
import-line diff (red first).

**Rerun (run `livew1-cloud2`, same accumulated clone): LIVEW1-3
accepted on attempt 1** — policy/tests/provenance/review/eval all
OK — completing the week-1 chain at 3 of 3 accepted live tasks
(W1-1 local run 3, W1-2 local accumulated run 7, W1-3 cloud).
Full suite Ran 256 tests OK; ruff/mypy clean.

**PR flow:** branch `fix/compliance-local-imports` → PR #44. CI
green including installed-smoke and the coverage gate — run
49801551518.

 Merged under branch protection (ADR-F15) with the
maintainer's merge-on-green decision.
---

## 59. Release v0.3.2 · December 16, 2026

Version bump PR #45 (0.3.1 → 0.3.2; CHANGELOG restructured so
post-0.3.1 entries — compliance fix, gate signal notes, few-shot
prompt, live robustness, week-1 live pilot — sit under `[0.3.2]`
instead of inside the released `[0.3.1]` section), then tag
`v0.3.2` on the merge commit. Release run 49802934751 succeeded
(build → attest → release): assets verified by download — wheel
sha256 `42034b71…`, sdist `b94f8656…`, sbom `e71a3802…`, all
matching `SHA256SUMS`; SBOM lists kovan-fabrika 0.3.2 + pyyaml
6.0.5; `gh attestation verify` exits 0 (SLSA Build L2).
Published: https://github.com/kefyusuf/kovan-fabrika/releases/tag/v0.3.2

**PR flow:** branch `docs/release-evidence-v032` → PR #46. CI green
including installed-smoke and the coverage gate — run 49803363607.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 60. Live week-3 record: features pass, test-writing does not · December 16, 2026

**Setup:** cloud producer (`deepseek-chat`), local reviewer,
accumulated clone base (week-1 + week-2 accepted diffs committed),
feature-only backlog (`pilot-live-week3-backlog.yaml`): median
helper → fahrenheit→kelvin → tests for the week-2 functions.

**Results:** LIVEW3-1 (classification) and LIVEW3-2 (weighted
average) accepted on attempt 1 each (10–15 s cloud calls; all
blocking gates OK incl. eval 1.0). LIVEW3-3 (test-writing) was
rejected in runs 9 and 10: both cloud attempts this week (plus two
local-model runs in §51) added the kelvin tests but unpacked
`sicaklik_araligi`'s dict return as a 3-tuple — a semantic error
the real test run catches (`assertAlmostEqual` on string keys).
Imports were updated correctly both times (the §51 prompt rule
works); the return-shape assumption is the stable failure.
Retries stopped after run 10 by the same rule as §51.

**Week-3 tally:** 2 of 3 chained tasks accepted (both first-turn);
completed file carries all five live acceptances to date
(LIVEW1-1/2/3, LIVEW3-1/2) with `mode: live`. Accepted diffs were
accumulated onto the pilot clone and committed between runs;
every clone verified clean after each run.

**PR flow:** branch `pilot/live-week3` → PR #47. CI green
including installed-smoke and the coverage gate — run 49805310079.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 61. Week-3 retry with explicit return shape: chain completes 3/3 · December 16, 2026

**Retry design:** same LIVEW3-3 task, but the backlog text now
spells out the return shape verbatim — `sicaklik_araligi` returns
a dict `{'min':…,'max':…,'fark':…}`; assertions must use
`sonuc['min']` field access, no tuple unpacking; import line must
be updated. Contract test pins the retry backlog's shape and
phrasing.

**Run `livew3-retry1` (cloud producer, accumulated base): accepted
on attempt 1 in ~14 s.** Policy/tests/provenance/review/eval all
OK; diff updates imports and adds six kelvin/median/range test
methods using dict field access exactly as specified; clone clean
afterwards; completed file appended by the run itself. Week-3
live record final: 3 of 3 chained tasks accepted (features
first-turn ×2, test-writing first-turn after explicit-shape
specification). The week-1/2/3 live chains are each fully
accepted: 3/3, 3/3 (cloud), 3/3 (cloud).

**PR flow:** branch `pilot/live-week3-retry` → PR #48. CI green
including installed-smoke and the coverage gate — run 49806992415.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 62. Release v0.3.3 · December 16, 2026

Version bump PR #49 (0.3.2 → 0.3.3; CHANGELOG restructured so the
week-3 live pilot record sits under `[0.3.3]`), then tag `v0.3.3`
on the merge commit. Release run 49808697380 succeeded (build →
attest → release): assets verified by download — wheel sha256
`8e27f908…`, sdist `9fedac1c…`, sbom `3fe617f1…`, all matching
`SHA256SUMS`; SBOM lists kovan-fabrika 0.3.3 + pyyaml 6.0.5;
`gh attestation verify` exits 0 (SLSA Build L2).
Published: https://github.com/kefyusuf/kovan-fabrika/releases/tag/v0.3.3

**PR flow:** branch `docs/release-evidence-v033` → PR #50. CI green
including installed-smoke and the coverage gate — run 49809166838.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 63. SLSA L3 evaluation (ADR-F16, proposed) · December 16, 2026

**Current state:** releases v0.3.0–v0.3.3 carry Build L2
provenance from `attest-build-provenance` (separate attest job;
build job holds only `contents: read`), verified by
`gh attestation verify` exit 0 on every published wheel. L2 does
not isolate the signer from build steps.

**Evaluation (ADR-F16, Proposed):** three options assessed —
stay at L2 (explicit residual risk), adopt the
`slsa-framework/slsa-github-generator` generic workflow
(isolated reusable-workflow provenance over caller-supplied
subject hashes; `id-token: write` + `actions: read` scoped to
that job; our locked build job unchanged), or BYOB custom
builder (rejected as disproportionate). Recommendation recorded
in the ADR is option B in its own slice with a rehearsal tag,
pending maintainer decision; no workflow was changed by this
evaluation (§59–62 release evidence stands as-is).

**PR flow:** branch `docs/slsa-l3-evaluation` → PR #51. CI green
including installed-smoke and the coverage gate — run 49810537359.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision. ADR-F16 remains Proposed.

---

## 64. SLSA L3 implemented: isolated generic generator (ADR-F16 option B) · December 16, 2026

**Decision:** the maintainer adopted option B from §63. ADR-F16
is now Accepted on the implemented terms below. (Section-order
note: §63 was inserted after §59 by mistake in PR #51; it has
been moved to its numeric place, after §62, in this slice.)

**Implementation** (`.github/workflows/release.yml`): the locked
build job is unchanged and now also emits base64 sha256 subjects
(wheel + sdist) as a job output. A new `provenance` job calls
`generator_generic_slsa3.yml` pinned by commit SHA `f7dd8c54…`
(v2.1.0); the release job (tags only, unchanged
`contents: write`) downloads both the dist and provenance
artifacts and attaches everything via `gh release create`.
`workflow_dispatch` rehearses build + provenance without
releasing (release job gated to `refs/tags/`).

**Two rehearsal failures, diagnosed from annotations/logs:**
(1) run 49812107220 startup failure — the generator's nested
`upload-assets` job declares `contents: write` and GitHub
validates that statically even with `upload-assets: false`;
the caller job now allows `contents: write` (the nested job
stays skipped; the release job attaches the artifact).
(2) run 49812432342 — `Invalid ref: f7dd8c54… Expected
refs/tags/vX.Y.Z`: the fetch-by-tag builder path cannot use a
SHA pin, so `compile-generator: true` builds the generator
from the pinned source (`git checkout <sha>` + `go build`)
inside the isolated job. Both behaviors are pinned by
`test_ci_inventory`.

**Successful rehearsal run 49812922806** (`workflow_dispatch`
on the branch): build ✓, detect-env ✓, generator ✓ (1m22s,
compile path), final ✓; upload-assets and release skipped by
design. Independently verified from the downloaded artifacts:
`multiple.intoto.jsonl` is a Sigstore bundle (1 DSSE signature,
certificate + tlog entries) with predicateType
`https://slsa.dev/provenance/v0.2`, builder id
`…/generator_generic_slsa3.yml@f7dd8c54…`, config source =
caller repo at `a6264c5…` with entry point
`.github/workflows/release.yml`, and subjects whose sha256
values match the dist artifact exactly (wheel `c87a0e49…`,
sdist `d233de3b…`).

**Effect:** from the next tagged release, assets gain
`multiple.intoto.jsonl` alongside wheel/sdist/SBOM/SHA256SUMS,
signed inside the isolated reusable workflow rather than by a
job adjacent to the build. Verification for new releases is
the subject cross-check (as above) plus slsa-verifier where
available; the `gh attestation verify` evidence in §30/§44/
§59/§62 remains valid for v0.3.0–v0.3.3 only.

**PR flow:** branch `fix/slsa-l3-generator` → PR #52. CI green
including installed-smoke and the coverage gate — run 49819946524.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.

---

## 65. Release v0.3.4: first L3-provenance release · December 16, 2026

Version bump PR #53 (0.3.3 → 0.3.4; CHANGELOG restructured so the
SLSA L3 change sits under `[0.3.4]`), then tag `v0.3.4` on the
merge commit `210573d…`. Release run 49822933144 succeeded on the
new workflow: build ✓ → provenance (isolated generic generator,
compiled from the SHA pin) ✓ → release ✓; upload-assets skipped
by design.

Assets verified by download: wheel sha256 `b4779cab…`, sdist
`96e9f88c…`, sbom `bc778482…`, all matching `SHA256SUMS`; SBOM
lists kovan-fabrika 0.3.4 + pyyaml 6.0.5. New asset
`multiple.intoto.jsonl` verified independently: Sigstore bundle
(1 DSSE signature, certificate + tlog entries), predicateType
`https://slsa.dev/provenance/v0.2`, builder id
`…/generator_generic_slsa3.yml@f7dd8c54…`, config source
`refs/tags/v0.3.4` at `210573d…` (= the tagged commit),
buildInvocationID `49822933144-1`, and both subject sha256 values
equal to the downloaded assets and to `SHA256SUMS`. This is the
first release whose provenance is signed inside an isolated
builder (SLSA Build L3, ADR-F16); `gh attestation verify` (L2)
remains the verification path for v0.3.0–v0.3.3 only. README
release line updated to v0.3.4 / L3.
Published: https://github.com/kefyusuf/kovan-fabrika/releases/tag/v0.3.4

**PR flow:** branch `docs/release-evidence-v034` → PR #54. CI green
including installed-smoke and the coverage gate — run 49823749932.
Merged under branch protection (ADR-F15) with the maintainer's
merge-on-green decision.
