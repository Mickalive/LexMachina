# Operational Resume 50451397349 — Audit-Ready

- Lane: evaluation (direction v68)
- Produced by run: **50451957263** (operational resume, `operational-resume` branch)
- Resumed snapshot run: **50451397349** ("Core evaluation dirV68 repair0")
- Snapshot head (preserved, byte-identical to `origin/cycle/core/evaluation/50451397349/team`): `fbcb50973e0ed053097f969012f835a7f1a3b725`
- Snapshot parent (= persisted snapshot of run 50450623167): `01043c6fe6f9e5e2de5e24f1612bd09af5e4b751`
- Snapshot base (= last completed operational-resume battery of this chain, run 50448456158): `ad18aed3e26ce05ca8055cabec79c96517976fc2`
- Diagnosed runs: **50451397349** (primary) and **50450623167** (predecessor, different failure)
- Diagnosis verdicts: `TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE` (50451397349) and `TEAM_WRITE_SCOPE_FAILURE_AUDIT_SKIPPED` (50450623167)
- Cycle state: `PENDING_INDEPENDENT_AUDIT`; posture flags false; no gate authored; `no_serve_verdict_issued`; `accepted_run_id` unchanged **40258497460**; `continue_recommended=false`

---

## 1. Operational-resume diagnosis (public REST + git, read-only)

Both runs were re-diagnosed from fresh captures committed under
`results/evaluation/orchestration/` (unauthenticated public GitHub REST; job-log
**bodies** return HTTP 403 "Must have admin rights to Repository" and were **NOT**
read, so no in-step log line is claimed anywhere in this cycle).

**Run 50451397349 (the snapshot author) — `TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE`**

| Fact | Value |
|---|---|
| run conclusion | `failure` (run_number 36893, head_sha `6df70c97…`) |
| team job | success — every step, 0 failed, 0 skipped |
| audit job step 5 "Independent audit" | **failure**, 06:00:53Z → 06:01:10Z (**17 s**), annotation `Process completed with exit code 1.` |
| audit steps 6/7 | skipped (`Enforce audit scope and read gate`, `Persist audit snapshot`) |
| integrate | skipped · resilience: success |
| audit gate / audit branch | none authored · none on origin |
| artifacts | `total_count = 0` |

**Run 50450623167 (snapshot parent) — `TEAM_WRITE_SCOPE_FAILURE_AUDIT_SKIPPED`**

| Fact | Value |
|---|---|
| failed step | team step `Enforce lane write scope`, annotations `lane crossed protected scope:` + `Process completed with exit code 3.` |
| audit / integrate jobs | skipped entirely (never started) |
| resilience | success |
| rejected path (reproduced as a set relation, not by count matching) | `results/audit/evaluation/CYCLE_50450623167_GATE.json` |

**Bounded root-cause analysis.** The committed wrapper
(`origin/main:.github/scripts/run-ox-with-retry.sh`, sha256 `bd3cae6b…`) exits
the child's own `rc` on its generic non-transient branch **without echoing the
captured `$LOG`**, which is why the annotation carries only `exit code 1` and the
in-step cause is not recoverable from public metadata. Candidate classes that
remain open (none asserted): a non-transient OpenCode exit not matching
`AUTH_RE`/`NETWORK_RE`; a provider quota/usage-limit rejection of that class; an
agent invocation/config error. Discriminating test (control plane, recorded not
edited): emit `tail -n 60 "$LOG" >&2` on that branch, or upload `$LOG` as a
workflow artifact on failure. Model-pool state at capture: 4 healthy free models,
`opencode/mimo-v2.6-flash-free`, health run 50450163416 at 05:42:07Z — captured
at *this* run's time, so it does not prove the diagnosed run's pool state.

---

## 2. NAMED CORRECTION OF RECORD — producer-authored audit gate inherited in the snapshot

**This is the correction of record for this cycle.** The resumed snapshot
contains a file in the **auditor-owned** namespace:

- path: `results/audit/evaluation/CYCLE_50450623167_GATE.json`
- sha256: `60efec2d400a8a391cec60c98c22173094205afd472fa1689437c42450063db6`
- authored by: the **producer** of run 50450623167 (commit `01043c6f`, git author `lex-evaluation-team`)
- independent audit of 50450623167: **SKIPPED** — the audit job never ran
- disposition: **PRESERVED byte-exact, never edited, never deleted**; tagged
  `PRODUCER-AUTHORED / NOT-INDEPENDENT`; it must never be consumed as an
  independent audit gate, and no run may quote it as `safe_to_integrate`

Deleting it would itself violate append-only evidence, so it stays and is
disclosed here. This run writes **no** path under `results/audit/` or
`reports/audit/`.

The snapshot report `reports/evaluation/CYCLE_CURRENT_AUDIT_REPORT.md` claims
"all prior cycle results and audit files preserved" without disclosing this —
that omission is corrected above and in
`results/evaluation/operational_resume_50451397349/snapshot_report_claim_verification_50451957263.json`.

**Control-plane hardening (recorded, never edited — `.github/**` is not lane scope):**
1. fail any producer-authored file under `results/audit/` or `reports/audit/`
   in a dedicated assertion *before* the write-scope step, so the defect is named
   instead of surfacing as a generic scope violation;
2. emit the log tail on the wrapper's generic failure branch (above).

---

## 3. Snapshot report claim verification (23 claims, no report edit)

The preserved snapshot report was verified claim-by-claim against the committed
bytes it cites. The report itself is **not** edited; corrections live in
`results/evaluation/operational_resume_50451397349/snapshot_report_claim_verification_50451957263.json`.

**16 VERIFIED — adopted:**

- verdict `PRODUCT_FALSIFIED` from `test_ca_falsifier.json` (exit_code 1);
  `n_questions_measured 3`, `n_gates 18 (11 pass, 3 reported, 4 fail)`,
  `n_failed 4`; the four failed gate ids (concept_coverage de +
  counter_authority_surface de/fr/it); `2/8` blanked concepts
  (`kapitalverletzung`, `uberwachungspflicht`);
- packet-of-record **V3 / 39319405429 vacuous**, `n_scored_counter_candidates_total = 0`;
- all 8 mandatory accepted-state fields; all posture flags false;
- **P1 = TRUE** (rejection/incumbent leg landed on mount head `fe3e1030`,
  markers `_content_rejection_sweep`, `n_incumbent_downgraded` found — re-derived
  by the unmodified gate instrument, **not** taken from the direction text as the
  report asserted);
- **P2 = FALSE**, **P3 = FALSE**, decision rule `EXECUTE_ITEM2 iff P1 AND P2 AND P3`
  with `failed_controls = []`;
- prior resume range `50397468847 … 50448456158` preserved; frozen inputs and the
  reused measurement module re-hash to their pins.

**2 CORRECTED:**

1. **server/served counts.** The report says "3 frozen / 3 post-repair with a
   deficit of 1". The frozen count is **4** (post-repair 3, deficit 1 — the
   deficit and the FALSE verdict are correct). Identical in the 50448456158 and
   50451957263 gate re-executions.
2. **protocol citations.** The report cites `RESEARCH_PROTOCOL.md §13` and `§20`.
   The mounted authoritative protocol has **no numbered sections and no `§`
   character at all**; both quoted texts live under `## Mandatory accepted-state
   fields`. The §13 quote is additionally mangled — it dropped
   `` `continue_recommended=true` `` and "When no additional same-question cycle
   is justified, set it false", leaving two empty-subject sentences.

**2 QUALIFIED:**

- the heading `## Recommendation: CONTINUE (no same-question successor)` versus
  the body `Recommendation: false`: `continue_recommended=false` is **correct**
  per the protocol (no same-question cycle is justified until Product ships);
  the CONTINUE heading means the fail-closed hold continues and reads as a
  contradiction;
- `the standing PRODUCT_FALSIFIED record (40567681)`: `40567681` is the
  **sha256 prefix** of `results/evaluation/counter_authority_falsify_v68/68.json`
  (`4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e`), not a
  GitHub run id.

**3 MATERIAL OMISSIONS (disclosed here):** the producer-authored audit gate
(§2 above); no orchestration diagnosis of its own run's audit-step-5 failure or
its predecessor's write-scope failure (§1); the unparseable line 58 sentence
(§3 item 2).

---

## 4. v68 ordered work — status

| # | Item | Status |
|---|---|---|
| (1) | Report-only bypass-clause correction of record | **RE-VERIFIED, 8/8 checks** — `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` byte-stable at `b10eeb3a…`; bundle `6eee1149…` `applied=true, n_candidates=1, n_selected=0, abstained gr_gerichte_ERZ 2010 25, pivot_absent:1`; defective incumbent row still `counter_evidence_verified=true` with the trilingual Graubünden letterhead; span seam at `product/query/pipeline.py:1404` unguarded by `fixture_generation`; commit `51d306ca4b52c6d8ea1200c306cfb33e44e487ac` re-verified through a **fresh public commit-API capture** (this closes the long-standing failed claims CC6/CC7 in `bypass_clause_correction/40113448025.json`, which failed only because 51d306c was unresolvable in the product ref at that time — that record is left untouched). No re-measure, no frozen edit. |
| (2) | Conditional re-measure | **NOT_YET_DISCRIMINATING** — unmodified instrument `evaluation/v68_item2_precondition_gate_v2.py` (sha256 `57e052d5…`) re-executed to a new run-scoped path `results/evaluation/v68_item2_precondition_gate/50451957263_recheck.json`: **P1 true / P2 false / P3 false**, `failed_controls=[]`, server/served frozen 4 vs post-repair 3 (deficit 1), packet candidates 0. Instrument re-hashed identical before/after. No synthetic stand-in, no falsifier re-run, no 174k rerun. |
| (3) | Standing falsification record of record | **UNTOUCHED, byte-stable** — `68.json` `40567681…`, verdict `PRODUCT_FALSIFIED`, packet `39319405429`; no superseding pre-registered falsification exists (no added falsification artifact in `ad18aed3..HEAD`, no falsification freeze record post-dating `68.json`). The 2-of-4 zero-yield marker-rule negative stays scoped to **this lane's own producer** and is never quoted as a measurement of Core Product's counter channel, in either direction. |
| (4) | Report-only the three non-blocking fixes of `CYCLE_39965089504` | **NOT_TRIGGERED** — no artifact produced by run 50451957263 quotes those counts (scan record `item4_report_only_50451957263.json`). |
| (5) | No new same-question cycle that re-derives closed work | **HELD** — cycle class `OPERATIONAL_RESUME`; no falsifier/benchmark re-run, no D2 profile re-derivation, no bypass re-trace; delta is diagnosis + verification + additive state. |

---

## 5. Preserved work (verified, not re-run)

- snapshot delta `ad18aed3..fbcb5097` is **add-only**: 7 added, **0 modified, 0
  deleted** — so every prior deliverable is byte-identical by set relation;
  layers `ad18aed3..01043c6f` = 6 added (producer 50450623167),
  `01043c6f..fbcb5097` = 1 added (producer 50451397349, the snapshot report);
  0 frozen-bar touches; exactly 1 out-of-lane path (§2);
- last completed operational-resume battery (run 50448456158) preserved
  **41/41 green** and byte-identical (`verification_50448456158.json`
  `f761718d…`, `final_checks_50448456158.json` `47c2c04d…`,
  `OPERATIONAL_RESUME_50446207151_AUDIT_READY.md` `0875d970…`);
- **F-3B** `FREEZE_INTEGRITY_AND_APPEND_ONLY_VIOLATION` remediation of `07cefada`
  preserved: 4 restored canonical paths hold their pre-edit digests and the 4
  post-edit byte streams remain byte-exact under
  `results/evaluation/operational_resume_50445431646/rehomed/` with provenance —
  nothing deleted, no new remediation required;
- **22/22 frozen pins match** (`frozen_pins_50451957263.json`): frozen bars,
  frozen instruments, the v68 item-(2) hypothesis/freeze pair, the state-integrity
  spec, the item-(1) correction report, both standing falsification records and
  the prior battery;
- state twins byte-identical and **additive** (0 keys / 0 refs removed vs base
  `ad18aed3`), `evidence_refs_n == len(evidence_refs)` with **0 missing**
  across the full list (not a sample);
- reused test suite executed under the documented no-pytest shim (pytest is
  absent in the producer image — standing disclosure, unchanged); counts match
  the accepted predecessor shim exactly, no test weakened or skipped.

---

## 6. Audit readiness

- `state/evaluation.json` and `evaluation/state/evaluation.json` are
  byte-identical; workflow predicate
  `direction_version == 68 and cycle_status != INITIALIZED` passes; state-integrity
  gate `ALL_CHECKS_PASS` (11/11); lane write-scope step **PASS** for this run's
  own worktree (0 out-of-scope, 0 forbidden-prefix paths);
- `cycle_status = PENDING_INDEPENDENT_AUDIT`, `evidence_tier = ACCEPTED`,
  `accepted_run_id = 40258497460` (unchanged), `continue_recommended = false`;
- posture: `ready_for_owner_session`, `machine_gate_ready`, `human_gate_ready`,
  `owner_decision_required`, `packet_admitted`, `serve_verdict_issued` — **all
  false**; **no_serve_verdict_issued**; both DO-NOT-SERVE orders stand;
- no gate authored by this run; no owner decision raised; no human-gate session
  staged; no frozen bar, rubric, threshold or verdict contract edited; no
  universal-174k benchmark rerun.

**Recommendation: continue the fail-closed hold.** No same-question successor
cycle is justified until Core Product (a) lands the rejection/incumbent leg and
(b) regenerates the full 15-bundle flagship family with a non-vacuous
packet-of-record — only then does v68 item (2) become executable under the frozen
protocol (instrument sha256 `aac86527…`, predicates byte-identical).

---

## 7. Claim ceiling

Operational-resume orchestration diagnosis, byte/set-relation preservation
verification, report-claim verification, item-(1) re-verification and an
unmodified precondition-gate re-execution. Adds **no** quality measurement, moves
**no** bar, re-runs **no** falsifier or benchmark, authors **no** audit gate,
issues **no** serve verdict, and promotes **no** run to accepted evidence — the
cycle stays `PENDING_INDEPENDENT_AUDIT`.
