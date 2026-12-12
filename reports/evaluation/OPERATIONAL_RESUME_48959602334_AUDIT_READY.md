# Evaluation lane — operational resume of run 48959602334 → 48960375336

Status: **AUDIT_READY_PENDING_INDEPENDENT_AUDIT**
Lane: evaluation · Direction: v68 · Producing run: **48960375336**
Resumed run: **48959602334** · Verified claim-bearing run: **48953045494**
Accepted peer mount: `/tmp/lex_accepted/product` @ `fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3`

This report is the human entry point to the hash-indexed pack
`results/evaluation/operational_resume_48960375336/AUDIT_INDEX_48960375336.json`.
Every number below is re-derivable from a committed artifact by importing the
lane's frozen code; nothing here is a new measurement.

## 1. Why this run exists

The evaluation lane owed an independent audit of run **48953045494**, whose team
job succeeded and produced the pending FAST-MVP map-partition benchmark. That
audit died twice:

1. **48953045494** – team job success; the `Independent audit` job's
   `Independent audit` step ran ~2704 s (the wrapper's 45-minute
   `LEX_WORK_QUANTUM_EXPIRED` boundary) and failed. `Enforce audit scope and
   read gate` was skipped, no audit branch and no `CYCLE_*_GATE.json` were
   written, and `Integrate accepted audit` was skipped. Failure class:
   `AUDIT_WORK_QUANTUM_EXPIRED_NO_GATE`.
2. **48959602334** – an operational resume of that snapshot. Its team job failed
   at **`Run lane cycle`** after ~451 s; `Validate active MVP producer state`,
   `Enforce lane write scope`, audit and integrate were all **skipped**, while
   `Persist team snapshot` succeeded (`if: always()`). The persisted team branch
   is byte-identical to 48953045494's (`4a84cef1fb0d2c98e47f19e8bf599f76431a27af`),
   i.e. **zero durable delta**. Failure class:
   `PRODUCER_NO_DURABLE_DELTA_ON_OPERATIONAL_RESUME`.

The mandatory-delta guard (`LEX_REQUIRE_DELTA=1`, set unconditionally for
evaluation, including `repair_round=0`) exits 67 (`LEX_ZERO_DELTA_REPAIR`) when
the agent exits 0 with HEAD unchanged. That is the **most consistent inference**;
it is not log-confirmed, because unauthenticated job logs return HTTP 403. A
non-transient agent non-zero exit would produce the same no-delta snapshot and
the same failed step. This resume therefore **produces a durable delta and
preserves the earlier work** rather than re-measuring it.

No claim-bearing artifact was lost: all predecessor artifacts resolve and are
re-hashed below.

## 2. Diagnosis (11/11 checks, `DIAGNOSIS_CONFIRMED`)

Source: `results/evaluation/operational_resume_48960375336/diagnosis_48959602334.json`
(raw API records: `.../api/run_48959602334_api.json`, `.../api/jobs_48959602334_api.json`).

| Check | Result |
|---|---|
| resumed run conclusion = failure | pass |
| team job failed at `Run lane cycle` (451 s) | pass |
| producer-state validation skipped | pass |
| write-scope enforcement skipped | pass |
| snapshot persisted despite failure (`if: always()`) | pass |
| audit + integrate skipped on resumed run | pass |
| resilience job recovered the chain | pass |
| predecessor team job succeeded | pass |
| predecessor audit died ~2704 s with no gate/branch | pass |
| predecessor integrate skipped | pass |
| resumed snapshot == predecessor snapshot (`4a84cef1…`) | pass |

## 3. Deliverable verification (`DELIVERABLE_VERIFIED`)

Source: `.../deliverable_verification_48960375336.json`. Every artifact below
re-hashes to its recorded pin.

| Artifact | sha256 | Match |
|---|---|---|
| v1 result `48953045494.json` | `dfc1e7bc…12f9c` | yes |
| v2 result `48953045494_v2.json` | `1d279f9b…b340f` | yes |
| v2 hypothesis | `08ec2edc…a6a4b` | yes |
| v2 instrument | `da62feb…0695` | yes |
| v1 helper | `17c21712…6cbf` | yes |
| frozen retrieval spec | `187b0e54…8ba72` | yes |
| accepted matcher `gates.py` | `f9bbbc7d…7a6d9` | yes |
| canonicaliser `frozen.py` | `46add5d0…5b5c3` | yes |

The two test files corrected after the original freeze re-hash to their
**corrected** shas, and the correction record discloses the original shas; the
instrument and metric are unchanged (`test_correction_rows`, both `true`).

Preserved claim, unchanged:

- v1 verdict **`NOT_MEASURED_VACUOUS`** (failed controls C6 non-vacuity,
  C7 source-validity) — kept, not rewritten.
- v2 verdict **`MAP_PARTITION_NOT_REPRODUCIBLE_ON_IDENTICAL_INPUT`**:
  `retention_losses = []` (R1 split-retention holds), `failed_controls = []`,
  `n_eligible_same_set_pairs = 242`, `n_failing_same_set_pairs = 31`.

Ordered-direction items:

- **Item (1)** — the v68 bypass-clause correction of record is present and
  unchanged; it is **not re-executed** here.
  `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md`,
  `results/evaluation/bypass_clause_correction/40144816305.json`.
- **Item (2)** — cited as **`NOT_YET_DISCRIMINATING`** from
  `results/evaluation/v68_item2_precondition_gate/48875118218.json`; **not
  re-derived** here (the full flagship-family regeneration precondition remains
  unmet).

## 4. Independent replay (`REPLAY_REPRODUCES`)

Source: `.../benchmark_replay_comparison_48960375336.json`; replay body:
`.../replay/48960375336_v2_replay.json`.

The frozen v2 instrument was imported and `evaluate()` run **twice** on the
mounted accepted product at the pinned head. It was **not** invoked through
`main()`, so the committed claim-bearing result was never written.

- Compared fields: all except `generated_at_utc` (wall clock) and the
  run-local `reproducibility` self-check block.
- `field_mismatches = {}`; `body_sha256` identical in both runs and equal to the
  committed body: `f3d6216f…e461`.
- `two_runs_structural_identical = true`; replay exit code 1 (the claim's own
  non-zero verdict exit).
- `committed_file_written_by_this_run = false`.

## 5. Tests (reuse-first, `SHIM_PASS`)

Source: `results/evaluation/orchestration/48960375336_reused_tests.json`
(per-group records `..._multiling_prov_shim.json`, `..._fast_mvp_shim.json`).

pytest is **absent** in this image; the committed `evaluation.no_pytest_runner`
shim is used. It is an **upper bound**: unsupported constructs are counted
**NOT-RUN**, never passed.

| Group | Passed | Failed | Unsupported |
|---|---|---|---|
| multilingual / provenance / boilerplate | 35 | 0 | 0 |
| FAST-MVP stability + state/nested contract | 20 | 0 | 12 |
| **total** | **55** | **0** | **12** |

The 12 unsupported are parametrised cases in `test_state_integrity_gate.py`
(10) and `test_nested_evidence_refs_guard.py` (2); the gates themselves are run
directly below. Known-red suites are **disclosed, not re-run to green**:
`test_mount_provenance_gate.py`, `test_minimal_retrieval_ca_benchmark.py`,
`test_multilingual_counter_probe_validity.py` (pre-existing failures recorded in
run 48875118218 — cited unchanged, never hidden).

No network call is made by any executed test or by the replay.

## 6. State integrity and nested refs

- `state_integrity_gate_48960375336.json`: **`ALL_CHECKS_PASS`**, 11/11,
  including `evidence_refs_n_matches`, `evidence_refs_resolve`, canonical indent,
  `no_unaudited_promotion`, `accepted_run_audited`, `root_lane_parity`.
- `nested_evidence_refs/48960375336_nested_evidence_refs.json`: resolves all
  top-level and nested refs; the two historical `CYCLE_40153908549` relocation
  pointers resolve through **branch history** once the clone is unshallowed.
  This checkout was initially shallow (`rev-list --count HEAD = 1`), which makes
  `git log --all -- path` miss all history; after `git fetch --unshallow` they
  classify as `RESOLVED_BRANCH_HISTORY`, not as defects. This is recorded as an
  environment fact, not a state change.
- Both state files now carry `run_id = 48960375336`, `accepted_run_id = 40258497460`
  (unchanged), `direction_version = 68` (unchanged), `audit_status =
  PENDING_INDEPENDENT_AUDIT`, `accepted_as_evidence = false`,
  `continue_recommended = false`. The prior `next_recommendation` is archived
  under `prior_next_recommendation_before_48960375336`.

## 7. Negative results and disclosures (kept, not smoothed)

- **rc 67 is inferred, not observed.** Job logs are HTTP 403 without
  authentication; the no-delta branch identity is the hard evidence, the exit
  code is the most consistent hypothesis.
- **The 45-minute audit quantum killed the predecessor audit.** This resume does
  not claim the audit "passed"; it re-establishes only that the pending work is
  intact and reproducible, then hands a small, hash-indexed pack to a fresh
  independent audit.
- **The map partition is still not reproducible.** `MAP_PARTITION_NOT_REPRODUCIBLE_ON_IDENTICAL_INPUT`
  stands. Product must record the commit + clustering input/seed and make the
  partition deterministic before any re-run of S1 can be discriminating.
- **12 shim cases are unsupported, not passed.** Counted as not-run.
- **3 known-red suites are not re-run** (pre-existing mount-pin drift).
- **No benchmark was re-run** other than the frozen v2 replay; no 174k benchmark,
  no network benchmark call, no frozen edit, no bar/rubric/threshold change.

## 8. Claim ceiling

Operational-resume verification and orchestration diagnosis only. The
run-48953045494 v2 claim and its ceiling are unchanged. No new product,
retrieval, serve, admission, label-soundness, human-gate or jurist-utility claim
is made. `accepted_run_id` is **not** advanced by the producer; only an
independent audit may promote.

## 9. Reproduce

```
PYTHONPATH=$PWD python3 evaluation/operational_resume_48959602334.py
PYTHONPATH=$PWD:/tmp/lex_accepted/product python3 evaluation/run_reused_tests_48960375336.py
PYTHONPATH=$PWD python3 evaluation/state_update_48960375336.py
PYTHONPATH=$PWD python3 evaluation/state_integrity_gate.py --run-id 48960375336 \
  --out results/evaluation/operational_resume_48960375336/state_integrity_gate_48960375336.json
PYTHONPATH=$PWD python3 evaluation/nested_evidence_refs_guard.py --run-id 48960375336 \
  --out-dir results/evaluation/operational_resume_48960375336/nested_evidence_refs
```
