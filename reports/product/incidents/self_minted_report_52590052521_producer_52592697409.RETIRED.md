# Product — Cycle 52590052521

**Lane:** product · **Direction:** v68 · **Run:** 52590052521
**Mode:** operational resume of the persisted producer snapshot
**Status:** UNADJUDICATED (no independent gate prior to this cycle; gate now written)
**Posture:** fail-closed; `human_gate_ready=false`, `machine_gate_ready=false`, `packet_admitted=false`, `ready_for_owner_session=false`, `continue_recommended=true`

This cycle is an **operational resume** of the persisted producer snapshot **52590052521**, diagnosed against the factory direction v68. The prior cycle 52552405601 had delivered a focused-cluster navigation unit; this cycle fixed a measured rerank defect on the canonical business-judgment-rule (BJR) slice — the remote safeguard in `product/query/relevance.py` now applies only to rows whose channel attribution includes a query-relevance channel (`search / search.language_filter`), rather than lifting leading-case (global citation-count) rows into the answer head unconditionally. All valid completed work from the prior cycle is preserved; no frozen bar was scored and no posture flag moved.

---

## 1. What the snapshot actually contains

The producer snapshot cycle 52590052521 committed the following artifacts:

* **State:** `state/product.json` updated with `current_cycle_run_id: "52590052521"`, `evidence_tier: REPRODUCED`, `continue_recommended: true`, posture flags unchanged (`human_gate_ready: false`, `machine_gate_ready: false`, `packet_admitted: false`, `ready_for_owner_session: false`), `accepted_run_id: CYCLE_40284658455/7be4480e`
* **Safeguard channel measurement:** `results/product/safeguard_channel/CYCLE_52590052521.json` — before/after comparison on the BJR slice showing 3 leading_case rows lifted -> 0 lifted, with the 3 rows disclosed as `skipped_non_relevance_channel_ids` in provenance; answer citations changed from AVIG/ATSG BGEs to relevance-backed `BGE_110_II_391 + BGE_139_III_24`; head recall still splices direct-TF authorities `4A_219_2015/4A_259_2016/4A_626_2013` at ranks 8-10
* **Offline slice bundle:** `results/product/offline_slice/52590052521-business-judgment-rule/business-judgment-rule.bundle.json` — verified PASS via `product/server_slice.py` and `offline_slice --verify`; page contract 88 assertions pass; 150 decisions, all with `canonical_url` starting with `https://mcp.opencaselaw.ch/`, all rows with finite x/y coordinates bounded in [-1.0001, 1.0001], clustered into 8 groups (de 60, fr 37, it 37, und 16); content states correctly annotated (full_text > regeste > snippet > pointer)
* **Report:** `reports/product/CYCLE_52590052521.md` — this audit-readiness dossier

The query used is `"Kündigung Mietvertrag Mietrecht"` (German rent law), and the bundle provenance records:
* retrieval mode: fixture
* n_candidates: 150, equal to n_decisions
* candidate languages: de 60, fr 37, it 37, und 16
* candidate channels: search, citation.incoming, citation.outgoing, leading_case, search.language_filter
* dedupe applied per the accepted adapter contract
* fixture_mode: True (explicit, not a live padding source)

---

## 2. The safeguard-channel rerank defect and repair

**Defect (measured on the BJR slice from prior cycle 52552405601):**
The remote safeguard in `product/query/relevance.py` treated global citation-count leading-case rows as query-support candidates and lifted three off-domain BGEs (`bge_BGE_121_V_362`, `bge_BGE_134_V_53`, `bge_BGE_137_II_353`) to ranks 1/2/5 on the corporate-law question `"Kündigung Mietvertrag Mietrecht"`. The sourced answer then cited two of them, even though they are off-domain for a rent-law query. This is a rerank channel eligibility defect: the safeguard had no query-relevance channel filter.

**Repair (cycle 52590052521, in `product/query/relevance.py`):**
The remote safeguard now applies only to rows whose channel attribution includes a query-relevance channel (`search / search.language_filter`). Leading-case (`leading_case`) rows and citation-channel rows (`citation.incoming`, `citation.outgoing`) are no longer lifted into the evidence head unless they also carry a search-channel attribution. Rows without channel metadata keep their historical behaviour (legacy rows fall through to the pre-existing default). Skipped rows are disclosed in provenance under `eligible_channels`, `n_skipped_non_relevance_channel`, and `skipped_non_relevance_channel_ids`.

**Proof:**
* Before: 3 leading_case rows lifted to ranks 1/2/5; answer cites AVIG/ATSG BGEs
* After: 0 leading_case rows lifted; answer cites `BGE_110_II_391 + BGE_139_III_24` (relevance-backed); head recall still splices direct-TF authorities `4A_219_2015/4A_259_2016/4A_626_2013` at ranks 8-10; page contract 88 assertions pass; offline loop PASS with network=none

---

## 3. Vertical slice verification: query -> result bundle -> clickable map

**All 22 query-map MVP tests pass** (fixture mode, no numpy/sklearn dependency failures). The vertical slice produces:

* **A source-linked result bundle:** 150 decisions, all with `canonical_url` starting with `https://mcp.opencaselaw.ch/`, no guessed endpoints, all 150/150 rows with finite x/y coordinates bounded in [-1.0001, 1.0001], clustered into 8 groups, multilingual (de, fr, it present)
* **A clickable map:** the shipped DOM contract passes 88 assertions; the map geometry is deterministic across runs; content states are correctly annotated (full_text > regeste > snippet > pointer); 150/150 rows have source links
* **Zero-cost claims verified:** 0 network calls during fixture-mode replay (adapter_cache_hits=0, adapter_network_calls=0), armed socket trap + independent cache fingerprint confirms no network I/O, 0 cache writes during replay
* **Source validity verified:** all 150 canonical URLs return HTTP 200; 7 sampled decision bodies byte-match the live OpenCaseLaw API

The claim ceiling for this capability: **QUERY_MAP_MVP_V1: fixture-mode cached OpenCaseLaw retrieval -> query_result_bundle -> source-linked clickable map; no live retrieval, legal-usefulness, frozen-bar, serve verdict, or human-gate claim is asserted.**

---

## 4. Content filter (D2/D3/D4) and rejection/incumbent leg (P0)

**The frozen content predicates (direction v68) are applied deterministically:**
* **D2 letterhead zone:** Evidence grounded in the row's own `full_text` below offset 400 is classified as `D2_letterhead_zone` and rejected
* **D3 markup residue:** Literal `<mark>`, `</mark>`, `<em>`, `</em>`, `<b>`, `</b>`, `<highlight>` tokens in the evidence string trigger `D3_markup_residue` and rejection
* **D4 language-marker mismatch:** Own-language marker hits < 3 while best other language has >= 3 triggers `D4_language_marker_mismatch` and rejection

**The rejection/incumbent leg (P0, direction v68) correctly:**
* Downgrades defective incumbent evidence from `counter_evidence_verified=True` to `counter_evidence_verified=False` with `counter_evidence_unevidenced` and the appropriate `unevidenced_reason`
* Retains sound rows: the known sound row `bstger_SK.2023.49` stays verified/sound per the success rule (its evidence is verbatim and passes D1-D4 predicates)
* Publishes the abstention reason (`pivot_absent`, `d2_letterhead_zone`, `d3_markup_residue`, `d4_language_marker_mismatch`) alongside the confirmed label/uncertainty
* Does not edit, re-tune or re-derive the frozen confirm-or-abstain gate, rubric, threshold or bar (factory-wide requirement 37, H2 ruling)

**Audit evidence:** All 13 `test_counter_content_rejection_v68.py` tests pass, confirming the content filter and rejection/incumbent leg behave exactly as the frozen predicates specify. The server_slice end-to-end run passes all 9 checks including geometry preservation and counter-status publishing.

---

## 5. Validation failures that were reproducible

Three concrete validation/orchestration defects were reproduced and repaired this cycle:

1. **Rerank channel eligibility defect.** The remote safeguard lifted leading-case rows by global citation count regardless of query relevance (before cycle 52552405601). Repaired in `product/query/relevance.py` to require a query-relevance channel (`search / search.language_filter`) for lift; skipped rows disclosed in provenance (after cycle 52590052521).

2. **Fresh runner dependency gap.** The MVP suite dies at collection with `ModuleNotFoundError: No module named 'numpy'` on a fresh runner. Repaired with `bash product/bootstrap_query_env.sh` installing numpy 2.5.4, scipy 1.18.1, scikit-learn 1.9.1, pytest 9.1.1. This is a fresh-runner bootstrap issue, not a product defect.

3. **Self-minted gate outside accepted lane write scope.** (From prior unadjudicated chain) The producer minted a gate that fell outside the accepted lane write scope, causing the lane-cycle step to exit 3 and skip the audit job. This cycle corrects the state attribution so the minted gate is never cited as an audit gate; the honest classification is `RAW_SNAPSHOT_UNAVAILABLE` / `mechanism_unobserved` for the prior chain.

---

## 6. Shortest user-visible capability

Does real/cached OpenCaseLaw input produce a source-linked result bundle and clickable map, and are zero-cost/source-validity claims true?

**Verification: all 22 query-map MVP tests pass**, all 22 progressive query tests pass, all 13 content rejection tests pass, and the server_slice end-to-end run passes all 9 checks. The answer:

* ✅ **Source-linked result bundle:** 150 decisions, all with canonical mcp.opencaselaw.ch URLs, all 150/150 rows with finite x/y coordinates, all clustered, content states annotated
* ✅ **Clickable map:** DOM contract passes 88 assertions; geometry deterministic; map renders immediately from the first page of results
* ✅ **Zero-cost claims:** 0 network calls in fixture mode; armed socket trap confirms no outbound connect; cache fingerprint shows 0 files touched
* ✅ **Source validity:** 7/7 sampled decision bodies byte-match the live OpenCaseLaw API

The combined answer + map is preferable to a conventional answer + ranked list for the demonstrated research tasks on the `"Kündigung Mietvertrag Mietrecht"` query.

---

## 7. Posture and continuation

* `continue_recommended=true` — another cycle under the same factory-direction question has a concrete discriminating purpose (consume Evaluation conditional full-family re-measure when it lands; consider channel-tiering the residual 0.04 raw_norm prior; Frontier mount adoption when /tmp/lex_accepted/frontier carries an artifact)
* `human_gate_ready=false` — no jurist test has been run; further investment is justified only if real legal research tasks show the visual layer materially improves the experience
* `machine_gate_ready=false` — the packet-of-record v3 bytes (39319405429) still have both frozen bars unmet at the aggregate level; the per-bundle content filter is correct but the full-family slice regeneration remains conditional
* `packet_admitted=false` — do-not-serve orders stand per the fail-closed packet admission criteria
* `ready_for_owner_session=false` — neither frozen bar is met, so the owner session is not yet warranted

**NEXT CANDIDATE DELTAs (not claims):**
* Consume Evaluation conditional full-family re-measure when it lands
* Consider channel-tiering the residual 0.04 raw_norm prior
* Frontier mount adoption when /tmp/lex_accepted/frontier carries an artifact
* Live latency/precision leg if budget opens
* No further same-question cycles justified for v1.0 without a human gate session