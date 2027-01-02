# Correction of Record — Evaluation run 53224933813 (snapshot commit 026a51d6)

- Lane: evaluation (direction version 68)
- Resumed run: `53224933813` (lane cycle, producer snapshot commit `026a51d6b931bfecbcbf068f66059cb4b952d46d`, parent `ad2568e62a43b13ba5f1f9f095377daaac462c4b`)
- Resuming run: `53225440517` (operational resume, `operational-resume` branch)
- Machine correction record: `results/evaluation/operational_resume_53225440517/correction_of_record_53224933813.json`
- Nature: **append-only correction of provenance/schema and state hygiene**. No snapshot artifact is edited, overwritten or deleted; no measurement is changed; no frozen bar, rubric or threshold is moved; no packet is admitted; no serve verdict is issued.

## Preserved snapshot artifacts (byte-identical, never modified)

| Artifact | SHA-256 |
|---|---|
| `results/evaluation/minimal_ca_falsify_benchmark/53224933813.json` | `612c4a172f9cf3f88e50acf050b8ad771e42cb459af71a1a34ae243da3567a3c` |
| `results/evaluation/minimal_ca_falsify_benchmark/53224933813_engine_mapping_free_recall_falsifier.json` | `be345b8bb74e1fdb6ce846d38e01bada8bf28c2980088a08890534a14b3a1fa7` |
| `reports/evaluation/RETRIEVAL_CA_BENCHMARK_53224933813.md` | `0ea8f205f2ddeaa74a08ac0ff19fb3d0e1a39c04eadefa9196c6bfef0988e63a` |

## What remains valid

The committed **engine record** `53224933813_engine_mapping_free_recall_falsifier.json` is schema-conformant for `lex-evaluation-mapping-free-recall-falsifier/1` and is the measurement of record for this snapshot:

- verdict `PRODUCT_FALSIFIED`; exit code 1;
- packet-of-record `39319405429`; 3 questions measured; 18 gates (11 passed / 4 failed / 3 reported);
- `input_drift` empty; `product_mount_head` `dfd1d947c0bb7e78ffea1a6092a309c7f504ad6f`;
- full provenance fields present (`frozen_hypothesis`, `freeze_record`, `rehash_before_execution`, `rehash_after_execution`, `input_drift_invalidates_run`, `frozen_spec`, `frozen_label_rubric`, `analyst_mapping_not_consumed`, `retraction_provenance`).

A post-freeze verification replay of the committed wrapper (run `53225440517`) reproduced this engine record on every field except `run_id`, `generated_at_utc` and the platform string inside `numeric_environment` (`results/evaluation/operational_resume_53225440517/benchmark_replay_comparison_53225440517.json`).

## Findings

### C1 (`C1_WRAPPER_RECORD_NONCONFORMANT`) — Snapshot wrapper record `53224933813.json` is non-conformant, not a conformant wrapper output

The committed file is a **34-key lossy projection**, not the 48-key `lex-evaluation-minimal-ca-falsify-benchmark/1` record the committed wrapper produces:

- **17 wrapper-contract fields absent**: `analyst_mapping_not_consumed`, `drift_guard`, `engine_entry_point`, `engine_exit_code_before_drift_guard`, `engine_record_path`, `engine_verdict_before_drift_guard`, `entry_point`, `freeze_record`, `frozen_hypothesis`, `frozen_label_rubric`, `frozen_spec`, `input_drift_invalidates_run`, `rehash_after_execution`, `rehash_before_execution`, `retraction_provenance`, `reuse_declaration`, `wrapper_instrument`.
- **3 non-schema keys added**: `falsification_proven`, `failed_gates_detail`, `reason`.
- **`failed_gates` changed from measured objects to bare strings**; the four gate ids match the replay exactly, so the measurement is not in dispute, only its representation.
- **`per_question` rows use a different shape**: snapshot-only aggregates `n_concepts`, `n_zero`, `admitted_pairs`, `admissibility_n_admissible`, `admissibility_n_enumerated`; replay-only `admissibility_sha256`, `bundle_sha256`, `concept_row_counts`, `packet`. Shared fields (`qid`, `concepts`, `concepts_with_zero_rows`) match; the snapshot's derived aggregates are internally consistent with the shared arrays and the global admissibility counts (12 enumerated / 1 admissible).

The narrative in the frozen hypothesis estimated "14" missing fields; the exact measured diff is **17 missing + 3 extra**. That undercount is disclosed in `evaluation/OPERATIONAL_RESUME_53225440517_FREEZE_V1_2_AMENDMENT.json`; the decision rule did not depend on the count. The hypothesis is left unmodified.

**Correction:** audit should treat the committed **engine record** as the full-provenance measurement of record for run `53224933813`, and this note plus the replay comparison as the schema correction for the wrapper projection.

### C2 — Snapshot report makes a provenance claim its named record does not support

`reports/evaluation/RETRIEVAL_CA_BENCHMARK_53224933813.md` states "full provenance layer restored, audit F5" and prints a frozen-hypothesis digest, but the committed wrapper record it names as the machine record contains no `frozen_hypothesis`, `freeze_record`, rehash maps or `wrapper_instrument` fields. The provenance exists in the committed engine record and in the re-derived pins; the report's claim is unsupported **by the wrapper record it cites**.

**Correction:** this note supersedes that claim for audit purposes; the historical report is preserved unmodified.

### C3 — Snapshot advanced root state only, leaving lane state stale and failing the state-integrity gate

The snapshot updated `state/evaluation.json` (`github_run`/`proposed_run_id` 53224933813, `evidence_refs_n` 439 → 442, three snapshot refs appended) but left `evaluation/state/evaluation.json` at run `50370939399` (`evidence_refs_n` 346, no snapshot refs). `state_integrity_gate` therefore failed solely `root_lane_parity@both` (`results/evaluation/operational_resume_53225440517/pre_state_integrity_gate.json`). The snapshot also added no state block describing run 53224933813.

**Correction:** `evaluation/state_update_53225440517.py` syncs both state files additively to run `53225440517`, appends only existing evidence refs to both, re-derives `evidence_refs_n`, preserves `accepted_run_id=40258497460` and `direction_version=68`, leaves audit status `PENDING_INDEPENDENT_AUDIT` and `accepted_as_evidence=false`, and archives the prior `next_recommendation`. The snapshot state change itself is preserved as history.

## Boundary

This correction does not reopen the standing falsification, does not execute v68 item (2), does not re-score anything, and does not alter any frozen bar or verdict.
