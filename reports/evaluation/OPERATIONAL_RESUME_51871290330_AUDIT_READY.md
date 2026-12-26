# Operational resume 51871290330 — audit-ready snapshot

- Lane: **evaluation**
- Direction: **v68**
- Status: **AUDIT_READY_PENDING_INDEPENDENT_AUDIT**
- Producer run: **51871290330** (operational resume of failed producer snapshot **51871153218**)
- Accepted base: `origin/lab/evaluation` tip **ad2568e62a43b13ba5f1f9f095377daaac462c4b** (preserved; new work is additive on top)
- Accepted evaluation pointer (unchanged): `accepted_run_id = 40258497460`; `evidence_tier = ACCEPTED`
- Product mount checked: `/tmp/lex_accepted/product` head **fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3**
- Continue recommended: **false** (no new same-question cycle; item (1) is the last non-product-dependent deliverable)
- Claim ceiling: report-only correction of record + operational-resume state hygiene. No quality measurement, no bar movement, no serve verdict, no admission, no new falsification.

## 1. Why this resume exists

Run **51871153218** (and the earlier broken producer attempt **51847561544**) persisted a snapshot tree that does **not** descend from `origin/lab/evaluation`:

- snapshot commits: `004b0aeb115f00b0ededa3ccfa8d852ce932d8bd` -> `3ba4712d7813c9ded872090c59a6ab914ad6e194`
- `004b0aeb` parent is `2a3f4f9770199272dec3e7a537375d6a66b36dbb` (**main**), not the accepted evaluation tip `ad2568e6`
- tree size: **55 files** (accepted evaluation tree has 10,000+ files; accepted history would have been discarded)
- **`state/evaluation.json` is absent** from the broken tree
- it carried auditor-only artifacts in the lane snapshot:
  - `reports/audit/evaluation/CYCLE_51851842877.md` (sha256 `b199d91367e2ee26a80becef6c09a92fcc506941aedab85ef3279fffda9ad12a`)
  - `results/audit/evaluation/CYCLE_51851842877_GATE.json` (sha256 `560546f01658616d6be1265e2c4fcc9b1a496073ea8ebbad82c410b3370a04c4`)
- and a fabricated synthetic benchmark test `tests/evaluation/test_smallest_ca_benchmark.py` (sha256 `18e8a377d90017e4e44bf9e6b9104bfcf8df9c30fa178d625c31151ca69c20e2`, placeholder `example.com` decisions, self-authored downgrade claims) — **quarantined and not carried forward as evidence**.

The failed run's GitHub API logs were unavailable offline (unauthenticated API; no token in the producer shell); diagnosis is therefore grounded in the committed snapshot evidence and the workflow contract, not a quoted crash line. This run resets to the accepted `origin/lab/evaluation` tip and adds the missing valid `state/evaluation.json` on top of accepted history. See `results/evaluation/operational_resume/51871290330.json` (verdict `OPERATIONAL_RESUME_BASE_RESTORED_AND_QUARANTINE_CLEAN`, all 6 checks pass).

## 2. Item (1): correction of record — published and verified

Named correction note: **`reports/evaluation/CORRECTION_OF_RECORD_51871290330.md`**.
Machine verification: **`results/evaluation/v68_correction_of_record/51871290330.json`** — verdict `CORRECTION_AND_RESUME_CONFIRMED`, exit 0, 8/8 claims ok, 6/6 controls hold, `falsifier_reexecuted=false`.

All required elements are stated and verified:

- Stale clause located only in `reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_READING.md` **lines 48–49**; zero `bypass` tokens in the machine report or committed record.
- **Explicit file:line** at accepted head `8b5b08dd`: `product/query/pipeline.py:1339` (`if adversarial_retrieval:`), `:1343` (`audited = apply_verified_span_selection(`), `:1347` (`if not fixture_generation:`) with `:1348` `apply_counter_emission_repair(audited)`, and `product/offline_slice.py:79` passing `fixture_generation=True`. Accepted commit `51d306ca4b52c6d8ea1200c306cfb33e44e487ac` removed `if not fixture_generation and adversarial_retrieval:`. Current mount head `fe3e1030` re-pins the same code at `product/query/pipeline.py:1371/1404/1408/1409` and `product/offline_slice.py:80`, with worktree blobs equal to HEAD blobs; shallow-mount object absence for `51d306c`/`8b5b08dd` is disclosed and does not contradict the accepted follow-up citation (`CORRECTION_FOLLOWUP_CITATION_40198184759.md`, which verified the objects at mount `29a5c4a5`).
- Bundle `results/product/offline_slice/20261024T142517Z/rent-default.bundle.json`, **sha256 `6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9`**, with `applied=true`, `n_candidates=1`, `n_selected=0`, `n_abstained=1`, `abstained_ids=["gr_gerichte_ERZ 2010 25"]`, `abstention_reasons={"pivot_absent":1}`, `frozen_rules_sha256=4457e971...`.
- The **four defective rows remain `counter_evidence_verified=true` because the incumbent is left in place** (the seam abstained): `gr_gerichte_ERZ 2010 25` (D2), `bge_BGE_110_II_391` (D2), `ge_gerichte_CAPH_107_2004` (D3), `bge_BGE_121_III_260` (D3+D4); the one sound row `bstger_SK.2023.49` also remains verified. Original bundles all match their sha256 pins.
- The **4/5 measurement is unchanged** and was not re-run: record `40105794124.json` sha256 `fd25345b...` reproduces `SOUND_COUNTER_ROW_PRESENT`, exit 0, `falsification_proven=false`, 6 bundles / 5 enriched / 5 verified scored / 4 defective, histogram D2 2 / D3 2 / D4 1 over 4 distinct decisions, 1 sound row `bstger_SK.2023.49`.
- Historical accepted correction result `40144816305` remains `CORRECTION_NOT_CONFIRMED` (exit 1; failed CC6/CC7/CC11) preserved unmodified; the accepted correction note and follow-up citation are byte-identical to their accepted hashes.

## 3. Item (2): NOT_YET_DISCRIMINATING

The conditional re-measure was **not** executed. The accepted precondition gate `results/evaluation/v68_item2_precondition_gate/50370939399.json` (sha256 `d44dd694...`) remains authoritative on the same mount head `fe3e1030`:

- P1 rejection/incumbent leg **LANDED** (mount `state/product.json` `v68_delivery.status = LANDED`)
- P2 full flagship family regenerated **false** — `server/served` post-repair 3 vs frozen 4, deficit 1
- P3 packet-of-record `39319405429` non-vacuous **false** — 0 scored counter candidates, 0 verified rows

Decision rule requires P1 AND P2 AND P3; therefore item (2) stays **`NOT_YET_DISCRIMINATING`**, with no synthetic stand-in and no re-run of the standing falsification. The current fixed-path family `40247189361-*` shows the four named rows downgraded, but full-family regeneration (P2) is not met and the packet of record remains vacuous.

## 4. Standing records, disclosures, direction pin

- **Standing falsification record:** `PRODUCT_FALSIFIED` on packet-of-record `39319405429` with the identical 4-gate set remains the benchmark of record and is untouched/not re-run. The counter-authority yield negative for 2 of 4 frozen questions remains a measurement of this lane's own producer, explicitly not of Core Product's counter channel.
- **CYCLE_39965089504_GATE.json disclosure:** the three non-blocking required fixes are reported openly in section 7 of the correction note where product-suite counts are quoted (D1 wording 6/7 tests; D2 wording new/90 lines; D3 environment 172/1309/20 vs 172/1308/21). Mount copy sha256 `f915bac8...`.
- **Direction-version pin:** v67 -> v68 advance is **EXPECTED** and applied (`direction_version = 68` in both state files), per this lane's disclosed convention comment and established precedents; not a new defect, no repair round consumed.
- **No new same-question cycle:** after item (1), no discriminating evaluation work exists until Product regenerates the full flagship family; `continue_recommended = false`.
- **Operational-resume state hygiene (non-claim-bearing prose only):** accepted cycle 50370939399's `validation_50370939399.claim_ceiling` sentence began with a slash-shaped token (`state/report`) that the nested evidence-ref guard mechanically classified as a ref-shaped path, leaving one unresolved nested ref on the accepted base. This run normalised only that prose to `State and report consistency validation only; not a product measurement` (same meaning) in both state files and disclosed the edit explicitly inside `operational_resume_51871290330.state_hygiene_edits`. No claim, measurement, bar, frozen input or run identity was changed; after this edit the guard reports `NESTED_REFS_RESOLVED`, 0 unresolved. This is also why the prior nested-guard expected-0 note holds on this snapshot.

## 5. Frozen pins and posture

- `evaluation/frozen_bars/RULES_LABEL.json` = `4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608`
- `evaluation/frozen_bars/RULES_GEOMETRY.json` = `a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633`
- `evaluation/frozen_bars/VERDICT_CONTRACT.json` = `b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c`
- `evaluation/counter_evidence_quality_benchmark.py` = `aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d`
- `evaluation/mapping_free_recall_falsifier.py` = `58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302`
- both DO-NOT-SERVE orders stand; admission fail-closed: `packet_admitted=false`, `machine_gate_ready=false`, `human_gate_ready=false`, `ready_for_owner_session=false`, `owner_decision_required=false`
- no universal-174k benchmark rerun; no network calls; no frozen edit; no bar movement.

## 6. Executable verification (audit entrypoint)

Run from the repository root. All are offline and stdlib-only; the correction verifier reads the accepted product mount.

1. `python3 evaluation/v68_correction_of_record_51871290330.py --run-id 51871290330`
   - **observed:** exit 0; `CORRECTION_AND_RESUME_CONFIRMED`; 8/8 claims ok, 6/6 controls hold; `item_2_status=NOT_YET_DISCRIMINATING`; record `results/evaluation/v68_correction_of_record/51871290330.json`
2. `python3 evaluation/operational_resume_51871290330.py`
   - **observed:** exit 0; `OPERATIONAL_RESUME_BASE_RESTORED_AND_QUARANTINE_CLEAN`; 6/6 checks; record `results/evaluation/operational_resume/51871290330.json`
3. `python3 -m evaluation.no_pytest_runner --run-id 51871290330 --test-file tests/evaluation/test_v68_correction_of_record_51871290330.py --out results/evaluation/orchestration/51871290330_pytest_shim.json`
   - **observed:** `SHIM_PASS` 11 passed, 0 failed, 0 skipped, 0 unsupported (pytest absent; shim upper bound; standing disclosure kept)
4. `python3 -m evaluation.state_integrity_gate --run-id 51871290330 --out results/evaluation/state_integrity_gate/51871290330.json`
   - **observed:** `ALL_CHECKS_PASS`, exit 0, 11/11 checks, 0 failed
5. `python3 evaluation/nested_evidence_refs_guard.py --run-id 51871290330` (writes `results/evaluation/orchestration/51871290330_nested_evidence_refs.json`)
   - **observed:** `NESTED_REFS_RESOLVED`, exit 0, 0 unresolved (834 resolved worktree, 25 cross-lane mount, 5 branch history, 3 disclosed historical, 2 self-output pending write; 454 top-level refs, 0 top-level unresolved)
6. `python3 -m evaluation.lane_suite --skip-pytest --out results/evaluation/lane_suite/51871290330.json`
   - **observed:** `lane suite: PASS (88/88 checks, 0 failed, 0 skipped)`, wall 183.476 s; repeat-invariance nonzero rate 0/10 for both gate entry points; rate record preserved at `results/evaluation/lane_suite/51871290330_gate_entry_point_repeat_invariance.json` (sha256 `9bdb866b...`, byte-identical to the historical generic file, which was not altered).

The audit should focus on: (a) prior broken snapshot lineage/out-of-scope quarantine and valid state; (b) correction note's explicit file:line, bundle sha256, applied=true, n_selected=0, pivot_absent, four verified rows left in place, 4/5 unchanged, no falsifier re-run; (c) item (2) remains NOT_YET_DISCRIMINATING (P1 true, P2 server/served 3<4, P3 packet vacuous); (d) frozen inputs untouched and CYCLE_39965089504 disclosures; (e) no new claim, no same-question cycle, no 174k rerun, no scope violation.
