# Operational resume #3 — run 48909083220 (audit-ready, completed by 48914295720)

- Direction: v68
- Lane: evaluation
- Producer snapshot resumed: run `48909083220`, team commit `7d346407` (tree `7df5eb0a`)
- Resuming run that finished the deliverable: `48914295720` (`workflow_dispatch`, head `4e3785ff`)
- Chain: `48890263738 → 48891062356 → 48900453851 → 48908307664 → 48909083220 → 48914295720`
- Cycle class: `OPERATIONAL_RESUME` — **no new same-question evidence cycle**
- Verdict: `OPERATIONAL_RESUME_VERIFIED` (exit 0), `failed_controls = []`
- accepted_run_id: `40258497460` (unchanged); this cycle is `PENDING_INDEPENDENT_AUDIT`, `accepted_as_evidence = false`; `continue_recommended = false`
- Posture: fail-closed (`packet_admitted`, `machine_gate_ready`, `human_gate_ready`, `ready_for_owner_session`, `owner_decision_required` all false)

## Bottom line

1. The persisted snapshot `7d346407` (run `48909083220`) is byte-intact: its five committed files re-hash to their git blobs, the tree is `7df5eb0a`, it is an ancestor of `HEAD`, and its subject names run `48909083220`.
2. The producer run `48909083220` **did not fail a product, validation or write-scope check**. Its only failing step was team step 6 `Run lane cycle`, which ran **2704 s** against the wrapper's **2700 s** work quantum. The pinned public-REST annotations are unambiguous: `LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2387`, `Agent quantum ended cleanly; workflow must snapshot and resume rather than hang.`, `Process completed with exit code 78.` ⇒ **`ORCHESTRATION_WORK_QUANTUM_EXPIRED`**. Steps 7 `Validate active MVP producer state` and 9 `Enforce lane write scope` were **skipped** (never ran); audit/integrate were skipped; resilience succeeded and dispatched `48914295720`.
3. The producer freeze commit was **incomplete**: it contained the hypothesis, instrument, reuse wrapper, state updater and prior-run REST capture, but not the `FREEZE_V1.json` manifest or the contract test that the instrument and state updater reference. The resuming run supplies those two files **before** executing the frozen instrument and records the gap as a disclosed amendment (no producer byte edited).
4. The frozen v68 item-(2) decision is unchanged and replays exactly: `NOT_YET_DISCRIMINATING` (P1 true, P2 false, P3 false; `server/served` deficit 1; 0 packet counter candidates), equality on **21** measurement-bearing fields, `mismatched_fields = []`.
5. The v68 item-(1) correction-of-record still holds on its own terms: mounted-byte correction verified, deliverable verdict deliberately `CORRECTION_NOT_CONFIRMED` because `CC6/CC7` (the `51d306c` lineage) are unconfirmable from the shallow accepted mount and remain disclosed in `failed_claims`.
6. Reuse-first suites reproduce the frozen profile **98 passed / 2 failed / 6 unsupported**, with exactly the two previously disclosed failing files, **once the frozen accepted mount head is restored**. A first execution against the advanced live mount (`fe3e1030`) gave `97 / 3 / 6`; the third failure was `test_v68_item2_precondition_gate.py` pinning `mount:state/product.json` to `5638e579…` vs the advanced `31100e10…`. It is a mount-advance artifact, not a regression; the first-execution bytes are preserved.

This cycle adds **no** quality measurement, moves **no** frozen bar, issues **no** serve verdict, and makes **no** jurist-utility or human-gate claim.

## 1. Producer snapshot integrity (run 48909083220)

| Check | Result |
|---|---|
| Snapshot commit `7d346407` object | commit, tree `7df5eb0a` matches pin |
| Snapshot is ancestor of HEAD | true |
| Snapshot subject names run `48909083220` | true |
| 5 committed files vs committed git blobs | 5/5 exact |
| 10 producer pins of cycle `48875118218` | 10/10 exact |
| 8 snapshot pins of the inner `754f252c` snapshot | 8/8 exact |

Snapshot files (sha256 of `git show 7d346407:<path>`, all equal to the worktree bytes):

```
8b8e128b…  evaluation/OPERATIONAL_RESUME_48909083220_HYPOTHESIS_V1.json
b99c5eb2…  evaluation/operational_resume_48909083220.py
6174e55b…  evaluation/run_reused_multiling_prov_tests_48909083220.py
c5b51d1c…  evaluation/update_state_48909083220.py
b8950452…  results/evaluation/orchestration/48908307664_rest_capture.json
```

## 2. Why the producer run aborted (H2 / outer diagnosis)

Public GitHub REST facts for run `48909083220` (unauthenticated, captured to `results/evaluation/orchestration/48909083220_rest_capture.json`, sha256 `3c6e4b55…`):

| Job | Conclusion | Key steps |
|---|---|---|
| `team` (150419532577) | **failure** | `Run lane cycle` **failure** 00:54:40→01:39:44 = **2704 s**; `Validate active MVP producer state` **skipped**; `Clean generated junk` success; `Enforce lane write scope` **skipped**; `Persist team snapshot` success (→ `7d346407`) |
| `audit` (150437209595) | **skipped** | — |
| `integrate` (150437209730) | **skipped** | — |
| `resilience` (150437208712) | **success** | `Recover failed chain and wake supervisor` success 01:40:01→01:40:07; dispatched `48914295720` (created 01:40:05, inside the window) |

Pinned failure annotations (from `/check-runs/150419532577/annotations`):

```
warning  LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2387
warning  Agent quantum ended cleanly; workflow must snapshot and resume rather than hang.
failure  Process completed with exit code 78.
```

Wrapper provenance `origin/main:.github/scripts/run-ox-with-retry.sh` (sha256 `bd3cae6b…`, unchanged since before the run): line 22 assigns `WORK_QUANTUM_SECONDS="${LEX_AGENT_QUANTUM_SECONDS:-2700}"`; line 183 emits the quantum warning; line 223 `exit 78`. The step's exit status equals the wrapper's because the `Run lane cycle` body is `set -euo pipefail` + an export + the wrapper invocation as its last command.

**Inferred class: `ORCHESTRATION_WORK_QUANTUM_EXPIRED`.** The exact model-side error text is **UNDETERMINED** (job/run logs return HTTP 403 to an unauthenticated client) and is never invented. The model-slot derivation (`core:evaluation:v68:48909083220` → `opencode/mimo-v2.6-flash-free`, index 0 of the 4-model health pool at `4e3785ff`) is recorded as a **candidate cause only**, never asserted as the root cause. This is **not** a product verdict, **not** a validation failure, **not** a write-scope failure, **not** a network stall, and **not** an agent exit-1.

The frozen instrument itself classifies the *prior* link `48908307664` independently (see §4): team `Run lane cycle` exit **1** after **317 s**, steps 7/9 skipped, zero durable delta — a different, earlier failure class (`ORCHESTRATION_LANE_CYCLE_AGENT_EXIT_NONZERO_NON_TRANSIENT`). Both facts are preserved; neither explains the other.

## 3. Freeze integrity and disclosed supply

The freeze was committed at `7d346407` before any completion execution. The resuming run added, before the frozen instrument ran:

- `evaluation/OPERATIONAL_RESUME_48909083220_FREEZE_V1.json` — pins the hypothesis (`8b8e128b…`), instrument (`b99c5eb2…`), reuse wrapper (`6174e55b…`), state updater (`c5b51d1c…`) and contract test (`ccb8590c…`); records the `amendment` that these two files were missing from the producer commit.
- `tests/evaluation/test_operational_resume_48909083220.py` — the contract test the state updater and hypothesis reference.

No committed producer byte was edited. The freeze record and contract test are stated as supplied-by-resume, not as producer work.

## 4. v68 item-(2) replay (H3)

The frozen instrument `evaluation/operational_resume_48909083220.py` (sha256 `b99c5eb2…`) was executed unchanged against the **frozen accepted mount head** `b8190ef9`. It reproduces the committed measurement on all **21** measurement-bearing fields, `mismatched_fields = []`, `failed_controls = []`:

- verdict: `NOT_YET_DISCRIMINATING`
- P1 rejection/incumbent leg: `true`
- P2 full flagship family: `false` (`server/served` 3 post-repair vs 4 frozen, deficit 1)
- P3 packet-of-record: `false` (0 scored counter-authority candidates)
- prior-link classification: `ORCHESTRATION_LANE_CYCLE_AGENT_EXIT_NONZERO_NON_TRANSIENT` (317 s, exit 1)
- no standing falsification re-run, no D2 profile re-run, no `d2_path_scope_probe`, no universal-174k benchmark, 0 network calls

Result: `results/evaluation/operational_resume/48909083220.json` (sha256 `e8ea8312…`); replay: `…_v68_replay.json` (sha256 `4a6e5e77…`).

## 5. v68 item-(1) correction-of-record (H5)

Pinned and re-verified against mounted bytes:

- Report `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` sha256 `b10eeb3a…`
- Result `results/evaluation/bypass_clause_correction/40113448025.json` sha256 `6dd962ea…`
- Bundle `results/product/offline_slice/20261024T142517Z/rent-default.bundle.json` sha256 `6eee1149…`
- Span: `applied=true`, `n_candidates=1`, `n_selected=0`, `n_abstained=1`, `abstained_ids=["gr_gerichte_ERZ 2010 25"]`, `abstention_reasons={"pivot_absent":1}`, `frozen_rules_sha256=4457e971…`
- Incumbent row `gr_gerichte_ERZ 2010 25`: `counter_evidence_verified=true`, `counter_status=candidate-limiting`, `counter_uncertainty=0.2`
- `measurement_unchanged=true`; all of the deliverable's own controls hold

Honest boundary: the deliverable's verdict is **`CORRECTION_NOT_CONFIRMED`**, not `VERIFIED`. Nine substantive claim checks are ok (`CC1–CC5`, `CC8–CC11`); **`CC6` (accepted-code-path file:line) and `CC7` (`51d306c` diff provenance) are unconfirmed** because the shallow accepted mount does not contain historical commit `51d306c`; they are listed in the deliverable's `failed_claims`. The corrected statement of record stands: the bypass leg is closed at the accepted head, and the binding residual is rejection/incumbent handling.

## 6. Reuse-first suites (H4) and the mount-advance disclosure

`evaluation/run_reused_multiling_prov_tests_48909083220.py` (a run-id wrapper over the committed `…48875118218` runner; no test edited) under the absent-pytest shim, executed at the **frozen** accepted mount head `b8190ef9`:

- Totals: **98 passed / 2 failed / 6 unsupported** (identical to the prior resume)
- `tests/evaluation/test_mount_provenance_gate.py`: 8 passed / 1 failed / 4 unsupported
- `tests/evaluation/test_multilingual_counter_probe_validity.py`: 6 passed / 1 failed / 1 unsupported

Both failures are the previously disclosed pre-existing ones (mount-provenance state pointer; multilingual pin drift `de704d48` → `b8190ef9`). No new failure is attributable to this run.

The live mounted accepted head had advanced from `b8190ef9` to `fe3e1030` (`product cycle 48906470695`, committed 01:06:18Z, i.e. **after** the producer mounted its snapshot at 00:54:38Z). A **first** execution against that advanced mount yielded **97 / 3 / 6**; the third failure was `test_v68_item2_precondition_gate.py` → `test_hypothesis_family_pins_resolve_on_the_mount_if_present`, pinning `mount:state/product.json` to `5638e579…` (the frozen head) but observing `31100e10…` (the advanced head). Restoring the frozen head `b8190ef9` for the execution reproduces `98 / 2 / 6` and makes the gate test pass. The first-execution artifacts are preserved verbatim under `results/evaluation/orchestration/first_execution_mount_advanced/` (no overwrite); this is an honest disclosure, not a hidden rerun.

Shim counts are an upper bound; unsupported constructs are not-run, never passed.

## 7. What this does not claim

- Not a new counter-authority or quality measurement.
- Not a serve, admission, packet, human-gate or jurist-usefulness verdict.
- Not a re-run of the standing falsifier, the D2 profile, `d2_path_scope_probe` or any universal-174k benchmark.
- Not a confirmation of the `CC6/CC7` `51d306c` provenance lineage.
- Not a resolution of the v68 item-(2) precondition: it remains unmet (`server/served` deficit 1 and no full-family / 3-language counter population).
- Not a claim that the producer's 2704 s work-quantum expiry had any particular model-side cause.

## 8. Recommendation

v68 item-(2) stays **`NOT_YET_DISCRIMINATING`**; the lane has **no discriminating same-question work** until Core Product ships the missing `server/served` bundle **and** a full-family / 3-language counter-authority population. Re-dispatching this exact operational cycle is noise, not evidence. The audit of this snapshot may proceed on the artifacts below.

## 9. Recompute (offline)

```bash
# 1. build the pinned orchestration capture for the producer run (uses saved raw REST payloads)
python3 evaluation/build_resume_48909083220_capture.py

# 2. frozen deliverable at the frozen accepted mount head
(cd /tmp/lex_accepted/product && git checkout --detach b8190ef9)
PYTHONPATH="$PWD" python3 -m evaluation.operational_resume_48909083220 \
  --out "$PWD/results/evaluation/operational_resume/48909083220.json"
PYTHONPATH="$PWD:/tmp/lex_accepted/product" \
  python3 evaluation/run_reused_multiling_prov_tests_48909083220.py

# 3. state (frozen updater, then resuming-run addendum) and contract test
python3 evaluation/update_state_48909083220.py
python3 evaluation/update_state_48914295720.py
python3 tests/evaluation/test_operational_resume_48909083220.py
```

## 10. Evidence hashes

| Artifact | sha256 |
|---|---|
| `results/evaluation/orchestration/48909083220_rest_capture.json` | `3c6e4b55ebf3b3ed03f97cfa0af4a9bfc699e2264e5f1725b3ae8f135df1f594` |
| `results/evaluation/operational_resume/48909083220.json` | `e8ea8312691f43225e13efe43d4d74e91029a57dc47165ffda3c2d8003e4eb6c` |
| `results/evaluation/operational_resume/48909083220_v68_replay.json` | `4a6e5e774b312dfdbfc38c05c0497526a495c4d403992e22d15749b0813683ef` |
| `results/evaluation/orchestration/48909083220_reused_tests_multiling_prov.json` | `9b457234a725c4c6528d092523829b2ab6a64577cb8af039f1ec6511e687f4b6` |
| `results/evaluation/orchestration/48909083220_fast_mvp_pytest_shim.json` | `92446c0d3d730a325d331c5533e046b5e3975bf765270ab579b58166540a66ac` |
| `results/evaluation/orchestration/48909083220_multiling_prov_pytest_shim.json` | `a0b50ce9d3f3b668c1a1bb6bb39f0da7c5a875170c2de84596aaf6d01c1cf8c4` |
| `evaluation/OPERATIONAL_RESUME_48909083220_FREEZE_V1.json` | `ea91c9b0e24f5feb014aab20480c00e6fdd7f1f12d2b23a02ad7db7001de54b1` |
| `tests/evaluation/test_operational_resume_48909083220.py` | `ccb8590c73686de3bd8233f3d67a714aa6fe087ab2107d2e3491cc414f9c8e0c` |
| `results/evaluation/bypass_clause_correction/40113448025.json` | `6dd962eaf472dae1144f6a763bbee01e0fba88057ffdd028ebd2eefd9e3de086` |
| `results/product/offline_slice/20261024T142517Z/rent-default.bundle.json` | `6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9` |

Claim ceiling: operational verification only. No new quality measurement, no bar movement, no serve verdict, no packet admission, no human-gate or jurist-utility claim.
