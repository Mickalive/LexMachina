# Audit-ready index — evaluation operational resume, run 46211343191

This is a **producer** audit-readiness dossier. It is not an audit gate and does not promote anything. The independent auditor's gate path remains `results/audit/evaluation/CYCLE_46211343191_GATE.json` with `UPPERCASE _GATE.json`, written by the audit job from its own checkout; no such file is authored here.

## What failed and what was preserved

Run **46211184448** (`Core evaluation dirV68 repair0`) failed at producer step 6 `Run lane cycle` with the quoted annotations `LEX_ZERO_DELTA_REPAIR` / `Process completed with exit code 67.` Steps 7 and 9 were skipped and the snapshot was force-pushed unchanged to `cycle/core/evaluation/46211184448/team` @ `ea98384e`. Audit and integrate were skipped; no verdict was issued. The failure class is `ORCHESTRATION_PRODUCER_ZERO_DELTA` (requirement 10), not a gate, validation, write-scope, provider, product or human-gate problem.

The snapshot was **not restarted**. Its accepted evidence, historical negative results and claim-bearing artifacts are byte-preserved; this run adds only new paths plus an additive state update.

## Claim-bearing artifacts (sha256)

| Artifact | sha256 |
|---|---|
| `evaluation/OPERATIONAL_RESUME_46211343191_HYPOTHESIS_V1.json` | `271dbb26f0a448b4261296bba835c3d063d179b1f3382df3c9da07e1afaad09b` |
| `evaluation/OPERATIONAL_RESUME_46211343191_FREEZE_V1.json` | `18a271beac04d85e2a4954efd914c9cbde900bccae422040c69939ec8d36f781` |
| `evaluation/operational_resume_46211343191.py` | `7afb58d7b7db94e8f4cc33b0cd909fe314c959cca98646aef010fdfd080f38d4` |
| `results/evaluation/operational_resume_46211343191/diagnosis_46211184448.json` | `64806bd1e444516a53870197de1ab6ecdb846740fafe4e0b706e5be1c0498fbe` |
| `results/evaluation/operational_resume_46211343191/run_46211343191.json` | `fdf7e5ceaa57fa0b464bebccd52d5ea772433d29f37a4b0e3ea8ee57b0c50cef` |
| `reports/evaluation/OPERATIONAL_RESUME_46211343191.md` | `904a7cf82d04bfdfd28c159b74234bc26d9551380fbc2ad61ad43c23217a67fc` |
| `tests/evaluation/test_operational_resume_46211343191.py` | `11f3a9ec220d88e99725f830a328d5fbbd0b069d9df1c1fed754c29e643092e7` |
| `state/evaluation.json` | `8eb935f90a8cf334ef8c43a6ddd1f624d0ed571f3223dce69e5d0a052905b837` |
| `evaluation/state/evaluation.json` | `8e8722fe04723f9812a46973de5d456043fa8879f5888872656269c42b89a9c1` |

Freeze ordering is reproducible from the commit times of the hypothesis, freeze record and run record (`git log --diff-filter=A`). The hypothesis digest in the freeze record matches the hypothesis file; every pinned frozen input re-hashed identically before and after execution.

## Executed result and claim ceiling

`python3 -m evaluation.operational_resume_46211343191 --run-id 46211343191` → exit 0, `SOUND_COUNTER_ROW_PRESENT`, 50/50 frozen population bundles byte-identical at product head `7be4480e`, 55 verified scored rows, D2/D3/D4 histogram 0/0/0, 0 false rejects across 40 downgrades, PATH_SCOPE_RESIDUAL cleared, `bstger_SK.2023.49` preserved, C1–C4 all hold. Both accepted BEFORE histograms are published report-only.

Ordered item (2) stays **NOT_YET_DISCRIMINATING** (named frozen family 14/15, multiplicity parity false; Product's role-level 4+1 claim is a different set). No packet-of-record scoring, no `d2_path_scope_probe` re-run, no standing-falsification re-run, no serve verdict, no bar/rubric/threshold edit and no 174k rerun.

## Verification checklist

| Check | Record | Result |
|---|---|---|
| State integrity gate before execution | `results/evaluation/operational_resume_46211343191/state_integrity_gate_before_46211343191.json` | ALL_CHECKS_PASS 11/11 |
| State integrity gate after additive update | `results/evaluation/operational_resume_46211343191/state_integrity_gate_after_46211343191.json` | ALL_CHECKS_PASS 11/11 |
| Targeted unittest (stdlib, 7 tests) | `results/evaluation/operational_resume_46211343191/targeted_tests_46211343191.json` | TARGETED_TESTS_PASS |
| Write-scope replay of `core-lane.yml:123-144` | `results/evaluation/operational_resume_46211343191/write_scope_46211343191.json` | SCOPE_CLEAN |
| Nested evidence refs (both state files) | `results/evaluation/operational_resume_46211343191/nested_refs_46211343191.json` | NESTED_REFS_RESOLVED, 0 unresolved |
| Snapshot/ref/product-head integrity | `results/evaluation/operational_resume_46211343191/snapshot_integrity_46211343191.json` | SNAPSHOT_PRESERVED |
| Additive state update with before/after counts | `results/evaluation/operational_resume_46211343191/state_update_46211343191.json` | 72→76 keys, 255→263 refs; no key/ref removed |

State accepted pointer advanced from 40258497460 to **40265377500** because both halves of requirement 4 were verified: `CYCLE_40265377500_GATE.json` = PASS in the snapshot tree and `ea98384e 'accept evaluation cycle 40265377500'` is `origin/lab/evaluation` HEAD. Run 40261335674 has neither a gate nor an accept commit and was not advanced to. The current run is recorded as `proposed_run_id` / `github_run` with `audit_status=PENDING_INDEPENDENT_AUDIT`; no accepted claim is made for it.

## Posture

`packet_admitted=false`, `machine_gate_ready=false`, `human_gate_ready=false`, `ready_for_owner_session=false`, `owner_decision_required=false`, `continue_recommended=false`. No owner session is staged. The only product-dependent next step is Core Product regenerating one more post-repair `server/served` bundle so the named 15-member family reaches 15/15; no new same-question evaluation cycle is justified before that.
