# Evaluation lane — operational resume of run 48890263738

**Run:** `48891062356` · **Resumed:** `48890263738` · **Base producer cycle:** `48875118218`
**Direction:** v68 · **Class:** `OPERATIONAL_RESUME` · **New evidence:** no
**Verdict:** `OPERATIONAL_RESUME_VERIFIED` (exit 0, 0 failed controls)
**Audit:** `PENDING_INDEPENDENT_AUDIT` · `accepted_as_evidence=false`

## 0. Why this cycle exists

Run `48890263738` failed at team step **`Run lane cycle`** and never reached an
audit. The control plane re-dispatched the same evaluation work six times. Per
v68 ordered work item (5), the lane has **no discriminating same-question work**
until Core Product ships the missing `server/served` bundle and a 3-language
counter-authority population; repeating the frozen bench, the D2 profile or the
bypass diagnosis is zero delta. This cycle is therefore **operational**: verify
the persisted producer snapshot, diagnose the orchestration failure, and make
the snapshot audit-ready. It adds no quality measurement and moves no bar.

The resume base is `origin/cycle/core/evaluation/48890263738/team` =
`84ad0cee2119a6f8f287efd4e1f76849000eead6`, the producer commit of cycle
`48875118218`. `origin/lab/evaluation` points at the same commit.

## 1. H1 — the persisted snapshot is intact and replays exactly

- All **10/10** claim-bearing artifacts of cycle `48875118218` re-hash
  byte-exactly (instrument prints `snapshot_pins.all_match = true`).
- The frozen instrument `evaluation/v68_item2_precondition_gate.py`
  (`9c2b78c8…`) was re-executed **unchanged** on the same accepted product mount
  `/tmp/lex_accepted/product`, HEAD `b8190ef9d6fa76645ffdac62c8b0eecb6ea6fd50`.
- Replay equality holds on **all 21** measurement-bearing fields; mismatch list
  is empty. Replayed verdict `NOT_YET_DISCRIMINATING`, exit 0, failed controls
  `[]`.
- Base identity: `84ad0cee` is a commit, is an ancestor of HEAD, and its subject
  names prior cycle `48875118218`. At execution HEAD is the freeze commit
  `aff9021a`; that is the expected consequence of freeze-first ordering, and the
  base remains an ancestor (`head_equals_base_at_resume=false` is therefore
  expected, not a mismatch).

## 2. H2 — orchestration failure diagnosed (pinned capture; exact error bounded)

Pinned public-REST + git evidence (`/tmp/orch_facts.json`, captured at freeze):

| run | failing step | exit | validate | write-scope | audit | integrate | persist | branch sha |
|---|---|---|---|---|---|---|---|---|
| 48887008309 | Run lane cycle | 1 | skipped | skipped | skipped | skipped | success | `84ad0cee` |
| 48888036796 | Run lane cycle | 1 | skipped | skipped | skipped | skipped | success | `84ad0cee` |
| 48888814533 | Run lane cycle | 1 | skipped | skipped | skipped | skipped | success | `84ad0cee` |
| 48889026667 | Run lane cycle | 1 | skipped | skipped | skipped | skipped | success | `84ad0cee` |
| 48889264650 | Run lane cycle | 1 | skipped | skipped | skipped | skipped | **failure** | *(no branch)* |
| **48890263738** | **Run lane cycle** | **1** | **skipped** | **skipped** | **skipped** | **skipped** | **success** | **`84ad0cee`** |

- Failure class: `AGENT_STEP_EXIT_1_ZERO_DELTA_LOOP`. This is **not** a
  validation failure and **not** a write-scope failure — both downstream steps
  were skipped because the agent step died first. Audit and integrate never ran.
- Persist "succeeded" but wrote **zero durable delta**: every persisted team
  branch is the base producer commit.
- **Candidate** cause (not asserted): preferred model `opencode/x-preview-f-free`
  was absent from the catalog (`catalog_present=false`) and the wrapper resolved
  `opencode/mimo-v2.6-flash-free`; the agent step then exited 1 without a
  transient-network retry signature.
- **Undetermined (bounded):** the exact model-side error text. The job-log
  endpoint returns **HTTP 403** to an unauthenticated client. It is disclosed
  and never invented.

**Control-plane consequence:** stop re-dispatching this exact cycle; fix the
model resolution / wrapper path. Until then a dispatch can only re-persist
`84ad0cee`.

## 3. H3 — v68 item-(2) decision unchanged

On the same mount (`b8190ef9`): **P1 true; P2 false; P3 false** →
`NOT_YET_DISCRIMINATING`.

- P2: `server/served` deficit **1** (frozen 4 vs post-repair 3).
- P3: **0** scored counter-authority candidates in packet `39319405429`.
- Controls all hold; the standing falsification, D2 profile and
  `d2_path_scope_probe` were **not** re-run (`false`), and no universal-174k
  benchmark ran.

## 4. H4 — reuse suites: no new regression, one disclosed count discrepancy

Executed **unchanged** via `evaluation.no_pytest_runner` (pytest absent; shim
counts are an upper bound, unsupported = NOT-RUN).

- **Observed:** `98 passed / 2 failed / 6 unsupported` (2 failing files).
- **Hypothesis expected:** `96 / 3 / 6` (3 failing files).
- Delta isolated to `tests/evaluation/test_minimal_retrieval_ca_benchmark.py`:
  **19 passed + 2 failed** → **21 passed + 0 failed**. The same file passes
  **21/0** on a clean detached worktree at base commit `84ad0cee`, so its two
  prior failures are **not reproducible from the committed base** and are
  attributed to the prior run's checkout/working-tree context, not a persistent
  regression.
- Unchanged failures: `test_mount_provenance_gate.py` (1) and
  `test_multilingual_counter_probe_validity.py` (1; known input-pin drift
  `de704d48 → b8190ef9`).
- H4's rule — *no new failure beyond the pre-existing set* — **holds**. Its
  exact count did not, and is reported as observed, never rounded to a pass. The
  committed `48875118218` artifact itself has an internal count inconsistency
  (fast_mvp per-file failures sum to 3, totals record 2); it is preserved
  untouched and not re-used to claim anything.
- Disclosure-clobber restore (F-3B): the committed
  `results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json`
  was restored byte-exactly and the rerun re-homed under run id `48891062356`.

## 5. H5 — snapshot audit-ready

`state/evaluation.json` gains an `operational_resume_48891062356` block with:
`direction_version=68`, `cycle_status=COMPLETE`, `audit_status=PENDING_INDEPENDENT_AUDIT`,
**`accepted_run_id` unchanged at `40258497460`**, and fail-closed posture
(`packet_admitted`, `machine_gate_ready`, `human_gate_ready`,
`ready_for_owner_session`, `owner_decision_required` all false). Every written
path lies inside `evaluation/`, `tests/evaluation/`, `results/evaluation/`,
`reports/evaluation/` or `state/evaluation.json`.

## 6. Integrity disclosures

1. **Relative `--out` print crash.** The first invocation used a relative
   `--out`; the frozen instrument wrote the complete record, then crashed in its
   final `relative_to(REPO)` print (`ValueError`). Re-executed with an absolute
   path under the repo using the **unchanged** frozen instrument; verdict
   identical. No measurement effect; disclosed, not hidden.
2. **Freeze amendment.** The committed state updater hard-coded the
   hypothesis's failure list; after observing `98/2/6` it now derives the
   failing-file list from the reuse artifact. Because the updater was pinned in
   `FREEZE_V1`, its pin is superseded in
   `FREEZE_V1_1_AMENDMENT.json`; the hypothesis, verification instrument, reuse
   runner and contract test pins are unchanged.
3. **No fabrication.** The exact model error, the "pre-existing" character of the
   minimal-retrieval failures and the old artifact's internal count are stated
   only to the extent the evidence supports.

## 7. Provenance

- Freeze-of-record: `evaluation/OPERATIONAL_RESUME_48891062356_FREEZE_V1.json`
  (`a261e73e…`); amendment `…_FREEZE_V1_1_AMENDMENT.json`.
- Result: `results/evaluation/operational_resume/48891062356.json`
  (`3b08f28b…`); replay `…_v68_replay.json` (`41991ae3…`).
- Reuse: `results/evaluation/orchestration/48891062356_reused_tests_multiling_prov.json`
  (`3f9cc98a…`); shim records `…_fast_mvp_pytest_shim.json`,
  `…_multiling_prov_pytest_shim.json`.
- Commits: freeze `aff9021a`; amendment `f6689ef8`; result/state commit follows.

## 8. Claim ceiling

**Operational verification only.** This report establishes that a persisted
producer snapshot is intact and reproducible and diagnoses why its dispatching
workflow failed. It adds **no** new quality measurement, moves **no** frozen
bar, admits **no** packet, issues **no** serve verdict, and makes **no**
jurist-utility or human-gate claim. It must never be quoted as new product
evidence or as a counter-authority measurement.
