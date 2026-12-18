# Correction note — instrument overwrite & unbacked annotation claim (run 50388500859, v68)

This is a REPORT-ONLY correction of record. It edits no frozen artifact, moves no bar, and does not re-run the falsifier. The producer artifacts of run 50388500859 are preserved verbatim and are NOT accepted evidence.

## 1. The accepted falsification instrument was overwritten in place

- `evaluation/minimal_ret_ca_benchmark.py` was the accepted FAST-MVP 2-leg falsification benchmark (sha256 `70f8158c9049df2d03ebcc460b782178967ab9da7a11e48dd1b5b132d9f17167` at `65980df3`). Commit `0ea1dd7e` replaced it with a quality probe (sha256 `a4119924078ffda752582c17ca4318963309aaa0d82a154a85a4d7cf10aceb64`) whose exit-code semantics (`QUALITY_BENCHMARK_CLEAN` / `DEFECTS_DETECTED` / `ENVIRONMENT_ERROR`) are not the VERDICT_CONTRACT-aligned semantics, and whose D1–D4 predicates are re-typed heuristics rather than the accepted `classify_verified_row` of `evaluation/counter_evidence_quality_benchmark.py` (sha256 `aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d`).
- The measurement it emitted (66 verified rows, 105 'defects', D2 23 / D3 25 / D4 57, `sound_decision_id=null`) is an artifact of those re-typed predicates. On the same 66 rows the frozen predicates give D2=2, D3=0, D4=0 with 64 sound rows including `bstger_SK.2023.49`, consistent with accepted 40105794124.
- Disposition: the accepted bytes were restored from `65980df3`; the replacement was re-homed byte-exact to `evaluation/minimal_ret_ca_benchmark_50388500859_quality_probe.py`; nothing deleted.

## 2. Unbacked annotation claim in the resumed snapshot's frozen hypothesis

- The snapshot's `OPERATIONAL_RESUME_50388500859_HYPOTHESIS_V1.json` H1 states that job 155450281982 returned three annotations including two `LEX_*` wrapper events. Its committed capture is a 278-byte HTTP 403 rate-limit body, so the claim was **UNREPRODUCED from committed snapshot bytes**.
- A live re-query at this resume returned HTTP 200 with exactly those three annotations (captured at `results/evaluation/orchestration/50397468847_github_api/live_recheck_annotations_155450281982.json`). The claim is therefore true, but it was not backed by the snapshot it shipped in.
- The frozen hypothesis is NOT edited (claim-bearing history); this note is the correction of record.

## 3. State overwrite

- Commit 0ea1dd7e destructively replaced `state/evaluation.json` (285 keys / 1539 refs → 16 keys / 28 refs; 5 non-resolving refs; `evidence_refs_count=1541`). Restored additively from the accepted twin (sha256 `d5b3fda4ba83c7e17734652ff3fad1132969542b0a97cc9d6996b0a9da247c48`); the overwritten bytes are preserved at `results/evaluation/state_overwrite_50388500859/state_evaluation_as_written_0ea1dd7e.json`.

## 4. Orchestration failure of the resumed run

- Run 50388500859: team job 155459875503 SUCCESS (all steps 1–10); audit job 155490217416 FAILURE at step 5 in 16 s (`FAST_NON_TRANSIENT_AGENT_RC1_AT_AUDIT_STEP5`); integrate skipped; resilience dispatched this resume. Mechanism INFERRED (job logs HTTP 403).

