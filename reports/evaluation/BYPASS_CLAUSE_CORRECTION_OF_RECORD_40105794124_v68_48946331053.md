# Correction of record — v67 "bypass" clause vs accepted product head 8b5b08dd

- **Direction:** v68 (`state/factory_direction.json`, `lanes.evaluation.ordered_work_item (1)`)
- **Run:** 48946331053 — **CORRECTION_CONFIRMED**
- **Corrects:** FAST-MVP current-head counter-authority falsifier run **40105794124** (accepted `bcb4520a`, gate PASS)
- **Instrument:** `evaluation/bypass_clause_correction.py` sha256 `9fc434bc389bb7bc45b7382fb2fe9dfb8ab63f3637c4d932ecfd4d43a7cdb1a8`
- **Frozen spec (byte-identical, never edited):**
  - hypothesis `evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_HYPOTHESIS_V1.json` sha256 `54056440bc11c38b9427115d11d06dde10a5743646704ffaec34417faab52b96`
  - freeze `evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_FREEZE_V1.json` sha256 `6b8f6c8844e576f478079c2099909a3637ab821bfa81389328e0cbaaee32668d`
- **Result:** `results/evaluation/bypass_clause_correction/48946331053.json` — 11/11 claims ok, 5/5 controls holding, exit 0
- **Input-pin gate:** `results/evaluation/pin_materialize/48946331053.json` — all strict pins reproduce, exit 0
- **Product scope head:** `8b5b08dddeda482961ecfd432a5b5b40675b92ab` (the accepted head named in the v68 direction)
- **Pre-execution plan of record:** `evaluation/BYPASS_CLAUSE_CORRECTION_EXEC_48946331053_V1.json` (written before any execution)

**What this note is:** a report-only provenance/mechanism correction over committed accepted artefacts. It is **not** a re-measure, **not** a bar movement, **not** a frozen edit, **not** an admission/serve/human-gate verdict, and it **does not re-run the falsifier** (control C4: the instrument imports/invokes none of `fast_mvp_current_head_ca_falsifier`, `counter_evidence_quality_benchmark`, `mapping_free_recall_falsifier` — `forbidden_substrings_found: []`).

---

## 1. The stale clause and where it lives

The superseded explanatory clause appears **exactly once**, spanning two lines of the *reading* report:

| Location | Text |
|---|---|
| `reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_READING.md:48` | `because the product path still sets \`fixture_generation=True\` and bypasses the` |
| `reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_READING.md:49` | `landed filter.` |

CC1 (`CC1_stale_clause_located_only_in_reading_report`, ok=true) also establishes that the string `bypass` occurs **0 times** in the machine report `reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124.md` and **0 times** in the committed measurement record `results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json`. The clause is therefore a *reading-layer explanation*, never a machine claim.

**Superseded as explanation.** The clause is wrong about mechanism at head 8b5b08dd; the measured 4/5 defects it was explaining are **not** thereby invalidated (see §5).

---

## 2. Corrected statement of record

> The accepted product head 8b5b08dd does **NOT** bypass the landed span seam: `product/query/pipeline.py:1339` gates the seam on `adversarial_retrieval` alone (51d306c removed the `not fixture_generation` condition) and the accepted bundle `rent-default 20261024T142517Z` carries `counter_evidence_span.applied=true`, `n_selected=0`, `abstained_ids=['gr_gerichte_ERZ 2010 25']`, `abstention_reasons={pivot_absent:1}`. The seam executed and **ABSTAINED**; the defective trilingual Graubünden letterhead stays `counter_evidence_verified=true` because the **INCUMBENT is left in place**. The remaining leg is **REJECTION/INCUMBENT HANDLING**, not bypass. The 40105794124 measurement (4 of 5 enriched bundles defective, histogram D2 2 / D3 2 / D4 1, 1 sound row) is **UNCHANGED** by this correction.

---

## 3. Evidence, with file:line

### E1 — accepted product code path (CC6, ok=true)

Read at head `8b5b08dd…` on the freeze-pinned mount:

| file:line | exact line at 8b5b08dd |
|---|---|
| `product/query/pipeline.py:1339` | `    if adversarial_retrieval:` |
| `product/query/pipeline.py:1343` | `        audited = apply_verified_span_selection(` |
| `product/query/pipeline.py:1347` | `        if not fixture_generation:` |
| `product/query/pipeline.py:1348` | `            audited = apply_counter_emission_repair(audited)` |
| `product/query/pipeline.py:1357` | `    if not fixture_generation:` |
| `product/offline_slice.py:79` | `            initial, retrieval_mode="fixture", fixture_generation=True)` |

`absent_string_occurrences = 0` — the removed form `if not fixture_generation and adversarial_retrieval:` does not occur anywhere in the tree.

Blob identity (all three agree, so the worktree bytes are the head bytes and the 51d306c bytes):

- `pipeline_blob_head = pipeline_blob_worktree = pipeline_blob_at_51d306c = 3659e3eed834911305cbda762db8413e040af7ae`
- `offline_slice_blob_head = offline_slice_blob_worktree = 7e79f679112d509832a28a1d35c41859f8a7bd28`

**What line 1339 means.** The seam `apply_verified_span_selection` is entered whenever `adversarial_retrieval` is set, *including* fixture mode. Lines 1347–1348 keep only the *emission repair* behind `not fixture_generation`; line 1357 keeps *anchor labels* behind `not fixture_generation`. `product/offline_slice.py:79` still passes `fixture_generation=True`, so the shipped offline path exercises the span seam but not the emission repair / anchor-label steps.

### E2 — the accepted product code path that changed (CC7, ok=true)

`git -C <mount> show 51d306c -- product/query/pipeline.py`:

| field | value |
|---|---|
| commit | `51d306ca4b52c6d8ea1200c306cfb33e44e487ac` |
| parent | `e2270c373a8f26c6b826053e8527a216a3304e8b` |
| committer date | `2026-10-24T13:10:55Z` |
| subject | `product cycle 40093776552 repair 0` |
| removed line present | `true` — `-    if not fixture_generation and adversarial_retrieval:` |
| added line present | `true` — `+    if adversarial_retrieval:` |

The hunk is `@@ -1336,20 +1336,16 @@`: the `not fixture_generation` conjunct was dropped from the seam gate, and `apply_counter_emission_repair` was pushed inside a new `if not fixture_generation:` block. Comment text in the same hunk now reads *"Run even in fixture mode so the shipped offline/slice path exercises the filter."*

### E3 — bundle sha256 of record (CC3, ok=true)

`results/product/offline_slice/20261024T142517Z/rent-default.bundle.json`

```
6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9
```

This single digest is simultaneously (a) the freeze pin, (b) the digest recomputed from the pinned mount, and (c) the digest recorded inside the committed falsifier record — all three identical, no mismatch.

### E4 — `applied=true`, `n_selected=0`, the `pivot_absent` abstention (CC4, ok=true)

From `provenance.counter_evidence_span` of the same bundle:

| key | value |
|---|---|
| `applied` | **`true`** |
| `mode` | `select` |
| `n_candidates` | `1` |
| `n_selected` | **`0`** |
| `n_abstained` | `1` |
| `abstained_ids` | `["gr_gerichte_ERZ 2010 25"]` |
| `abstention_reasons` | `{"pivot_absent": 1}` |
| `guard_available` | `true` |
| `frozen_rules_sha256` | `4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608` |

The seam **ran**, found one candidate, and **abstained on `pivot_absent`** for decision `gr_gerichte_ERZ 2010 25` (the trilingual Graubünden letterhead row, defect `D2_letterhead_zone`).

### E5 — the four defective rows remain verified because the incumbent is left in place (CC5, ok=true)

`n_defective_rows = 4`, `n_sound_rows = 1`, `all_verified_at_mount = true`:

| bundle (family/file) | decision_id | defects from the committed record | `counter_evidence_verified` at mount | `counter_status` |
|---|---|---|---|---|
| `offline_slice/20261024T142517Z/rent-default` | `gr_gerichte_ERZ 2010 25` | `D2_letterhead_zone` | **true** | `candidate-limiting` |
| `offline_slice/20261023T121512Z/corporate-criminal-liability` | `bstger_SK.2023.49` | *(none — the sound row)* | **true** | `candidate-limiting` |
| `offline_slice/20261023T121515Z/business-judgment-rule` | `bge_BGE_110_II_391` | `D2_letterhead_zone` | **true** | `candidate-limiting` |
| `offline_slice/20261023T121518Z/petty-theft-dismissal` | `ge_gerichte_CAPH_107_2004` | `D3_markup_residue` | **true** | `candidate-limiting` |
| `server_slice/20261023T224255Z/served` | `bge_BGE_121_III_260` | `D3_markup_residue`, `D4_language_marker_mismatch` | **true** | `candidate-limiting` |

Mechanism: `apply_verified_span_selection` only chooses the *quote* that reaches the frozen confirm-or-abstain gate. It does **not** reject, downgrade or unverify a defective incumbent that is already `counter_evidence_verified=true`. Because the seam abstained (`n_selected=0`), no replacement span was adopted and the incumbent evidence stayed in place — which is exactly why all four defective rows are still verified. The residual mechanism is therefore **rejection/incumbent handling**, not bypass.

### E6 — span seam inventory over the scored population (CC8, ok=true)

| | count |
|---|---|
| scored bundles | 6 |
| with `provenance.counter_evidence_span` | **1** (`20261024T142517Z/rent-default`) |
| without | 5 |
| of which `enriched` | **4** (the four other enriched bundles: `20261023T121512Z`, `20261023T121515Z`, `20261023T121518Z`, `server 20261023T224255Z/served`) |

Only the regenerated rent-default family carries the seam provenance; the other four enriched bundles predate it. This is the committed state of the accepted head, reported as-is.

### E7 — frozen inputs untouched (CC9, ok=true, C5 holds)

All eight `expected_repo_pins_before_execution` entries re-hash to their freeze values (`mismatches: {}`). Cross-artifact integrity: the bundle's embedded `frozen_rules_sha256` `4457e971…b4608` equals `sha256(evaluation/frozen_bars/RULES_LABEL.json)`.

### E8 — ordered work item (4): the three non-blocking required fixes of `CYCLE_39965089504_GATE.json` (CC10, ok=true)

Source: `results/audit/product/CYCLE_39965089504_GATE.json` — `gate: PASS`, `safe_to_integrate: true`, `n_required_fixes: 3`, `all_non_blocking: true`, sha256 `f915bac807af988c840c6911738d646e5f794ab16261c63df85d278d227509ef`.

1. **NON-BLOCKING (D1, wording)** — `reports/product/CYCLE_39965089504.md` section 6 says `test_state_cycle_39965089504.py` passes 6/6, but the committed file has 7 tests (7th added in follow-up commit `e0c9e32`); `state/product.json` is internally inconsistent, saying both "7-test re-derivation suite" and "(6 tests)". All 7 pass and suite totals are unaffected; correct the wording in the next cycle.
2. **NON-BLOCKING (D2, wording)** — `results/product/orchestration/CYCLE_39965089504_resume_diagnosis.json` `durable_delta` calls `product/tests/test_counter_surface_known.py` "(new, 90 lines)", but the file existed on accepted base `b48d6f3` (created by cycle 39949461593 with 4 tests); that cycle appended 2 D1 tests (90 inserted lines). Inventory wording only; the appended tests are real and pass.
3. **NON-BLOCKING (D3, environment disclosure)** — producer suite artifact records base `172/1309/20` and head `171/1325/20` (failed/passed/skipped); an auditor environment with identical package versions reproduces `172/1308/21` and `171/1324/21` — one mount/data-dependent skip-to-pass variance present identically on BOTH trees, so FAILED sets and the 0-new/1-fixed conclusion are unaffected. Worth one disclosing sentence next time suite counts are published.

**Reported only, never silently.** This lane quotes these counts only with this disclosure attached.

---

## 4. The 4/5 measurement is unchanged (CC2, ok=true)

Every freeze-pinned aggregate of `results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json` reproduces with `mismatches: {}`:

| pinned value | observed |
|---|---|
| verdict | `SOUND_COUNTER_ROW_PRESENT` (exit 0) |
| `falsification_proven` | `false` |
| `n_bundles` / `n_enriched` | 6 / 5 |
| `n_enriched_with_verified_scored_row` | 5 |
| `n_defective_verified_scored_rows_total` | **4** |
| `defect_histogram` | **D2_letterhead_zone 2, D3_markup_residue 2, D4_language_marker_mismatch 1** |
| `n_enriched_with_sound_counter_row` | **1** |
| distinct defective decisions | `bge_BGE_110_II_391`, `bge_BGE_121_III_260`, `ge_gerichte_CAPH_107_2004`, `gr_gerichte_ERZ 2010 25` |
| sound decision | `bstger_SK.2023.49` |

`measurement_unchanged = true`, `no_bar_movement = true`, `no_frozen_edit = true`, `no_174k_benchmark_rerun = true`, `falsifier_reexecuted = false`, `serve_verdict_issued = false`, posture all `FALSE`, `owner_decision_required = false`.

The standing DO-NOT-SERVE orders on `LABEL_SOUND NOT_MET 5/65 = 0.076923` and `GEOMETRY_SOUND NOT_MET 0/3` are **not** touched by this note.

---

## 5. Why two earlier executions were NOT_CONFIRMED (preserved negatives)

| run | mount head | verdict | failed claims | observed evidence |
|---|---|---|---|---|
| `40113448025` | `8b5b08dd…` (pin matched) | `CORRECTION_NOT_CONFIRMED`, exit 1 | `CC6_accepted_code_path_file_line`, `CC7_51d306c_diff_provenance` | `pipeline_blob_at_51d306c = "51d306c:product/query/pipeline.py"` (rev-parse echoed an unresolvable spec); `CC7.diff_text_sha256 = e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` (sha256 of the **empty** string); file:line inventory itself correct, `absent_string_occurrences = 0` |
| `40144816305` | `e53662be8d33cd3bde0e8bfb21ec5d30668e1e27` (**off-pin**) | `CORRECTION_NOT_CONFIRMED`, exit 1 | `CC6`, `CC7`, `CC11_item2_gate_status` | same two failure modes, plus head drift |

Both artefacts are **preserved unchanged** at `results/evaluation/bypass_clause_correction/{40113448025,40144816305}.json`.

**Disclosure (inference, not recorded fact):** the prior artefacts do not record *why* `51d306c` failed to resolve in the mount's object store at execution time. "The object was absent at execution time" is an **inference** from the echoed `rev-parse` output and the empty `git show` output. What *is* recorded is that the same object now resolves in both the workflow mount and the freeze-pinned worktree, and that in run 48946331053 CC6 and CC7 pass with the file:line inventory and both diff lines present.

This is why run 40113448025 could not confirm or refute the correction's substance: two of its eleven claim checks were decided by input availability, not by the accepted bytes.

---

## 6. Input-pin gate (why this execution is on the pinned inputs)

`results/evaluation/pin_materialize/48946331053.json`, produced by `evaluation/pin_materialize.py` **before** the correction ran:

- `strict_pins_ok: true`, exit 0
- materialisation: `reused_existing_worktree_at_pinned_head` (`/tmp/lex_pin_8b5b08dd`)
- hypothesis digest ✓, all 8 `expected_repo_pins_before_execution` ✓, all mount path pins ✓, all mount git-blob pins ✓, head pin `8b5b08dd…` ✓, family inventory strict keys ✓ (`n_offline 75`, `n_server 7`, `newest_offline 20261024T142517Z`)
- `failed_repo_pins: []`, `failed_mount_paths: []`, `failed_mount_blobs: []`

**Reported-only discrepancy, disclosed not repaired:** the freeze records `expected_family_inventory_before_execution.newest_server_slice_family = 20261023T224255Z` (the newest *timestamp-named* server directory) while the downstream instrument reports a plain lexicographic maximum, `39202428670`. Both agree on `n_server_slice_family_dirs = 7`, and `cc11_item2_gate` **never asserts** that field. The freeze record is **not** edited and the discrepancy is **not** dropped.

---

## 7. Disclosure — two different, head-scoped meanings of "rejection/incumbent leg landed"

These two committed statements look contradictory and are not:

| source | definition | head measured | value |
|---|---|---|---|
| this correction's `CC11_item2_gate` (`evaluation/bypass_clause_correction.py:507`) | **bundle-state proxy:** `landed = (not incumbent_still_verified) and (not seam_abstained)` | `8b5b08dd…` (the correction's scope head) | **`false`** |
| `results/evaluation/v68_item2_precondition_gate/48875118218.json` → `preconditions.P1_rejection_incumbent_leg_landed` | **source-marker check** on `product/query/counter_evidence_span.py` (sha256 `82cea13122b13a60e4da746072af4a185f9e4b2e0ef51853d6273acb7a1bb6ce`, markers `_content_rejection_sweep`, `n_incumbent_downgraded`, `REJECTION/INCUMBENT`, `Content quality filter`, `all_markers_found: true`) | `b8190ef9d6fa76645ffdac62c8b0eecb6ea6fd50` (the then-current product mount) | **`true`** (`v68_delivery_status: LANDED`) |

This correction is **head-scoped to 8b5b08dd** — the accepted head the v68 direction names for item (1). It makes no claim about later heads and does **not** adjudicate item (2)'s P1.

---

## 8. Ordered work item (2) — `NOT_YET_DISCRIMINATING`, recorded only

Per the v68 direction: *"execute ONLY IF Core Product lands the rejection/incumbent leg AND regenerates the full flagship family; otherwise record NOT_YET_DISCRIMINATING and stop, without a synthetic stand-in and without re-running the standing falsification."*

The authoritative gate `evaluation/v68_item2_precondition_gate.py` (`results/evaluation/v68_item2_precondition_gate/48875118218.json`, verdict `NOT_YET_DISCRIMINATING`) reports:

| precondition | value |
|---|---|
| `P1_rejection_incumbent_leg_landed` | **true** |
| `P2_full_flagship_family_regenerated` | **false** |
| `P3_packet_of_record_non_vacuous` | **false** |
| rule | `EXECUTE_ITEM2 iff P1 AND P2 AND P3` → **do not execute** |

Reported-only supporting inventory from that committed artefact (not re-derived here):

- **P2 deficit 1:** `set_relation_REQUIREMENT_16.deficit_roles = {"server/served": 1}` — frozen `server/served = 4`, post-repair `= 3`; `post_repair_inventory.n_bundles = 51` (roles `offline/rent-default 20`, `offline/business-judgment-rule 10`, `offline/petty-theft-dismissal 9`, `offline/corporate-criminal-liability 9`, `server/served 3`); `superset: false`.
- **P3 vacuous:** packet-of-record `39319405429` — `n_scored_counter_candidates_total = 0`, `n_counter_evidence_verified_scored_total = 0`, `verdict: VACUOUS_NO_COUNTER_CANDIDATES` across all three bundles (`de-kapitalverletzung`, `fr-bail-entretien`, `it-responsabilita-medica`).

**Action taken: record only.** No re-measure, no synthetic stand-in, no substitute gate, no weakened precondition, no re-run of the standing falsification.

---

## 9. Controls (5/5 holding)

| control | holds | detail |
|---|---|---|
| `C1_planted_span_provenance_divergence_must_be_detected` | true | `n_selected 0 → 1` in a copy is reported as a divergence |
| `C2_clause_detector_must_not_fire_on_absent_text` | true | machine report contains no clause → detector returns no match |
| `C3_planted_measurement_mutation_must_be_detected` | true | `n_defective 4 → 3` in a copy diverges from the freeze pin |
| `C4_no_falsifier_reexecution` | true | instrument source imports/invokes none of the forbidden modules; `forbidden_substrings_found: []` |
| `C5_bundle_embedded_frozen_rules_digest_matches_disk` | true | embedded `4457e971…b4608` == on-disk `RULES_LABEL.json` digest |

---

## 10. Ordered work item (5) — zero-delta disclosure

This cycle performs **only** ordered work item (1) (plus item (4)'s report-only citation in §3-E8 and item (2)'s record-only status in §8). It does **not** repeat the frozen bench, the D2 profile or the bypass diagnosis as new evidence, and it adds no new same-question cycle. Per the direction, any further cycle that re-derives this closed work must be recorded as **operational, not as evidence** — this one does not.

---

## 11. Claim ceiling

> Provenance and mechanism correction over committed accepted artefacts only. It restates what the accepted bytes and the accepted product code path establish about **WHY** the 40105794124 measurement looks the way it does; it adds no quality measurement, moves no bar, and makes no admission, serve, legal-usefulness or human-gate claim.

Explicitly **not** claimed: any statement about product heads after `8b5b08dd`; any serve/admission/human-gate verdict; any change to a frozen bar, rubric, threshold or verdict contract; any re-derivation of the standing accepted findings (D2 profile of record 40089391202, FAST-MVP falsifier 40105794124, frozen bars of 40109694894, honest-negative marker-rule yield of 40111496300).

---

## 12. Recompute

```bash
# 1. input-pin gate (must exit 0 before the correction is meaningful)
PYTHONPATH=$PWD python3 -m evaluation.pin_materialize \
  --run-id 48946331053 \
  --dest /tmp/lex_pin_8b5b08dd \
  --out results/evaluation/pin_materialize/48946331053.json

# 2. the correction of record
PYTHONPATH=$PWD python3 -m evaluation.bypass_clause_correction \
  --run-id 48946331053 \
  --mount /tmp/lex_pin_8b5b08dd \
  --out-dir "$PWD/results/evaluation/bypass_clause_correction"

# 3. contract tests for the pin materialiser (pytest is ABSENT in this image)
PYTHONPATH=$PWD python3 -m evaluation.no_pytest_runner \
  --run-id 48946331053 \
  --test-file tests/evaluation/test_pin_materialize.py \
  --out results/evaluation/orchestration/48946331053_pin_materialize_pytest_shim.json
```

**Invocation note (disclosed):** the first attempt at step 2 passed a *relative* `--out-dir` and raised `ValueError: 'results/evaluation/bypass_clause_correction' is not in the subpath of '<repo>'` inside `recompute_command` construction, **after** the claim checks and **before** the artefact write — so **no result file was produced** and no outcome was observable. Re-running with the absolute `--out-dir` the instrument requires produced the single artefact of record. The instrument's own `--out-dir` default is already absolute; this was a caller-usage error, not an instrument defect.

---

## 13. Artefact index

| artefact | role |
|---|---|
| `evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_HYPOTHESIS_V1.json` | frozen hypothesis (byte-identical) |
| `evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_FREEZE_V1.json` | frozen input pins (byte-identical) |
| `evaluation/BYPASS_CLAUSE_CORRECTION_EXEC_48946331053_V1.json` | pre-execution plan of record for this run |
| `evaluation/bypass_clause_correction.py` | instrument (CC1–CC11 + C1–C5) |
| `evaluation/pin_materialize.py` | input-pin verifier / pinned-head materialiser |
| `results/evaluation/pin_materialize/48946331053.json` | pin record, exit 0 |
| `results/evaluation/bypass_clause_correction/48946331053.json` | **result of record**, CORRECTION_CONFIRMED |
| `results/evaluation/bypass_clause_correction/40113448025.json` | preserved negative (NOT_CONFIRMED) |
| `results/evaluation/bypass_clause_correction/40144816305.json` | preserved negative (NOT_CONFIRMED) |
| `results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json` | measurement of record — unchanged |
| `results/audit/product/CYCLE_39965089504_GATE.json` | source of the three non-blocking fixes |
| `results/evaluation/v68_item2_precondition_gate/48875118218.json` | item (2) gate, `NOT_YET_DISCRIMINATING` |
| `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` | earlier draft note, pinned to the NOT_CONFIRMED run 40113448025 — **preserved unchanged**, superseded by this note |
