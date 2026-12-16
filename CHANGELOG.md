# Changelog — KOVAN

Format: [Keep a Changelog](https://keepachangelog.com/) · Versioning: [SemVer](https://semver.org/).
All dates UTC. This log tracks the `fabrika/` package (kovan-fabrika).

## [Unreleased]

## [0.3.4] — 2026-12-16

### Changed
- **Release provenance to SLSA Build L3 (ADR-F16):** the release
  workflow now gets provenance from the isolated
  `slsa-github-generator` generic workflow (SHA-pinned, compiled
  from source) instead of `attest-build-provenance` (L2). Tagged
  releases from the next version carry `multiple.intoto.jsonl`
  among their assets. Evidence §64.

## [0.3.3] — 2026-12-16

### Added
- **Live pilot week 3 (cloud):** feature-only backlog against the
  accumulated clone — classification and weighted-average helpers
  accepted first-turn with the cloud producer; the test-writing
  task was rejected twice (dict return unpacked as tuple) and
  retries stopped as a stable model limit. Evidence §60. An
  explicit-shape retry backlog (dict fields spelled out in the task
  text) was then accepted first-turn with the cloud producer,
  completing the week-3 chain at 3 of 3. Evidence §61.

## [0.3.2] — 2026-12-16

### Fixed
- **Compliance local-module false positive:** the provenance gate
  treated repo-local imports (e.g. extending a test file's
  `from sicaklik import ...` line) as foreign third-party imports
  and rejected otherwise-clean diffs. Local module roots derived
  from the target repo are now excluded from the foreign check —
  found via the cloud week-1 rerun, after which LIVEW1-3 was
  accepted on the first attempt.

### Added
- **Gate signal notes persisted in the ledger:** failing gate
  details now carry the producing layer's note (apply errors,
  compliance/copy suspicion, eval findings, reviewer rationale),
  so live rejections are diagnosable from run artifacts alone.
  Week-2 run 2 used this to attribute both rejections to
  inapplicable diffs (fabricated/omitted context lines).
- **Few-shot diff example in the live prompt:** the adapter system
  prompt now carries a canonical unified-diff example and an
  explicit "copy context lines verbatim, invent none" rule. With
  it, live week-1 run 7 accepted LIVEW1-2 on the first attempt
  (accumulated pilot base); run 8's test-writing task produced no
  parseable diff and was correctly rejected. Evidence §49.
- **Live adapter robustness (week-1 follow-up):** `--model-timeout`
  (also `model_timeout` in user.yaml) drives both model and reviewer
  HTTP timeouts; the adapter recounts unified-diff hunk headers
  from the diff body (models miscount them) and normalizes blank
  context lines to proper space-prefixed form; `Loop` converts
  adapter exceptions into fail-closed candidates instead of
  crashing the run; `apply_patch` tries plain apply before the
  `--unidiff-zero` fallback; hunk headers missing the `+side` are
  rebuilt from the relocated old start plus cumulative delta.
  Live week-1 run 3 accepted its first
  chained task end to end (all blocking gates OK).
- **Live pilot week 1 (local model):** `pilot-live-backlog.yaml`
  (three chained additive tasks on a clone target) and the week-1
  protocol in `PILOT.md` (Ollama producer `qwen3:8b`, separate
  reviewer model). First live run: attempt 1 timed out twice at the
  60 s adapter budget, attempt 2 produced a functionally correct
  diff whose hunk counts were wrong, so nothing was accepted and
  the dependent tasks correctly waited — timeout configurability
  and hunk recount are the follow-up slice. Evidence §45.
## [0.3.1] — 2026-12-15

### Added
- **eval_run error-path tests:** invalid repo, empty set, runner
  timeout, missing/malformed runner output and CLI exit codes are
  now covered (eval_run 69% → 98%); product total stays 92% and the
  coverage floor ratchets 90 → 91.
- **Skill lifecycle tests:** activation criteria (failing skill test,
  missing skill, approval write-back, missing-field insertion) and
  the `skill` CLI (list/activate/report) are now covered; skill.py
  76% → 98%, product total 90% → 92%, coverage floor ratcheted
  88 → 90.
- **Error-path and seedtest coverage:** `_DogrulayanAdapter`
  fail-closed paths (adapter error, reviewer error, eval findings,
  skill weakening scan) and `seedtest.main`/`compare` are now unit
  tested; kovan.py 93% → 96%, seedtest 67% → 99%, product total
  89% → 90%, coverage floor ratcheted 87 → 88. The skill scan test
  also exposed and fixed a detector bug: new test files
  (`--- /dev/null`) reset target detection, hiding weak assertions
  in newly added test files.
- **Live-path CLI tests:** `kovan run --adapter http` is now covered
  end to end with stub model/reviewer endpoints (real test command,
  provenance, 90-case eval, escalated review gate, diff artifact,
  clean target repo afterwards) plus the keyless fail-closed path.
  Product coverage measured 89% afterwards (kovan.py 77% → 93%);
  the coverage floor ratchets 85 → 87.
- **Proposed diffs persisted per run:** the loop writes every
  candidate diff to `diffs/<task>-a<attempt>.diff` in the run
  directory (recorded as `diffs` in ozet.json), so live rejections
  are diagnosable after the fact instead of requiring probe calls.
  Verified live: smoke-6 accepted on attempt 2 with both attempt
  diffs preserved and the target repo clean.
- **Live-mode prompt context and apply robustness:** the HTTP
  adapter now quotes touched files (line-numbered, size-bounded)
  into the prompt, the system prompt pins diff header/hunk/
  indentation format, the default token budget rises to 4096 for
  thinking models, `git apply` accepts zero-context hunks against
  LF-normalized targets (CRLF checkouts), and `eval_run` now resets
  the target repo on every exit path — a successful eval previously
  left the model diff applied. Verified live against a local
  Ollama model (one acceptance, then a variance rejection; repo
  clean either way).
- **queue_build on resources resolution:** the last diagnostic tool
  still assuming the source layout now reads skills via
  `find_resource` and anchors `--runs/--shift-runs/--out` defaults
  at the working directory.
- **Coverage baseline gate (PILOT-5):** CI runs the suite under
  coverage (pinned in `requirements-ci.lock`) and fails below
  `fail_under = 85` for the product modules (measured 86% at
  adoption; tests/fixtures omitted). Ratchet the floor as coverage
  grows; per-file lows today are seedtest/eval_run/skill/kovan-live.
- **Mypy scope covers the test suite (PILOT-4):** the
  `[tool.mypy]` exclude no longer covers `tests/` (fixture trees
  still excluded); measured cost of the full suite was a single
  annotation fix in `test_simulation`, so the planned two-step
  widening completed in one. CI now type-checks 46 files.
- **Diagnostic tools on resources resolution (PILOT-3):** retro,
  mutation, simulation and eval_run no longer assume the source
  layout — skills/eval runner/sample repo resolve via
  `$KOVAN_HOME` → module dir → cwd, and retro/simulation outputs
  default under the working directory.
- **Workspace hygiene guard (PILOT-1/2):** retro now scans the working
  tree for `(2)` duplicate-name files and emits a mechanical check
  when present (18 divergent copies currently inventoried and kept
  for review; only the 7 byte-identical duplicates were deleted).
  `.gitignore` now covers `graft/`, `.scratch/`, `arastirma/`, the
  nested `kovan-fabrika/` mirror and `sync-yayin.ps1` — all local-only,
  none of it deleted except the verified-identical duplicates.
- **Dry pilot week 0 (self-hosting):** `fabrika/loop/pilot-backlog.yaml`
  holds six real remaining-work items (duplicate-file quarantine with
  a dependent retro guard, resources for diagnostic tools, mypy test
  scope, coverage gate, C3 decisions) and `fabrika/PILOT.md` defines
  the protocol. First two dry runs executed: PILOT-1 completed day 1
  (canary), PILOT-2 admitted day 2 through the completed file and
  accepted; PILOT-5 blocked by the policy gate because
  `.github/workflows/` is a forbidden path — reclassified C3. Dry
  GPK proxy 2/5 first-turn (synthetic fixture, not model quality).
  Evidence: EVIDENCE-UPDATE §31.

## [0.3.0] — 2026-12-15

### Added
- **Tag-driven release workflow (issue #9 slice 3):** pushing a
  `v*` tag that matches the package version builds wheel+sdist with
  locked tools, generates the SBOM and SHA256SUMS, attaches SLSA
  build provenance (Build L2), and publishes a GitHub Release.
  No package-index publishing.

### Changed
- **SBOM from lockfile (issue #9 slice 2):** `sbom.py` now takes
  versions from `requirements.lock` first (then `requirements.txt`,
  then `pyproject.toml` pins, then the environment), names packages
  by distribution with `pkg:pypi/...` external references, and
  `kovan run` emits `sbom.json` into every run directory (dry mode:
  this package's own tree) — as the README already claimed. Format
  stays SPDX 2.3 only; CycloneDX is deferred until a consumer needs
  it (decision recorded in the `sbom.py` docstring).
- **Hashed dependency locks (issue #9 slice 1):** `requirements.lock`
  (runtime, compiled from `pyproject.toml`) and
  `requirements-ci.lock` (CI tools, from `requirements-ci.in`) pin
  exact versions with sha256 hashes for every wheel/sdist; CI and
  the installed-wheel smoke now install from the locks instead of
  floating ranges. Regenerate with pip-compile (commands in the
  lock headers / `requirements-ci.in`).
- **Gate-order documentation reconciled (issue #2 slice 4, ADR-F14):**
  README, CONTRIBUTING and the SYSTEM §5 table now state the executed
  decision order (`policy → lint → types → tests → provenance →
  review → eval → cost` from `gates.yaml`), an inventory test enforces
  it, and decision order is distinguished from measurement collection
  (live signals are collected in the adapter before decisions). No
  gate semantics changed; QUALITY.md already matched.
- **Installed CLI resource resolution (issue #2 slice 3):** the wheel
  ships only .py modules, so entry points now resolve configuration
  resources at runtime — `$KOVAN_HOME`, then the module directory
  (source checkout), then the working directory (`resources.py`) —
  and anchor outputs at the explicit `--out` or the working
  directory, never inside the module directory. A clean-venv smoke
  job (`smoke_installed.py`) qualifies the installed `kovan` end to
  end in CI. Diagnostic tools without entry points (retro, mutation,
  simulation, eval_run) still assume the source layout.
- **Lint/type gates wired into CI (issue #2 slice 2):** `ruff check`
  and `mypy` now run as blocking steps (pinned tool versions) before
  the test suite, with the baseline declared in `fabrika/pyproject.toml`
  (`[tool.ruff]` select E/F/I/UP/SIM/RUF ignoring E501 and the
  ambiguous-Unicode rules that would flag Turkish runtime strings;
  `[tool.mypy]` python_version 3.11 over the loop modules, tests and
  fixture trees excluded for now). Clearing the baseline fixed real
  issues: a possibly-None regex match in the night scan, an int/str
  mix in compliance token signatures, and unused imports/variables.
  `ChangeClass` is now a `StrEnum`.
- **CI test inventory (issue #2 slice 1):** the workflow no longer
  enumerates test files by hand; it runs `python -m unittest discover`
  on a Python 3.11–3.13 matrix matching the declared support range.
  `tests/skills/` gained an `__init__.py` so discovery no longer
  silently skips the gate test there, and a new inventory test pins
  the contract: discovery must cover every test file and match the
  SYSTEM.md total (185 at this revision; two `def test_` strings in
  test_verify fixtures are not runner tests).

### Fixed
- **Capacity lifecycle (issue #1):** a dependent task whose prerequisite was
  delivered in an earlier run is now admitted and runnable instead of being
  deferred forever. The planner carries validated completed prerequisites
  across runs, resolves dependencies regardless of priority order in the
  same round, and rejects duplicate backlog IDs; missing IDs and dependency
  cycles defer deterministically. The execution loop enforces readiness
  (a dependent is never proposed before its prerequisite is gate-accepted
  or previously delivered), canary selection is dependency-closed, and
  completion records now carry a `mode` field: dry records are not live
  delivery evidence, and legacy records without `mode` count as dry only.
  The >400 LOC and 85% utilization rules are documented as advisory, not
  enforced by the capacity valve.

## [0.2.1] — 2026-11-16

### Fixed
- **Windows console trap (cp1252):** with stdout/stderr attached to a pipe,
  Turkish `print` output killed the process with `UnicodeEncodeError`; ten
  night runs crashed *after* artifacts were written. `konsol.hazirla()` is
  now bound at 11 CLI entry points (UTF-8 + `errors="replace"`).
- `gece-kos.ps1` / `hafta-kos.ps1`: `PYTHONIOENCODING=utf-8`, UTF-8 logs,
  the `--tamamlanan` path is passed via a variable.
- Queue progression proven: `state/tamamlanan.jsonl` grew 5→6 records
  (K-106); blocked/deferred tasks still never count as done (m.4 rule).

### Added
- `retro.py --log-saglik`: scans run logs for crash signatures
  (Traceback/UnicodeEncodeError; UTF-16 BOM detection included). Exits 1
  when a broken log exists — the weekly retro emits this as a mechanical
  check.
- `state/gece-durum.log`: nightly record of both runs' exit codes + log
  cleanliness.
- CI: `test_kuyruk_uret.py` + `test_konsol.py` joined the list; a "log
  integrity scan" step was added.
- Sector-norm files: CHANGELOG, SECURITY, CONTRIBUTING, CoC, PR/issue
  templates; pyproject PEP 639 license + classifiers.

### Package
- The `konsol` module joined py-modules (never missing after install).
- Version 0.2.0 → 0.2.1.

## [0.2.0] — 2026-11-08 (v2 system)

### Added
- 3-line architecture: **vardiya** (night source scan), **gece** (gated
  run), **hafta** (retro + drill); roles reduced 14→6.
- Queue progression: accepted tasks are recorded via `--tamamlanan`;
  blocked ones never are.
- `dogrula.py`: git apply + real test execution; dirty-tree protection
  (fail-closed) and a `--geri-al` CLI.
- `uyum.py`: duplicate-block detection (structural signature, 6-variant
  robustness-tested), duplicate functions, allowlist.
- `adapter_http.py`: OpenAI-compatible adapter, egress logging; produces
  no gate signals.
- `sbom.py`: SPDX 2.3 JSON (toward NTIA minimum elements).
- `mutasyon.py`: AST mutations + kill score (6/6 mutants killed).
- `tatbikat.py`: S1 runbook, 5 steps (5/5 PASS); `simulasyon.py` N-day
  operation simulation; `kuyruk_uret.py` evidence-based task proposals.
- Live gate order: policy→tests→provenance→lint→types→review→eval
  (blocking, 0.90)→cost.

## [0.1.0] — 2026-11-04 (first line)

### Added
- `kovan.py` core: capacity-bounded plan/run/verify/status; ledger (JSONL),
  budget, circuit breaker, plateau, resume.
- `kapasite.py`: LOC→hours, M/M/1 queue, acceptance decision; `seedtest.py`
  deterministic scenarios.
- Scheduler installations: KOVAN-Gece (23:00), KOVAN-Hafta (Fri 18:00).
