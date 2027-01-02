# Operational resume of run 53239032157 — run 53243919324 (direction v68)

Status: **AUDIT_READY_PENDING_INDEPENDENT_AUDIT**. No independent audit verdict exists for
run 53239032157, for any of its four predecessors in this chain, or for this run.

## 1. What was resumed

Persisted producer snapshot `6ae5398e` (`evaluation cycle 53239032157 repair 0`) on
`cycle/core/evaluation/53239032157/team`, checked out by the workflow's
`resume_from_run_id=53239032157` path as branch `operational-resume`. Nothing in that
snapshot was rewritten: every claim-bearing deliverable was re-hashed against its HEAD blob
this run and is byte-identical (§3).

Chain, all five runs:

| run | team | audit | verdict issued |
|---|---|---|---|
| 53235743682 | success | **failure** at step 5 `Independent audit`, 58.0 s | none |
| 53237355821 (resume of 53235743682) | success | **failure** at step 5 `Independent audit`, 54.0 s | none |
| 53238252598 (resume of 53237355821) | **failure** at step 9 `Enforce lane write scope` (exit 3) | skipped (zero steps) | none |
| 53239032157 (resume of 53238252598) | **failure** at step 6 `Run lane cycle` (exit 78) | skipped (gated on `needs.team.result == success`) | none |
| 53243919324 (resume of 53239032157) | this run | pending | pending |

## 2. Diagnosis of the orchestration/validation failure of run 53239032157

**Class: `ORCHESTRATION_WORK_QUANTUM_EXPIRED_RC_78`** — a control-plane timeout, not a
product, evidence, write-scope or model-health defect.

Evidence, quoted verbatim from the public GitHub Actions run HTML (job `164869753713`,
anchor `…/job/164869753713#step:6:5132`, retrieved 2027-01-02T03:53:10Z; the unauthenticated
REST quota for this runner IP was exhausted, and job **logs** require a token and were **not**
read, so no log line is quoted):

- `Process completed with exit code 78.`
- `Agent quantum ended cleanly; workflow must snapshot and resume rather than hang.`
- `LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2561`

Mechanism (inference from `origin/main:.github/scripts/run-ox-with-retry.sh` and
`origin/main:.github/workflows/core-lane.yml`, both read this run): the wrapper enforces
`WORK_QUANTUM_SECONDS=2700` around the agent, kills the process group on expiry and returns
78, which fails the `Run lane cycle` step and therefore the whole `team` job. Consequences,
all read from the workflow file rather than from logs:

- step 7 `Validate active MVP producer state` and step 9 `Enforce lane write scope` were
  **skipped** (default `success()` gate) — so this run is *not* a write-scope failure, unlike
  its predecessor 53238252598;
- step 10 `Persist team snapshot` is `if: always()` and still committed and force-pushed
  `6ae5398e` — this is exactly why durable work survived and could be resumed;
- the `audit` job is `needs: team` / `if: needs.team.result == 'success'` → **skipped**, so no
  gate file and no `cycle/core/evaluation/53239032157/audit` ref exist; `integrate` was skipped
  with it. That is why the chain now carries five runs and zero verdicts.

`.github/**` is control-plane scope: the 2700 s quantum and the `always()` persist guard are
**recorded, never edited**.

Machine record: `results/evaluation/operational_resume_53243919324/orchestration_diagnosis_53239032157.json`.

## 3. Deliverable verification (nothing was rewritten)

Re-hashed this run, worktree vs `HEAD` blob — **all identical**:

| file | sha256 |
|---|---|
| `results/evaluation/minimal_ca_falsify_benchmark/53238252598.json` | `485b4ac2…` |
| `…/53238252598_engine_mapping_free_recall_falsifier.json` | `9c71186f…` |
| `reports/evaluation/RETRIEVAL_CA_BENCHMARK_53238252598.md` | `c8f593c2…` |
| `results/evaluation/bypass_clause_correction/53235743682.json` | `3b1a6c0d…` |
| `reports/evaluation/V68_BYPASS_CLAUSE_CORRECTION_CONFIRMATION_53235743682.md` | `e14ecb2e…` |

Frozen pins re-hashed **this run**, all matching their accepted digests:
`RULES_LABEL.json` `4457e971…`, `RULES_GEOMETRY.json` `a7452748…`,
`VERDICT_CONTRACT.json` `b9cdb894…`, `counter_evidence_quality_benchmark.py` `aac86527…`,
`mapping_free_recall_falsifier.py` `58a2e77a…`, correction hypothesis `54056440…`,
correction freeze record `6b8f6c88…`, and the packet-of-record bundle
`rent-default.bundle.json` on the product mount `6eee1149…`.

Standing measurement of record is unchanged and was **not** re-issued:
`PRODUCT_FALSIFIED` on packet-of-record `39319405429` (3 questions, 18 gates, 11 passed /
4 failed) from `53238252598`; the v68 item-(1) correction of record stays **DISCHARGED**
(report-only). The run-`53235743682` instrument record still reads
`CORRECTION_NOT_CONFIRMED` (CC6/CC7 failed on mount drift and the depth-1 mount not
containing `51d306c`; CC11's "head unchanged" expectation no longer holds) — that is its
committed verdict of record and is quoted as-is here, not repaired.

## 4. Ordered item (2): precondition re-measured, still NOT_YET_DISCRIMINATING

Executed the frozen instrument unchanged on the **current** accepted product mount
`a01720e9667f93c6fa98ead98a271d1db8e5c744`:

```
PYTHONPATH=$PWD:/tmp/lex_accepted/product python3 -m evaluation.v68_item2_precondition_gate_v3 \
  --out results/evaluation/v68_item2_precondition_gate/53243919324.json     # exit 2
```

- **P1** rejection/incumbent leg landed = **true** (leg markers present in the mounted
  `product/query/counter_evidence_span.py`, incl. the `incumbent_sweep` leg);
- **P2** full flagship family regenerated = **false** — multiset relation over the frozen
  15-member family: `server/served` frozen **4** vs post-repair **3** (deficit 1); offline
  roles are all satisfied (`rent-default` 11→21, and 0-required roles 9/9/10);
- **P3** packet-of-record `39319405429` non-vacuous = **false** — **0** scored candidates.

The gate itself returns `INTEGRITY_FAILURE` (exit 2) because control
`C1b_hypothesis_currency_at_freeze` no longer holds against the advanced mount. That is
reported **as-is, never as a verdict** (exit 2 is "never a verdict" by the instrument's own
contract). Decision rule outcome: **NOT_YET_DISCRIMINATING** → **no item-(2) re-measure was
executed**, no synthetic stand-in was built, and the standing falsification was not re-run.

## 5. Reuse of the committed multilingual/provenance tests

`evaluation/run_reused_multiling_prov_tests_53243919324.py` (the accepted 53239032157
runner with only the run id changed) executes the committed suites unchanged under
`evaluation.no_pytest_runner` — **pytest is absent in this image**, so counts are an UPPER
BOUND and `UNSUPPORTED` is counted NOT-RUN, never passed.

Totals: **107 passed / 4 failed / 0 skipped / 6 unsupported** — identical to run 53239032157.
The four failing files are the same four: `test_mount_provenance_gate.py`,
`test_multilingual_counter_probe_validity.py`, `test_v68_item2_precondition_gate.py`,
`test_v68_item2_precondition_gate_50370939399.py` (the last is the previously disclosed
mount-pin drift). `regressions_introduced_by_this_run: []`.

The F-3B disclosure clobber was handled by the runner: `test_local_reexec.json` restored to
its committed bytes `07dff416…` before/after, and the re-execution re-homed under this run
id (`results/evaluation/disclosure_provenance_crosscheck/53243919324_local_reexec.json`).

### 5A. Self-inflicted clone-state incident — detected, repaired, negative result preserved

The end-of-cycle lane suite (5 committed state/contract files, same set as run 53239032157)
first reported **38 passed / 3 failed**, i.e. **one failure more** than the accepted 40/2
baseline. The delta was investigated rather than narrated:

- **Cause:** `git fetch --depth=1 origin lab/evaluation:refs/remotes/origin/lab/evaluation`,
  executed *by this run* to read the accepted-base ref (it was absent from the clone), marked
  the repository **shallow** (`.git/shallow` created 04:04Z, boundaries `59748fc2` /
  `a01720e9` / `ad2568e6`), truncating visible history to 6 commits.
- **Why those two tests failed:** `test_freeze_first_ordering_on_the_historical_claim_bearing_record`
  and `test_state_freeze_commit_is_where_the_hypothesis_landed` locate the add-commit with
  `git log --diff-filter=A`, which under a shallow clone returns the shallow boundary instead
  of the true historical commit (`c9d97b50` / `b1015e7b`).
- **Repair:** `git fetch --unshallow origin` (82 s, rc 0); `is-shallow-repository=false`,
  2041 commits visible afterwards. Re-run of the identical suite: **40 passed / 2 failed /
  12 unsupported / 1 skipped** — the same counts and the same two pre-existing failures
  (`test_root_and_lane_state_carry_the_same_run_identity`,
  `test_state_file_no_longer_claims_an_owner_decision_is_required`) as run 53239032157, with
  `test_minimal_retrieval_ca_benchmark.py` back to **21/0**.
- **Negative result preserved:** the failing record is kept at
  `results/evaluation/orchestration/53243919324_final_lane_suite_pre_unshallow.json`
  (38/3/12/1), not overwritten; it is evidence of the incident, not of a product or state
  defect. `.git/shallow` state is a local clone condition and is not committed.

### 5B. Reproduction check of the standing falsification (isolated, no new claim)

The committed minimal retrieval/counter-authority benchmark was re-executed **into
`/tmp/opencode`** (outside the repository) with `--run-id 53243919324`:

```
PYTHONPATH=$PWD:/tmp/lex_accepted/product python3 -m evaluation.minimal_ca_falsify_benchmark \
  --run-id 53243919324 --product-mount /tmp/lex_accepted/product \
  --out-dir /tmp/opencode/replay53243919324 --report-dir /tmp/opencode/replay53243919324
```

Result: **reproduced** — every wrapper field compared is equal to the committed record
(`verdict=PRODUCT_FALSIFIED`, `exit_code=1`, `falsification_proven=true`, `run_valid=true`,
`input_drift=[]`, 3 questions, 18 gates, 11 passed / 4 failed, the same four failed gates),
and the engine record is identical except `numeric_environment.platform`
(`azure-7.0.0-1024` at freeze vs `aws-7.0.0-1021` now — runner host kernel string,
environment, not claim content). **No claim-bearing artifact was written into the lane
namespace and no verdict is re-issued**: this is a reproduction of the *existing* claim of
run 53238252598 on the current mount. Record:
`results/evaluation/operational_resume_53243919324/replay_reproduction_53243919324.json`.

## 6. Product acceptance currency — UNVERIFIED, disclosed

The mount tip `a01720e9` is `product cycle 53236763303: live fixture end-to-end slice
evidence (query -> answer -> counter -> map)`. Observed this run:
`refs/heads/lab/product` and `refs/heads/cycle/core/product/53236763303/team` both resolve to
`a01720e9`; **no** `cycle/core/product/53236763303/audit` ref exists on the remote and **no**
`results/audit/product/CYCLE_53236763303_GATE.json` is present on the mount. The mount is
fetched `depth=1` and the REST API was rate-limited, so this run could not confirm an
`accept product cycle 53236763303` commit either.

Per factory-wide requirement 4, **no acceptance claim is made** about run 53236763303; both
halves were not read. The item-(2) decision does not depend on it: P2 and P3 are false on
this mount regardless.

## 7. What this run deliberately does NOT do

- Does not edit `.github/**`; the rc-78 quantum class is diagnosed and recorded only.
- Does not adopt, re-issue or imply any audit verdict; a producer-authored gate is never an
  audit verdict (standing rule from run 40182692670).
- Re-runs no claim-bearing benchmark: no `PRODUCT_FALSIFIED` re-issuance, no item-(2)
  re-measure, no D2 profile, no obsolete universal-174k benchmark, no network call on any
  claim-bearing path (the only network reads this run were the public run HTML and
  `git ls-remote`).
- Edits no frozen bar, rubric, threshold, predicate, gate or verdict contract; both
  `RULES_*` digests re-hash unchanged.
- Issues no serve verdict and raises no owner decision:
  `packet_admitted=false`, `machine_gate_ready=false`, `human_gate_ready=false`,
  `ready_for_owner_session=false`, `owner_decision_required=false`. Both DO-NOT-SERVE
  orders stand.
- Leaves `accepted_run_id`, `github_run` and `proposed_run_id` untouched — they may only
  advance on an independently accepted run; the omission is disclosed, not silent.

## 8. Final gates, run at the end of this cycle

| gate | result |
|---|---|
| `Validate active MVP producer state` (workflow step 7) | **PASS** — `direction_version=68`, `cycle_status=COMPLETE` |
| `Enforce lane write scope` (workflow step 9 predicate) | **SCOPE_CLEAN** — 17 changed paths, all in `evaluation/*`, `results/evaluation/*`, `reports/evaluation/*`, `state/evaluation.json`; **zero** `reports/audit/*` or `results/audit/*` writes; both auditor-namespace dirs byte-identical to accepted base `ad2568e6` (`origin/lab/evaluation`) |
| `evaluation.state_integrity_gate` | **ALL_CHECKS_PASS** (11/11; `evidence_refs_n` 488 == `len(evidence_refs)` 488, every ref an existing file) |
| `evaluation.nested_evidence_refs_guard` | top-level **0 unresolved of 486**; verdict `UNRESOLVED_REFS_PRESENT` from exactly **one annotated nested substring false positive** — token `state/report` extracted from the pre-existing, untouched prose `$.validation_50370939399.claim_ceiling` ("state/report consistency validation only…"), present since run 50370939399, **not caused by this run and not silenced by editing history** |
| end-of-cycle lane suite (5 committed state/contract files) | **40 passed / 2 failed / 12 unsupported / 1 skipped** — the same two pre-existing stale-pin failures as run 53239032157 (`test_root_and_lane_state_carry_the_same_run_identity`, `test_state_file_no_longer_claims_an_owner_decision_is_required`), disclosed, not edited |

## 9. Recommendation

`CONTINUE` at direction v68 with `continue_recommended=false` for this same question:
item (1) is discharged, item (2) stays non-discriminating (P2 server/served 3<4, P3 packet
counter-vacuous), and the remaining non-product-dependent work in this lane is operational
verification of this same class, which should be recorded as operational rather than as
evidence. The chain's binding gap is now an **audit verdict**: five consecutive runs have
produced durable work and zero independent gates, three of them for orchestration reasons
(2× fast `Independent audit` failures, 1× rc-78 quantum) outside this lane's control.

Machine records:
`results/evaluation/operational_resume_53243919324/{orchestration_diagnosis_53239032157,deliverable_verification_53243919324,replay_reproduction_53243919324,state_update_53243919324,write_scope_check,53243919324_nested_evidence_refs}.json`,
`results/evaluation/v68_item2_precondition_gate/53243919324.json`,
`results/evaluation/orchestration/53243919324_{reused_tests_multiling_prov,multiling_prov_pytest_shim,fast_mvp_pytest_shim,state_integrity,final_lane_suite,final_lane_suite_pre_unshallow}.json`,
`results/evaluation/disclosure_provenance_crosscheck/53243919324_local_reexec.json`,
`evaluation/run_reused_multiling_prov_tests_53243919324.py`, `state/evaluation.json`
(`operational_resume_53243919324`).
