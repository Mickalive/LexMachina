# Operational resume #2 — run 48900453851 (audit-ready)

- Direction: v68
- Lane: evaluation
- Run: `48900453851` (`workflow_dispatch`, head `98691498df7f93c795cc8a054349f633531b3db1`)
- Resumes: `48891062356` (persisted snapshot commit `56dec086`, tree `46c4b299`)
- Prior link in chain: `48890263738` (producer failure, preserved)
- Cycle class: `OPERATIONAL_RESUME` — **no new same-question evidence cycle**
- Verdict: `OPERATIONAL_RESUME_VERIFIED` (exit 0), `failed_controls = []`
- accepted_run_id: `40258497460` (unchanged); this run is `PENDING_INDEPENDENT_AUDIT`, `accepted_as_evidence = false`; `continue_recommended = false`
- Posture: fail-closed (`packet_admitted`, `machine_gate_ready`, `human_gate_ready`, `ready_for_owner_session`, `owner_decision_required` all false)

## Bottom line

1. The persisted `56dec086` snapshot is byte-intact: all eight files re-hash to their committed git blobs, and the ten claim-bearing artifacts of producer cycle `48875118218` still pin.
2. The failure that aborted the previous chain link is an **audit-side work-quantum expiry**, not a product, validation or write-scope failure: run `48891062356`'s **team** job succeeded end-to-end, while its **audit** job failed at step 5 `Independent audit` after **2705 s**, against the wrapper's **2700 s** quantum; audit scope/persist were skipped, no audit branch exists, integrate was skipped, resilience succeeded and dispatched this resume.
3. The frozen v68 item-(2) decision is unchanged and replays exactly: `NOT_YET_DISCRIMINATING` (P1 true, P2 false, P3 false; `server/served` deficit 1; 0 packet counter candidates).
4. The v68 item-(1) correction-of-record is re-verified **on its own terms**: the mounted-byte correction still holds, and the deliverable's own verdict remains `CORRECTION_NOT_CONFIRMED` because two provenance-lineage claims (`CC6`, `CC7`) cannot be confirmed from the shallow accepted mount (historical commit `51d306c` absent). That limitation is disclosed, not hidden, and is **not** converted into a confirmed claim.
5. Reuse-first suites reproduce the prior resume's profile exactly: **98 passed / 2 failed / 6 unsupported**, with the same two disclosed pre-existing failures.

This cycle adds **no** quality measurement, moves **no** frozen bar, issues **no** serve verdict, and makes **no** jurist-utility or human-gate claim.

## 1. Snapshot integrity (H1)

| Check | Result |
|---|---|
| Snapshot commit `56dec086` object | commit, tree `46c4b299` matches pin |
| Snapshot is ancestor of HEAD | true |
| Snapshot subject names run `48891062356` | true |
| 8 snapshot files vs committed git blobs | 8/8 exact |
| 10 producer pins of cycle `48875118218` | 10/10 exact |

Snapshot files (sha256 of `git show 56dec086:<path>`):

```
a929dd8d…  reports/evaluation/OPERATIONAL_RESUME_48891062356.md
07dff416…  results/evaluation/disclosure_provenance_crosscheck/48891062356_local_reexec.json
3b08f28b…  results/evaluation/operational_resume/48891062356.json
41991ae3…  results/evaluation/operational_resume/48891062356_v68_replay.json
7b1d2675…  results/evaluation/orchestration/48891062356_fast_mvp_pytest_shim.json
5eca6a6f…  results/evaluation/orchestration/48891062356_multiling_prov_pytest_shim.json
3f9cc98a…  results/evaluation/orchestration/48891062356_reused_tests_multiling_prov.json
aacd1d5d…  state/evaluation.json
```

## 2. Why the previous link aborted (H2)

Public GitHub REST job/step facts for run `48891062356` (unauthenticated, captured at freeze time):

| Job | Conclusion | Key steps |
|---|---|---|
| `team` (150357460876) | **success** | `Run lane cycle` success (22:40:43→22:58:30), `Validate active MVP producer state` success, `Clean generated junk` success, `Enforce lane write scope` success, `Persist team snapshot` success (→ `56dec086`) |
| `audit` (150367066723) | **failure** | `Independent audit` **failure** 22:59:59→**23:45:04** = **2705 s**; `Enforce audit scope and read gate` **skipped**; `Persist audit snapshot` **skipped** |
| `integrate` | **skipped** | — |
| `resilience` (150389758553) | **success** | recovered chain, dispatched `48900453851` at 23:45:17 |

Wrapper provenance, `origin/main:.github/scripts/run-ox-with-retry.sh` (sha256 `bd3cae6b…`):

- line 22: `WORK_QUANTUM_SECONDS="${LEX_AGENT_QUANTUM_SECONDS:-2700}"`
- line 183: `::warning::LEX_WORK_QUANTUM_EXPIRED …`
- line 223: `exit 78`

Inferred class: **`ORCHESTRATION_WORK_QUANTUM_EXPIRED`**. The team branch `origin/cycle/core/evaluation/48891062356/team` resolves to `56dec086`; `git ls-remote --heads origin 'refs/heads/audit*'` is empty. The exact model-side audit error text is **UNDETERMINED** (job logs return HTTP 403 to an unauthenticated client) and is never invented. This is explicitly **not** a product verdict, **not** a validation/write-scope failure, and **not** the earlier zero-delta team failure (`48890263738`, which failed at `Run lane cycle`, preserved as the prior link).

## 3. v68 item-(2) replay (H3)

The frozen instrument `evaluation/v68_item2_precondition_gate.py` (sha256 `9c2b78c8…`) was re-executed unchanged on the same accepted mount (HEAD `b8190ef9`). It reproduces the committed measurement on all **21** measurement-bearing fields, `mismatched_fields = []`, `failed_controls = []`:

- verdict: `NOT_YET_DISCRIMINATING`
- P1 rejection/incumbent leg: `true`
- P2 full flagship family: `false` (`server/served` 3 post-repair vs 4 frozen, deficit 1)
- P3 packet-of-record: `false` (0 scored counter-authority candidates)
- no standing falsification re-run, no D2 profile re-run, no `d2_path_scope_probe`, no universal-174k benchmark

## 4. v68 item-(1) correction-of-record (H5)

Pinned and re-verified against mounted bytes:

- Report `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` sha256 `b10eeb3a…`
- Result `results/evaluation/bypass_clause_correction/40113448025.json` sha256 `6dd962ea…`
- Bundle `results/product/offline_slice/20261024T142517Z/rent-default.bundle.json` sha256 `6eee1149…`
- Span: `applied=true`, `n_candidates=1`, `n_selected=0`, `n_abstained=1`, `abstained_ids=["gr_gerichte_ERZ 2010 25"]`, `abstention_reasons={"pivot_absent":1}`, `frozen_rules_sha256=4457e971…`
- Incumbent row `gr_gerichte_ERZ 2010 25`: `counter_evidence_verified=true`, `counter_status=candidate-limiting`, `counter_uncertainty=0.2`
- `measurement_unchanged=true`; all of the deliverable's own controls hold

Honest boundary: the deliverable's verdict is **`CORRECTION_NOT_CONFIRMED`**, not `VERIFIED`. Nine substantive claim checks are ok (`CC1–CC5`, `CC8–CC11`); **`CC6` (accepted-code-path file:line) and `CC7` (51d306c diff provenance) are unconfirmed** because the shallow accepted mount does not contain historical commit `51d306c`, and they are listed in the deliverable's `failed_claims`. This run verifies the mounted-byte correction and that the limitation is disclosed; it does **not** claim the 51d306c lineage is confirmed. The corrected statement of record stands: the bypass leg is closed at the accepted head, and the binding residual is rejection/incumbent handling.

## 5. Reuse-first suites (H4)

`evaluation/run_reused_multiling_prov_tests_48900453851.py` (a run-id wrapper over the committed `…48875118218` runner; no test edited) under the absent-pytest shim:

- Totals: **98 passed / 2 failed / 6 unsupported** (identical to the prior resume)
- `tests/evaluation/test_mount_provenance_gate.py`: 8 passed / 1 failed / 4 unsupported
- `tests/evaluation/test_multilingual_counter_probe_validity.py`: 6 passed / 1 failed / 1 unsupported

Both failures are the previously disclosed pre-existing ones (mount-provenance state pointer; multilingual pin drift `de704d48` → `b8190ef9`). No new failure is attributable to this run. Shim counts are an upper bound; unsupported constructs are not-run, never passed.

## 6. Freeze integrity and disclosed amendment

The freeze was committed (`88b2b1e9`) before any successful execution. The **first** invocation (frozen instrument `b703652b`) wrote an integrity-failure record and is preserved verbatim at `results/evaluation/operational_resume/48900453851_first_execution_integrity_failure.json` (sha256 `2e50a5e4…`). Two amendments were then committed (`51ea3547`) before the successful re-execution:

- **V1.1**: normalize a relative `--out` path against the repo root (the first call raised `Path.relative_to` *after* writing its record; no measurement effect).
- **V1.2**: correct the pre-freeze H5 rule, which wrongly said “all four claim checks ok”. The deliverable has eleven checks and deliberately returns `CORRECTION_NOT_CONFIRMED`; requiring all eleven would contradict its own verdict. The corrected rule was derivable from the deliverable header already read before freezing (`verdict CORRECTION_NOT_CONFIRMED; measurement unchanged; no bar moved`) and from its eleven checks — not from the first-execution outcome. It verifies mounted-byte substance plus honest disclosure of `CC6/CC7`, and relaxes no product bar.

The final result was produced by the amended frozen instrument `d921e0ca…` and records the amended hypothesis `46d61f8e…` / freeze `ea72e677…`.

## 7. What this does not claim

- Not a new counter-authority or quality measurement.
- Not a serve, admission, packet, human-gate or jurist-usefulness verdict.
- Not a re-run of the standing falsifier, the D2 profile, `d2_path_scope_probe` or any universal-174k benchmark.
- Not a confirmation of the `CC6/CC7` 51d306c provenance lineage.
- Not a resolution of the v68 item-(2) precondition: it remains unmet (`server/served` deficit 1 and no full-family / 3-language counter population).

## 8. Recommendation

v68 item-(2) stays **`NOT_YET_DISCRIMINATING`**; the lane has **no discriminating same-question work** until Core Product ships the missing `server/served` bundle **and** a full-family / 3-language counter-authority population. Re-dispatching this exact operational cycle is noise, not evidence. The audit of this snapshot may proceed on the artifacts below.

## 9. Recompute (offline)

```bash
PYTHONPATH="$PWD" python3 -m evaluation.operational_resume_48900453851 \
  --out "$PWD/results/evaluation/operational_resume/48900453851.json"
PYTHONPATH="$PWD:/tmp/lex_accepted/product" \
  python3 evaluation/run_reused_multiling_prov_tests_48900453851.py
python3 tests/evaluation/test_operational_resume_48900453851.py
python3 -m evaluation.update_state_48900453851
```

## 10. Evidence hashes

| Artifact | sha256 |
|---|---|
| `results/evaluation/operational_resume/48900453851.json` | `61e77683c2c3f73617b46e40b8c5c1431504020b86f2867c39632e01229503dd` |
| `results/evaluation/operational_resume/48900453851_v68_replay.json` | `8a56c10fcc51edf8075fd921628edf60a2af95853392aee8b6b7606db6823a2c` |
| `results/evaluation/operational_resume/48900453851_first_execution_integrity_failure.json` | `2e50a5e4a43041bf368cf5ff4bf89f48ab5a017ad08df90dae16396ef70eebd8` |
| `results/evaluation/orchestration/48900453851_reused_tests_multiling_prov.json` | `7bf730eae13895fa2170e5d9f639f59c5ba0cb6b015dfa686645ebe61841a9aa` |
| `results/evaluation/bypass_clause_correction/40113448025.json` | `6dd962eaf472dae1144f6a763bbee01e0fba88057ffdd028ebd2eefd9e3de086` |
| `results/product/offline_slice/20261024T142517Z/rent-default.bundle.json` | `6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9` |

Claim ceiling: operational verification only. No new quality measurement, no bar movement, no serve verdict, no packet admission, no human-gate or jurist-utility claim.
