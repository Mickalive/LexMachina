# OPERATIONAL RESUME of run 51893327853 — audit-ready snapshot (run 51894140315)

**Lane:** evaluation · **Factory direction:** v68 · **GitHub run:** 51894140315
**Resumed producer snapshot:** `cycle/core/evaluation/51893327853/team` = `9fcd18b6`
**Resumed run:** 51893327853 (team succeeded; audit failed at Independent audit) · **Accepted base:** `ad2568e6`
**Audit status:** `PENDING_INDEPENDENT_AUDIT`, `accepted_as_evidence=false`

## 1. Verdict

`OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY` — 30/30 checks
(`results/evaluation/operational_resume/51894140315.json`). The persisted producer
snapshot of run 51893327853 is **complete and audit-ready**; no work was restarted, no
measurement was re-derived, nothing frozen was touched, and no serve verdict was issued.

Run 51893327853 resumed the prior audit-ready snapshot `c1c3cce2` (run 51891621989) and
committed `9fcd18b6` ("evaluation cycle 51893327853 repair 0") with exactly one new
in-scope file, `results/evaluation/bypass_clause_correction/test_verify_bypass/test_verify_bypass.json`.
Its team job SUCCEEDED; its audit job failed at `Independent audit`. This run
(51894140315) was dispatched as the operational resume from that snapshot.

## 2. Diagnosis (confirmed from committed platform log bytes)

Platform evidence committed under `results/evaluation/orchestration/51894140315_*`:

| Fact | Evidence |
| --- | --- |
| team job SUCCEEDED, every step success: `Run lane cycle`, `Validate active MVP producer state`, `Clean generated junk`, `Enforce lane write scope`, `Persist team snapshot` | `51894140315_jobs_51893327853.json` |
| team snapshot ref exists: `9fcd18b6` `refs/heads/cycle/core/evaluation/51893327853/team` | `git ls-remote` (recorded in resume JSON) |
| audit job FAILED only at step 5 `Independent audit` | `51894140315_jobs_51893327853.json` |
| model pool: `requested=opencode/x-preview-f-free selected=opencode/deepseek-v4.1-flash-free index=3` | `51894140315_audit_step_raw_51893327853.json` (log sha256 `a78f9140…`) |
| agent error: `Error: Free usage limit reached. Connect a provider or subscribe to OpenCode Go to keep going, or switch models.` → `OpenCode failed without transient/auth signature (rc=1)` → `##[error]Process completed with exit code 1` | same raw step log, verbatim matching lines |
| `Enforce audit scope and read gate` and `Persist audit snapshot` SKIPPED; integrate SKIPPED | `51894140315_jobs_51893327853.json` |
| no `results/audit/evaluation/CYCLE_51893327853_GATE.json`, no `reports/audit/evaluation/CYCLE_51893327853.md`, no `/audit` ref | filesystem + `git ls-remote` |
| resilience: `Core finalizer: team=success audit=failure integrate=skipped`; `Operational recovery dispatched from snapshot cycle/core/evaluation/51893327853/team` | `51894140315_resilience_raw_51893327853.json` |
| origin/lab/evaluation unchanged at `ad2568e6` (no promotion) | `git ls-remote` |

**Failure class: `AUDIT_LEG_PROVIDER_FREE_USAGE_LIMIT_RC1_UNCLASSIFIED`.**
This is the same provider-quota audit-leg rc-1 class first diagnosed by run 51881282084
on run 51879788899 and again by run 51889945393 on run 51886336530 (run 51891621989 could
not fetch 51889945393's logs and bounded its diagnosis to observables only; this cycle has
the log bytes for 51893327853). This is **not** a model-quality finding, **not** an
evidence failure, **not** a validation or write-scope failure (both producer guards
PASSED), not a frozen-bar problem, and not a human-gate decision. No producer work was
discarded.

## 3. Snapshot completeness and non-canonical artifact disclosure

The resumed snapshot's only delta versus parent `c1c3cce2` is one in-scope file:

* `results/evaluation/bypass_clause_correction/test_verify_bypass/test_verify_bypass.json`
  (sha256 `f120cc13b344ecfe9478a5bf86861c8618d64c611d4345f8d8d3712d895f2671`,
  schema `lex-evaluation-bypass-clause-correction/1`, run_id `test_verify_bypass`).
  * Verdict `CORRECTION_NOT_CONFIRMED`, exit 1, **8/11** claims, **5/5** controls,
    failed claims `CC6_accepted_code_path_file_line`, `CC7_51d306c_diff_provenance`,
    `CC11_item2_gate_status`.
  * Measured against current product mount head `fe3e1030` (which has moved past the
    accepted head `8b5b08dd` pinned by the correction of record: the `51d306c` object is
    absent, code lines moved, family regenerated to `40247189361-rent-default`).
  * **Disclosed as NON-CANONICAL, mount-pinned, explanatory only.** It is not
    claim-bearing, not the correction of record, not an audit gate, and is preserved
    verbatim and never edited. `measurement_unchanged=true`, `falsifier_reexecuted=false`,
    `no_174k_benchmark_rerun=true`, `no_bar_movement=true`, `no_frozen_edit=true`,
    `serve_verdict_issued=false`, posture all false.
  * The canonical correction of record remains unchanged:
    `results/evaluation/v68_correction_of_record/51871290330.json` (`f57bbb11…`) and
    `reports/evaluation/CORRECTION_OF_RECORD_51871290330.md` (`f4bd0ef8…`).

Prior audit-ready deliverable verified intact: resume record
`results/evaluation/operational_resume/51891621989.json` (30/30,
`OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY`), report
`reports/evaluation/OPERATIONAL_RESUME_51889945393_AUDIT_READY.md` complete with claim
ceiling, prior integrity gate 11/11, lane suite 88/88, nested refs resolved, preflight
clean. Nothing substantive was left unfinished; this cycle verifies and discloses.

## 4. v68 lane deliverable — verified by re-hash, not re-derived

1. **Item (1) report-only correction of record — COMPLETE and unchanged.**
   result `f57bbb11…`, report `f4bd0ef8…`, verdict `CORRECTION_AND_RESUME_CONFIRMED`,
   `falsifier_reexecuted=false`. The `test_verify_bypass` artifact does not supersede it.
2. **Item (2) conditional re-measure — `NOT_YET_DISCRIMINATING`, NOT executed.**
   Gate `results/evaluation/v68_item2_precondition_gate/50370939399.json` re-hashes to
   `d44dd694…`; product mount head observed `fe3e1030` (unchanged). No re-measure, no
   synthetic stand-in, no falsifier/d2-probe/benchmark rerun.
3. **Item (3) standing falsification record — unchanged.**
   `results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json` re-hashes to
   `fd25345b…` (`SOUND_COUNTER_ROW_PRESENT`, packet-of-record `39319405429`). Not re-run.
4. **Item (4) three NON-BLOCKING required fixes — recoverable and quoted.**
   `/tmp/lex_accepted/product/results/audit/product/CYCLE_39965089504_GATE.json` present
   with 3 required fixes (all NON-BLOCKING) — reported only.
5. **Item (5) no re-derivation:** no frozen bar/rubric/threshold/verdict contract edited;
   no universal-174k benchmark rerun; no serve verdict issued; `continue_recommended=false`
   for this question stands until Product lands rejection/incumbent full-family
   regeneration or the director resolves the standing `PIVOT_WITHIN_MISSION` choice.

## 5. Validation / scope re-read

* **State predicate (workflow):** `direction_version==68` and `cycle_status!=INITIALIZED` — PASS.
* **Write scope:** live preflight `results/evaluation/orchestration/51894140315_preflight_live.json`
  and final preflight = `SCOPE_CLEAN`, `n_violations=0` (evaluation-owned paths only).
* **State integrity gate:** 11/11 `ALL_CHECKS_PASS` (prestate and post-update records).
* **Lane suite:** 88 passed / 0 failed / 1 disclosed skip.
* **Nested evidence refs guard:** `NESTED_REFS_RESOLVED`, 0 unresolved.

## 6. Preserved valid work and quarantine

* snapshot delta `c1c3cce2..9fcd18b6` = **1 path**, all in scope.
* full delta `ad2568e6..9fcd18b6` out-of-scope = exactly the previously quarantined
  producer-minted auditor-namespace pair — `results/audit/evaluation/CYCLE_51873947997_GATE.json`
  and `reports/audit/evaluation/CYCLE_51873947997.md` — preserved verbatim, never deleted,
  never cited as an audit gate, conferring no acceptance.
* `origin/lab/evaluation` still `ad2568e6` — nothing promoted.

## 7. Test-environment disclosure (reused)

Pytest absent in this image; the committed CI pytest-list probe
`results/evaluation/orchestration/51881282084_ci_pytest_list_probe.json` discloses 6
pre-existing failures on pristine snapshot (`ALL_FAILURES_PRE_EXISTING_ON_SNAPSHOT`).
Not fixed (out of scope for operational resume). Lane suite for this snapshot:
88 passed / 0 failed / 1 disclosed skip.

## 8. Control-plane hardening items (recorded, `.github/**` not edited)

1. Provider free-usage-limit string remains unmatched by AUTH_RE/NETWORK_RE, so an
   audit-leg quota death is classified as unclassified rc=1 with no rotation/retry
   (runs 51879788899, 51886336530, now 51893327853; on this occurrence the selected free
   slot was `opencode/deepseek-v4.1-flash-free`).
2. Platform logs were fetchable via the checkout credential token's run-level logs zip
   (`/actions/runs/<id>/logs`); job-level logs still answer 401/403. Recorded for
   control-plane awareness.
3. `LEX_REQUIRE_DELTA=1` on verification-only resumes can trigger the rc-67 zero-delta
   guard (carried forward).

## 9. Posture and claim ceiling (fail-closed)

`packet_admitted=false`, `machine_gate_ready=false`, `human_gate_ready=false`,
`ready_for_owner_session=false`, `owner_decision_required=false`. No serve verdict.
`accepted_run_id` stays **40258497460**; `direction_version` 68;
`continue_recommended=false` for this question stands. `audit_status =
PENDING_INDEPENDENT_AUDIT`, `accepted_as_evidence=false`.

> **Claim ceiling:** operational-resume diagnosis confirmed from committed platform log
> bytes (audit-leg provider free-usage-limit rc-1) plus snapshot completeness verification
> and disclosure of the non-canonical exploratory mount-pinned `test_verify_bypass`
> artifact. No product measurement, no bar movement, no serve verdict, no acceptance.
> This cycle is OPERATIONAL evidence, not claim-bearing measurement (direction v68
> item 5). The quarantined producer-minted audit pair from run 51873947997 confers
> nothing, and `test_verify_bypass.json` is non-canonical and never the correction of
> record.

**Artifacts:** `results/evaluation/operational_resume/51894140315.json`,
`reports/evaluation/OPERATIONAL_RESUME_51893327853_AUDIT_READY.md`,
`results/evaluation/orchestration/51894140315_audit_step_raw_51893327853.json`,
`results/evaluation/orchestration/51894140315_jobs_51893327853.json`,
`results/evaluation/orchestration/51894140315_resilience_raw_51893327853.json`,
`results/evaluation/orchestration/51894140315_run_51893327853.json`,
`results/evaluation/orchestration/51894140315_run_51894140315.json`,
`results/evaluation/orchestration/51894140315_preflight_live.json`,
`results/evaluation/state_integrity_gate/51894140315_prestate.json`,
`tests/evaluation/test_operational_resume_51894140315.py`,
`state/evaluation.json` (+ lane mirror, append-only).
Network: 5 read-only GitHub API calls for platform evidence (run records for 51893327853 and 51894140315, jobs for 51893327853, run-level logs archive twice — audit and resilience steps); no product/corpus network use.
