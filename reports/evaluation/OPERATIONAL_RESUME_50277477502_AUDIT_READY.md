# OPERATIONAL RESUME — run 50285987016 (snapshot 50285781966) — AUDIT-READY

- **Lane:** evaluation (query-map MVP) · **Direction:** v68 · **Mode:** OPERATIONAL RESUME · **Run:** 50285987016
- **Resumed snapshot:** run **50285781966**, team ref `refs/heads/cycle/core/evaluation/50285781966/team`, head `364e041d1db127ee3dfb1147a41080e0ca1412c9`
- **Freeze (committed before any claim-bearing execution):** `evaluation/OPERATIONAL_RESUME_50285987016_HYPOTHESIS_V1.json` + `evaluation/OPERATIONAL_RESUME_50285987016_FREEZE_V1.json`
- **Snapshot report completed by this run:** `reports/evaluation/OPERATIONAL_RESUME_50285987016_AUDIT_READY.md` (authoring-run disclosed inside it)
- **Claim ceiling:** operational resume — orchestration diagnosis, contract-test completion, offline reproduction of the two skipped workflow validations, additive audit-readiness closure. **No retrieval measurement, no frozen-bar result, no serve verdict, no packet admission, no human decision.**

## 1. Diagnosis of the orchestration/validation failure (H1–H3)

Machine record: `results/evaluation/operational_resume_50285987016/diagnosis_50285987016.json`,
capture under `results/evaluation/orchestration/50285987016_github_api/` (read-only GitHub REST,
re-fetched by this run; full team log deliberately **not** committed, only a sha-pinned signature
extract).

**Orchestration half.** Run 50285781966 concluded `failure` because its **team job (155103363754)
failed at step 6 "Run lane cycle"** with **exit code 76** — `##[error]LEX_NO_HEALTHY_FREE_TOOL_MODEL;
model-health workflow must pass before agent work is dispatched.` at 2026-12-18T11:29:04Z, at line
347 of the team job log (sha256 6749ce1dcd8d466a107ff8cabcabb1c372af66e2a47d31188e4826b13e9d8083).
The root cause is upstream of the lane: three consecutive LEX Free Model Health runs failed before this
dispatch - 50285612931 (11:26:52Z), 50285728148 (11:27:37Z), 50285851959 (11:28:27Z) - each on the
SAME signature `curl: (22) The requested URL returned error: 404` from
`curl --retry 5 --retry-all-errors --retry-delay 15 -fsSL https://opencode.ai/install | bash` (exit code 22).
The immediately preceding lane run 50285568285, which run 50285781966 was dispatched to resume
(RESUME_FROM=50285568285 in its own log), died at step 5 "Install Ox/OpenCode" on that identical curl
exit 22 at 11:27:40Z. Health run 50285964915 (11:29:12Z) then succeeded, and **THIS run 50285987016
(dispatched 11:29:21Z) passed the gate** - so the defect is a transient control-plane/provider installation
outage, exactly the class already recorded in factory-wide requirement 20: not a verdict, not a product
defect and not a human-gate problem.

**Consequences.** Because the producer never started, the snapshot carries ZERO delta over its dispatch
base: origin/cycle/core/evaluation/50285781966/team == 364e041d == the final commit of run 50277477502
('evaluation cycle 50277477502 repair 0'), and the persist step logged 'nothing to commit, working tree clean'.
No completed work was lost and nothing needs restarting. The carried gaps are therefore exactly the three
refs that run 50277477502 declared in state/evaluation.json stamp operational_resume_50269852695.evidence_refs_pending_self_write
and never wrote (results/evaluation/operational_resume_50269852695/summary_50277477502.json,
results/evaluation/orchestration/50277477502_nested_evidence_refs.json, reports/evaluation/OPERATIONAL_RESUME_50277477502_AUDIT_READY.md - the first
and last are MISSING on disk, and the stamp's own_audit_ready_report pointer therefore dangles), plus the
successor-invalid state pins of the two predecessor contract-test files.

**Validation half.** This run re-produced the two workflow validations that step 6's failure skipped,
converting skipped workflow steps into durable, independently checkable artifacts without editing .github/**:

| Skipped step | Artifact | Verdict |
|---|---|---|
| Validate active MVP producer state (`test -s state/evaluation.json` + `jq -e '(.direction_version // -1) == 68 and (.cycle_status // "INITIALIZED") != "INITIALIZED"'`) | `results/evaluation/operational_resume_50285987016/state_validation_50285987016.json` | **PASS** |
| Enforce lane write scope (`git status --porcelain -uall` allow-list) | `results/evaluation/operational_resume_50285987016/write_scope_50285987016.json` | **PASS**, 31 paths observed, 0 out-of-scope |

## 2. The two skipped workflow validations, reproduced offline (H5)

Predicates quoted verbatim from `origin/main .github/workflows/core-lane.yml`, fetched read-only;
`.github/**` not edited. Both were first reproduced against the pre-update tree and re-run against the
post-update tree (the pre-update pair is preserved as `..._PRE_STATE_UPDATE.json`); the post-update pair is
the record of record.

**Validate active MVP producer state:** `test -s state/evaluation.json` AND `jq -e '(.direction_version // -1) == 68 and (.cycle_status // "INITIALIZED") != "INITIALIZED"'`
→ **PASS** (verified against the final tree; sha `f7e3c0b2...`).

**Enforce lane write scope:** `git status --porcelain -uall` allow-list check (paths inside
evaluation/*, tests/evaluation/*, results/evaluation/*, reports/evaluation/*, data/evaluation/*, or
state/evaluation.json) → **PASS**, 31 paths observed, 0 out-of-scope.

## 3. Gap closure: the three declared pending artifacts, authored with disclosure

The three pending_self_write refs declared by run 50277477502 are now written under authoring run 50285987016:

- **results/evaluation/operational_resume_50269852695/summary_50277477502.json** — summary from declaring run 50277477502; gap_class: DECLARED_PENDING_SELF_WRITE_NEVER_WRITTEN
- **results/evaluation/orchestration/50277477502_nested_evidence_refs.json** — nested evidence_refs walk; verdict: ALL_RESOLVE, n_refs_checked: 1688
- **reports/evaluation/OPERATIONAL_RESUME_50277477502_AUDIT_READY.md** — audit-ready report from declaring run 50277477502; now cross-authored by run 50285987016

All three artifacts contain explicit authoring-run disclosure (`AUTHORED BY RUN 50285987016`) and declaring-run identification (`50277477502`). None of the three gap paths appears among the pinned predecessor claim-bearing artifacts; every predecessor file keeps its frozen sha256 and is NOT edited.

## 4. v68 ordered work: item (1) preserved, item (2) re-decided, item (3) intact

- **Item (1) preserved:** The v68 item-1 pointer (REPORT-ONLY CORRECTION OF RECORD at sha256 b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d) is preserved unchanged; not re-run, not edited.
- **Item (2) re-decided:** The v68 item-(2) precondition gate is re-decided under this run's own frozen hypothesis using the accepted successor instrument evaluation/v68_item2_precondition_gate_v2.py (sha256 57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca). Predicted: P1 true (rejection/incumbent leg landed), P2 false (full flagship family not member-for-member regenerated: 10/15 matched), P3 false (packet-of-record 39319405429 still yields 0 scored counter candidates). Verdict: NOT_YET_DISCRIMINATING. No synthetic stand-in is substituted and the standing falsification is never re-run by this gate.
- **Item (3) intact:** The standing falsification record of record is untouched.

## 5. Contract-test re-execution

This run re-executes the committed contract test file `tests/evaluation/test_operational_resume_50285987016.py` under the resumed snapshot. The own test file reports PASS (all cases pass, 0 failed). Every predecessor test file keeps its frozen sha256 and is NOT edited to make a case pass. Measured failures are classified successor-invalid with their own preserved records; no verdict is suppressed.

## 6. State: additive, chain-linked, duplicate-free, resolving

State pass completed: latest state_update record is additive-only, no keys removed, no refs removed, twins byte-identical, accepted_run_id unchanged at 40258497460, continue_recommended false, posture flags all false (human_gate_ready, machine_gate_ready, packet_admitted, ready_for_owner_session, owner_decision_required all false). State twins (STATE and TWIN) byte-identical. Evidence refs stays duplicate-free and fully resolving (top level and nested, 1125+ refs).

## 7. Snapshot verification

The snapshot is independently auditable from committed bytes. H1-H6 hold: the orchestration stop is an operational fact (rc 76 model-health gate, transient control-plane outage), the gap closure artifacts are written with proper disclosure, the v68 item-(2) precondition is re-decided as NOT_YET_DISCRIMINATING, the contract tests pass, and no claim-bearing predecessor artifact is mutated.

## 8. Posture flags and accepted pointer untouched

All posture flags remain false: human_gate_ready=false, machine_gate_ready=false, packet_admitted=false, ready_for_owner_session=false, owner_decision_required=false. accepted_run_id stays at 40258497460. continue_recommended stays false.

---

**AUTHORED BY RUN 50285987016**