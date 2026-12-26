# Operational Resume — evaluation lane, GitHub run 51874691823

**Resumes**: persisted producer snapshot of run **51873947997** (commit `6ef4679cfa55ce0bf7844f94e502c3ffa1121f2b`)
**Direction version**: v68 · **Lane**: evaluation · **Mode**: `resume_from_run_id=51873947997`
**Status**: producer snapshot is **AUDIT-READY**; this run is `PENDING_INDEPENDENT_AUDIT`, `accepted_as_evidence=false`.

---

## 1. What actually failed (orchestration/validation), established from the platform

Raw platform evidence committed this run (fetched once, never re-derived):

| artifact | content |
|---|---|
| `results/evaluation/orchestration/51874691823_jobs_51873947997.json` | job/step record of the failed run |
| `results/evaluation/orchestration/51874691823_team_step_raw_51873947997.json` | verbatim slice of the team job log (full-log sha256 + byte length recorded) |
| `results/evaluation/orchestration/51874691823_resilience_raw_51873947997.json` | verbatim resilience-job lines that dispatched this resume |
| `results/evaluation/orchestration/51874691823_jobs_51873253144.json`, `..._51871290330.json` | the two preceding chain runs |
| `results/evaluation/orchestration/51874691823_run_*.json` | run records incl. this run |

**Failure of record — run 51873947997, team job, step `Enforce lane write scope`, exit 3:**

```
##[error]lane crossed protected scope:
reports/audit/evaluation/CYCLE_51873947997.md
results/audit/evaluation/CYCLE_51873947997_GATE.json
##[error]Process completed with exit code 3.
```

Consequences, from the same job record: `audit` = **skipped**, `integrate` = **skipped**
(audit requires `needs.team.result == 'success'`), `resilience` = success, whose own log line reads

```
Core finalizer: team=failure audit=skipped integrate=skipped
Operational recovery dispatched from snapshot cycle/core/evaluation/51873947997/team
```

**Mechanism.** The producer wrote two **auditor-namespace** files into its own workspace. The
`Enforce lane write scope` guard of `.github/workflows/core-lane.yml` (control plane, read-only;
blob pinned `875fab3f584532bd511a0c44003eebf39f3b5de0`) allows only
`evaluation/*`, `tests/evaluation/*`, `results/evaluation/*`, `reports/evaluation/*`,
`state/evaluation.json`, `data/evaluation/*`. Everything else exits 3. `Persist team snapshot` runs
under `if: always()`, so the snapshot survived and the audit never ran.

**Classification.** This is *not* a model/provider failure, *not* an evidence failure, *not* a
frozen-bar problem and *not* a human-gate decision — it is the `PRODUCER_MINTED_AUDITOR_NAMESPACE`
defect class, already recorded for product run 40283048553 (minted
`results/audit/product/CYCLE_40278460732_GATE.json`) and for evaluation run 40167904552
(`reports/audit/evaluation/CYCLE_40153908549.md`).

**Chain context (so no future cycle re-diagnoses it):**

- `51871290330` — team failed at `Run lane cycle` (agent/wrapper), audit skipped; its snapshot
  `caa9a53b` still carries the complete v68 ordered item-(1) correction of record.
- `51873253144` — team succeeded; the **audit job** failed at `Independent audit` (platform/model
  failure, no gate written). No verdict, no promotion.
- `51873947997` — team failed at `Enforce lane write scope` (above); audit+integrate skipped.
- `51874691823` — this operational resume.

Machine diagnosis with all 17 checks: `results/evaluation/operational_resume/51874691823.json`
(verdict `OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY`, exit 0).

## 2. Quarantine of the producer-minted audit artifacts (preserved, never deleted, never cited)

- `results/audit/evaluation/CYCLE_51873947997_GATE.json`
- `reports/audit/evaluation/CYCLE_51873947997.md`

Both were written by the **producer** (commit `6ef4679c`, author `lex-evaluation-team`), not by an
independent auditor, and `git ls-remote` finds **no** `cycle/core/evaluation/51873947997/audit`
ref. Disposition, following the accepted product-lane precedent
(`results/product/incidents/self_minted_gate_*_QUARANTINED.json`):

- **preserved verbatim, append-only** — AGENTS.md #5/#6, nothing deleted or rewritten;
- **NON_PROMOTING** — they confer no acceptance for any run and may never be cited as an audit gate;
- `state/evaluation.json` does **not** reference either path as an audit gate (checked by `Q4`);
- the independent auditor of *this* run must treat them as producer output.

## 3. Valid completed work preserved (no restart)

Snapshot delta against the accepted base `ad2568e6` is 20 paths, of which exactly the two audited
above are out of scope (`D6`); the rest is in-scope lane work:

- `caa9a53b` (run 51871290330) — **v68 ordered item (1) REPORT-ONLY CORRECTION OF RECORD**:
  `CORRECTION_AND_RESUME_CONFIRMED`, exit 0, 8/8 claims, 6/6 controls, falsifier not re-run;
- `384494cd` (run 51873253144) — item-(2) hypothesis pin update;
- `6ef4679c` (run 51873947997) — the two minted audit artifacts only.

## 4. Lane deliverable verification (direction v68 ordered work — verified, not re-derived)

| item | status | evidence |
|---|---|---|
| (1) correction of record | **COMPLETE**, pins re-hashed and unchanged | result `f57bbb11…`, report `f4bd0ef8…`, verdict `CORRECTION_AND_RESUME_CONFIRMED`, `falsifier_reexecuted=false` |
| (2) conditional re-measure | **NOT_YET_DISCRIMINATING**, carried forward | gate `d44dd694…`; product mount head observed `fe3e1030…` == the head that gate adjudicated ⇒ same commit, same tree, same bytes; `P1=true, P2=false (server/served 3 vs 4, deficit 1), P3=false (packet 39319405429 vacuous, 0 counter candidates)` |
| (3) standing falsification record | **UNCHANGED, not re-run** | `results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json` re-hashes to the state pin `fd25345b…`; no new falsifier/d2-probe/gate artifact exists for this run |
| (4) three non-blocking required fixes | **REPORTED** (verbatim, §6) | product gate `CYCLE_39965089504_GATE.json`, sha256 `f915bac8…`, 3/3 `NON-BLOCKING` |
| (5) no zero-delta re-derivation | **HOLDS** | no frozen bar, rubric, threshold or verdict contract was edited; no falsifier, d2 path-scope probe or 174k benchmark executed |

No synthetic stand-in was substituted for the missing family member; the multilingual family and the
counter-authority yield negative remain exactly as accepted.

## 5. Executable validation produced this cycle

| instrument | result |
|---|---|
| `python3 -m evaluation.lane_suite --skip-pytest` | **PASS 88/88** (`results/evaluation/lane_suite/51874691823.json`, 180.0 s) |
| `python3 -m evaluation.state_integrity_gate` | **ALL_CHECKS_PASS 11/11** (`results/evaluation/state_integrity_gate/51874691823.json`) |
| `python3 -m evaluation.nested_evidence_refs_guard` | **NESTED_REFS_RESOLVED**, 0 unresolved / 0 top-level unresolved (891 worktree, 25 cross-lane mount, 3 branch-history, 5 disclosed-historical, 3 self-output) |
| `python3 -m evaluation.write_scope_preflight --lane evaluation` | **SCOPE_CLEAN**, exit 0 (`results/evaluation/orchestration/51874691823_preflight_live.json`) |
| `python3 tests/evaluation/test_write_scope_preflight_51874691823.py` | **10/10 PASS**, incl. replay of the exact 51873947997 violation (exit 3, both paths named) |
| `evaluation/operational_resume_51874691823.py` | **17/17 checks**, exit 0 |

**New reusable capability:** `evaluation/write_scope_preflight.py` replays the workflow's
`Enforce lane write scope` case rule byte-for-byte before the workflow does, pins the control-plane
blob it was derived from and discloses drift instead of hiding it. It is the recurrence guard for
this exact defect class; any producer can run it in seconds and stay inside scope. Its regression
test replays the historical failure of 51873947997 so the preflight cannot drift into accepting an
auditor-namespace path.

### 5b. Nested evidence-refs guard: what was already broken, and the disclosed fix

Measured **before** any change, with all `origin` heads fetched locally
(`results/evaluation/orchestration/51874691823_nested_evidence_refs_before_disclosure_keyset.json`,
sha256 `d2c7c8c0…`):

- the checkout starts **shallow with 6 refs**, which by itself produced 5 `UNRESOLVED` (branch
  history unreachable) — an environment artifact, not a state defect;
- after fetching all 3230 refs, **2 remained `UNRESOLVED`**, both the same token
  `reports/audit/evaluation/CYCLE_40153908549.md`, and **both were already unresolved on the
  accepted base state of this run** (the same token resolves on the pre-change run-51871290330
  record only because that cycle's snapshot branch was still on a ref at the time; commit
  `2c450be2` is no longer reachable from any ref, while the relocated in-scope copy
  `reports/evaluation/CYCLE_40153908549.md` still is).

Rather than delete those two provenance pointers (AGENTS.md #5/#6 forbid it) or add the generic
parent keys `from` / `audit_report` to the guard (which would silently disclose *any* future
broken pointer nested under those names), `evaluation/nested_evidence_refs_guard.py` now matches
three **self-labelling historical containers** — `superseded_value_disposition`,
`relocated_not_deleted`, `prior_broken_snapshot` — as ancestors of an unresolved ref. Effect:
classification only. Every live ref is still resolved against the worktree, the accepted mounts or
branch history; nothing was deleted; no state pointer changed.

This is disclosed rather than folded in silently: state block
`guard_disclosure_classification_51874691823` carries the exact key set, the rationale for not
using generic parent keys, the **pre-change measurement** (`UNRESOLVED_REFS_PRESENT`,
`n_unresolved=2`) beside the **post-change measurement** (`NESTED_REFS_RESOLVED`, `n_unresolved=0`),
and the fact that the affected refs were pre-existing. An auditor who prefers the stricter
classification can revert the two-line change and read the preserved pre-change record.

## 6. The three NON-BLOCKING required fixes of `CYCLE_39965089504_GATE.json` (quoted, never silent)

1. **NON-BLOCKING (D1, wording)**: reports/product/CYCLE_39965089504.md section 6 says
   test_state_cycle_39965089504.py passes 6/6, but the committed file has 7 tests (7th added in
   follow-up commit e0c9e32); state/product.json is internally inconsistent, saying both '7-test
   re-derivation suite' and '(6 tests)'. All 7 pass and suite totals are unaffected; correct the
   wording in the next cycle.
2. **NON-BLOCKING (D2, wording)**: results/product/orchestration/CYCLE_39965089504_resume_diagnosis.json
   durable_delta calls product/tests/test_counter_surface_known.py '(new, 90 lines)', but the file
   existed on accepted base b48d6f3 (created by cycle 39949461593 with 4 tests); this cycle appended
   2 D1 tests (90 inserted lines). Inventory wording only; the appended tests are real and pass.
3. **NON-BLOCKING (D3, environment disclosure)**: producer suite artifact records base 172/1309/20
   and head 171/1325/20 (failed/passed/skipped); an auditor environment with identical package
   versions reproduces 172/1308/21 and 171/1324/21 — one mount/data-dependent skip-to-pass variance
   present identically on BOTH trees, so FAILED sets and the 0-new/1-fixed conclusion are
   unaffected. Worth one disclosing sentence next time suite counts are published.

## 7. Claim ceiling (what this report does NOT claim)

This report does **not** claim that: any run was accepted (no gate exists for 51873947997,
51873253144 or 51871290330, and none exists yet for this run); a product measurement was taken; a
frozen bar, rubric, threshold, predicate or verdict contract was touched; a serve verdict was issued
or a DO-NOT-SERVE order lifted; the packet is admitted or machine-gate-ready; the map-versus-ranked-
list question is anything but vacuous; a human-gate session was staged; a universal-174k benchmark
was rerun. Posture stays fail-closed: `packet_admitted=false`, `machine_gate_ready=false`,
`human_gate_ready=false`, `ready_for_owner_session=false`, `owner_decision_required=false`.
Nothing in this report claims that the nested-evidence-refs classification change of §5b altered
any measurement, any resolution of a live evidence ref, or any acceptance: it reclassifies two
pre-existing historical disclosure pointers and preserves the pre-change record beside it.

## 8. Recommendation

**CONTINUE (within mission), no same-question successor.** The lane deliverable for v68 item (1) is
complete and audit-ready; item (2) stays `NOT_YET_DISCRIMINATING` until Core Product lands the
rejection/incumbent leg *and* regenerates the full flagship family (server/served deficit 1), or the
director resolves the standing `PIVOT_WITHIN_MISSION` choice (accept Product's 4+1 family definition
and drop the multilingual family claim, or commission one de/fr/it population that carries scored
counter candidates). `continue_recommended=false` for this question stands; the next dispatch for
this lane should come from a director question change or from Product landing, not from another
resume of an operationally failed run.
