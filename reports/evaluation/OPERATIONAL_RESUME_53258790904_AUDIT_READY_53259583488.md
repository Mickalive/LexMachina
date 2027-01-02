# OPERATIONAL RESUME OF RUN 53258790904 — AUDIT-READY SNAPSHOT (run 53259583488, direction v68)

**Lane:** evaluation · **Run:** 53259583488 (operational resume of persisted producer snapshot run 53258790904) · **Base snapshot:** `a8bd8f34` — "evaluation cycle 53256607735 repair 0" · **Product mount:** `/tmp/lex_accepted/product` @ `a01720e9667f93c6fa98ead98a271d1db8e5c744` · **Snapshot status:** AUDIT_READY_PENDING_INDEPENDENT_AUDIT

This report is the lane's audit-facing summary of what run 53259583488 did and
why. Every claim below names the artifact that reproduces it. Nothing here is a
gate verdict, an acceptance promotion or a serve decision: no audit job has run
for this run, `accepted_run_id` stays `40258497460`, and every posture flag
stays `FALSE`.

---

## 1. Why the previous run produced nothing (rc-67, diagnosed)

Run **53258790904** resumed the snapshot of 53256607735 and its team job
**164932807167 failed at step 6 "Run lane cycle" with exit code 67**. The two
public annotations are `LEX_ZERO_DELTA_REPAIR` and
`Process completed with exit code 67.` — captured verbatim from the run's HTML
page in `results/evaluation/orchestration/53259583488_public_run_annotations.json`;
REST run/job/step records are in `53258790904_run_record.json` and
`53258790904_jobs.json`. **Job logs could not be read (HTTP 403,
"Must have admin rights to Repository", unauthenticated); they were not read and
that limitation is disclosed rather than papered over.**

Mechanism, re-derived this run from the control-plane sources on `origin/main`
(digests recorded, wrapper `bd3cae6b…`, workflow `2bd0f49f…`):

1. `.github/workflows/core-lane.yml:160-162` exports `LEX_REQUIRE_DELTA=1` for
   the evaluation lane on **every** dispatch — repair, resume *and* fresh — not
   only repairs.
2. `.github/scripts/run-ox-with-retry.sh:161` converts that into
   `REPAIR_INTENT=true`.
3. After an rc-0 agent run, the guard at `run-ox-with-retry.sh:216` compares
   `HEAD` with `START_HEAD` and the porcelain status; both unchanged ⇒
   `::error::LEX_ZERO_DELTA_REPAIR; exit 67`.
4. Because the step exited non-zero, "Validate active MVP producer state"
   (step 7) and "Enforce lane write scope" (step 9) were skipped, the `if:
   always()` snapshot step re-pushed the **unchanged** `a8bd8f34`, and audit +
   integrate were skipped (`needs.team.result == success`). **No verdict exists
   for 53258790904** — and none is claimed.

Full record with evidence pins and controls:
`results/evaluation/orchestration/53259583488_orchestration_failure_diagnosis_53258790904.json`
(failure class `ZERO_DELTA_GUARD_RC_67_ON_OPERATIONAL_RESUME`, controls C1–C7
all true).

**Route-around (recorded, not applied to `.github/**`):** rc 67 means "the
producer found nothing to do", never "the lane is broken"; the concrete
hardening item is that the durable-delta guard is armed on non-repair
evaluation dispatches, so a resume whose predecessor already finalized the
snapshot fails rc-67 by construction. `.github/**` is control-plane scope and
is never edited by this lane.

## 2. The snapshot is preserved, not restarted

* `git diff --diff-filter=M/D a8bd8f34..HEAD` is **empty** — this run modified
  and deleted nothing already tracked; it only added files.
* All chain artifacts (94) re-hash byte-identical to their committed HEAD
  blobs; all 8 frozen pins re-hash to their accepted digests
  (RULES_LABEL `4457e971…`, RULES_GEOMETRY `a7452748…`, VERDICT_CONTRACT
  `b9cdb894…`, counter_evidence_quality_benchmark `aac86527…`,
  mapping_free_recall_falsifier `58a2e77a…`, correction hypothesis `54056440…`,
  correction freeze `6b8f6c88…`, rent-default bundle `6eee1149…`).
* Evidence: `results/evaluation/operational_resume_53259583488/deliverable_verification_53259583488.json`.

## 3. Deliverable 1 — first VALID v68 item-(2) precondition gate on current bytes

Runs 53235743682 and 53243919324 both ended `INTEGRITY_FAILURE` on control
`C1b_hypothesis_currency_at_freeze`: their hypothesis pinned mount head
`fe3e1030` while the mount had advanced. Those two records are **preserved
untouched** and are named in the new hypothesis as the reason v4 exists.

This run:

1. wrote a new hypothesis/freeze pair pinning the **live** mount
   (`a01720e9`, `state/product.json` `42bceda6…`), re-deriving every
   mount-dependent pin (15 frozen-family digests, 12 packet digests, leg-marker
   digest — family and leg unchanged, only the product state moved);
2. **committed them before execution** (freeze-before-execution; commit
   `12f84f803`), with the freeze record pinning hypothesis, instrument and
   contract-test digests;
3. ran the v4 instrument — byte-identical decision rule to v3, only per-run
   identity constants changed (`evaluation/v68_item2_precondition_gate_v4.py`),
   contract test 12/12 under the no-pytest shim.

**Result — `results/evaluation/v68_item2_precondition_gate/53259583488.json`:**

| | | |
|---|---|---|
| verdict | `NOT_YET_DISCRIMINATING` | exit 0, **all 10 controls hold** (C1b included) |
| P1 rejection/incumbent leg landed | **true** | 4/4 markers in `product/query/counter_evidence_span.py`, `v68_delivery.status=LANDED` |
| P2 full flagship family regenerated | **false** | server/served 3 post-repair content-filter bundles < 4 frozen members (deficit 1) |
| P3 packet-of-record 39319405429 non-vacuous | **false** | 0 scored counter-authority candidates |

So the ordered item-(2) re-measure stays **gated off**: no re-measure, no
synthetic stand-in, no re-run of the standing falsification.

## 4. Deliverable 2 — the smallest executable retrieval/counter-authority benchmark

The dispatch's FAST-MVP instruction ("build the smallest executable
retrieval/counter-authority benchmark that can falsify the product") is served
by the committed `evaluation/minimal_retrieval_ca_benchmark.py` + its engine
`evaluation/mapping_free_recall_falsifier.py`. Its standing record
`results/evaluation/minimal_retrieval_ca_benchmark/53252111724.json`
(**`PRODUCT_FALSIFIED`, exit 1, 18 gates = 11 passed / 4 failed / 3 reported**,
wrapper↔engine agree field-for-field, `input_drift=[]`) was executed on the
**same live mount head `a01720e9`**, so this run **re-verifies it instead of
re-executing it** (a re-run on unchanged inputs would be a duplicate
claim-bearing run). Its 4 failed gates and the `PRODUCT_FALSIFIED` verdict are
**preserved unchanged as a negative result**; digests re-checked in the
verification record above. No universal-174k benchmark was run.

## 5. Reused multilingual / provenance suites (dispatch instruction)

`evaluation/run_reused_multiling_prov_tests_53259583488.py` executes the
lane's already-committed multilingual/provenance/boilerplate suites plus the
FAST-MVP contract suites unchanged, under `evaluation.no_pytest_runner`
(pytest is absent in this image; counts are an upper bound, disclosed).

* **107 passed / 4 failed / 0 skipped / 6 unsupported** — the *same four*
  pre-existing failing files as run 53256607735 (`test_mount_provenance_gate`,
  `test_multilingual_counter_probe_validity`, `test_v68_item2_precondition_gate`,
  `test_v68_item2_precondition_gate_50370939399`), so **regressions = []**.
* The F-3B disclosure side-effect file was restored to its committed bytes
  (`07dff416…`) and the re-execution re-homed under this run id — append-only
  rule honoured.
* Records: `results/evaluation/orchestration/53259583488_reused_tests_multiling_prov.json`
  (+ the two per-group shim records).

## 6. Fresh state validation this run

| check | record | result |
|---|---|---|
| contract test of the v4 gate | `…/53259583488_contract_test_v68_item2_gate_v4.json` | 12 passed / 0 failed |
| shim state preservation | `…/53259583488_shim_state_preservation.json` | 5 passed / 1 failed — **pre-existing** identity-pin failure, disclosed, not edited |
| shim state integrity | `…/53259583488_shim_state_integrity.json` | SHIM_PASS 2 / 0 / 10 unsupported |
| lane suite | `…/53259583488_final_lane_suite.json` (+ `_stdlib_only` variant) | see record |
| state integrity over the updated state | `…/53259583488_state_integrity.json` | see record |
| nested evidence refs | `…/53259583488_nested_evidence_refs.json` | see record |

## 7. Standing facts preserved (nothing weakened)

* Item (1) correction-of-record: **DISCHARGED**, report-only, not re-executed.
* Both **DO-NOT-SERVE** orders stand; admission stays fail-closed.
* Standing negatives: 4/5 bundles carried frozen content defects, 1 sound row
  `bstger_SK.2023.49` at product head `8b5b08dd`, LABEL_SOUND 5/65.
* `accepted_run_id = 40258497460`, `continue_recommended = false`,
  `owner_decision_required = false`, `human_gate_ready = false`,
  `machine_gate_ready = false`, `packet_admitted = false`, direction v68.
* No frozen bar, rubric, threshold, predicate or verdict contract edited; no
  network call beyond this run's own public GitHub REST/HTML captures of its
  orchestration evidence; no product claim; no serve verdict.

## 8. What the auditor should check first

1. `git diff a8bd8f34..HEAD --diff-filter=M,D --name-only` is empty (nothing
   already tracked was modified or deleted).
2. The freeze commit precedes the gate execution: hypothesis/freeze digests in
   `results/evaluation/v68_item2_precondition_gate/53259583488.json` match
   `evaluation/V68_ITEM2_PRECONDITION_GATE_53259583488_*_V1.json`.
3. Re-run `python3 -m evaluation.v68_item2_precondition_gate_v4 --out /tmp/x.json`
   and compare verdict/controls to the committed record.
4. The rc-67 diagnosis cites `origin/main` digests — re-hash them.
