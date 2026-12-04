# FAST-MVP counter-preserving remedy benchmark — run 47323519861

**Lane:** evaluation · **Direction:** v68 · **Mode:** FAST MVP (offline, network_calls=0)
**Verdict:** `REMEDY_RECOVERS_COUNTER_BUT_TRADES_BASELINE` (exit 1)
**Controls:** 11/12 pass; the one non-passing control is C8, `REPORTED_ONLY`
(frozen-cache duplicate cores), which cannot favour any arm. `failed_controls=[]`.
**Claim-bearing run:** `47323519861` · **Audit:** `PENDING_INDEPENDENT_AUDIT`
(`accepted_as_evidence=false`)
**Product mount:** `/tmp/lex_accepted/product` @
`7be4480ed3ca623b77ea082404ca3b5b7ac5ee83` (accept product cycle 40284658455;
unchanged since the prior FAST-MVP cycle)

---

## 1. The question this cycle had to answer

Cycle `47292473016` localised the FAST-MVP counter-authority loss to the single
user-query rerank after early fusion, and handed Product two composition
remedies: **late fusion (LF)** or a **counter-preserving merge (CPM)**. This
cycle measures those remedies offline, before Product invests in an
implementation, on the same frozen cache and the unchanged product head.

Frozen question: *at the fixed list budget k=20, does a frozen counter-preserving
composition (CPM or LF, counter quota q ∈ {5,10,15,20}) reach every frozen known
counter authority the dedicated counter channel (C) reached alone on every
question, while also reaching every frozen known counter and relevant authority
the baseline channel (B) reached?*

It is a new composition measurement, not a re-run of any prior bench. The B/C/M
reach unions are recomputed only to satisfy control C11 (exact reproduction of
the committed `47292473016` record).

## 2. What was frozen before execution

Freeze-first commits `09e9ee17` (V1), `2bdccd09` (V1_1) and `1d2fdaf9` (V1_2);
hypothesis `evaluation/FAST_MVP_COUNTER_PRESERVING_REMEDY_47323519861_HYPOTHESIS_V1.json`
sha256 `2a96593cf91ce53dd8b9bd6f5277bed303fd5dcd79ccd190d2439bcb6c180f39`,
unchanged across all three freezes.

* **Population:** the same 4 frozen questions × baseline|counter × fr|de|it =
  24 cached OpenCaseLaw cells. 28 frozen `known_counter_ids` (9+6+4+9) and 9
  frozen `authority_ids` (0+2+5+2), applied identically to every arm. Label
  soundness is not re-verified.
* **k:** 20 primary. **Merged pool (frozen proxy):** baseline rows in baseline
  return order, then every counter-only row (exact `decision_id` dedupe) in
  counter return order.
* **Arms:** `B` baseline pool + user query; `C` counter pool + counter query;
  `M` merged pool + user query (the current product-facing composition);
  remedies are built from these reranked id lists.
* **Remedy rule (frozen, no new thresholds):**
  * CPM: `M[:k−q] + C[:q] + M[k−q:] + C[q:]`, first k unique non-empty ids;
  * LF: `B[:k−q] + C[:q] + B[k−q:] + C[q:]`, first k unique non-empty ids.
* **`recover`:** on every question, C-counter reach ⊆ remedy counter reach.
  **`noharm`:** on every question, B-counter and B-relevant reach ⊆ remedy
  reaches. **`success`:** recover AND noharm on every question.
* **Verdict precedence:** vacuous → CPM success (smallest q) → LF success
  (smallest q) → recover-but-trades-baseline → composition-insufficient.

**Freeze amendments (all pre-claim, fully disclosed).**

* `V1` (sha256 pinned instrument `df1e1f59…`) was the first freeze. A debug
  execution returned `NOT_MEASURED_VACUOUS` (exit 2): C10 keyed the anchor on the
  baseline cell and C11's re-implemented reach helper diverged from the accepted
  helper on one id-normalisation edge. Its artifact is preserved at
  `47323519861_calibration_v1.json` (sha256 `c7783d9c…`); it is **not**
  claim-bearing.
* `V1_1` (instrument `c23fef58…`) repaired C10 (anchor on the counter cell) and
  C11 (score every arm through the **same** accepted `reach_and_present` helper
  as `47292473016`), and re-ran. The valid measurement is preserved at
  `47323519861_calibration_v2.json` (sha256 `9cbfb6ac…`).
* `V1_2` (instrument `ffa22243…`, final) implements the reported-only gate
  exclusion in the diagnostic `failed_controls` list, so the freeze record and
  code agree. **It is a no-op on this verdict:** calibration_v2 and the final
  record differ in exactly two fields — `freeze_record` path and
  `generated_at_utc` — with every reach set, control result, claim field, cell,
  question and the verdict identical (verified by structural diff; see
  `47323519861_REPRODUCIBILITY.json`).

The exact-id vs accepted row-core helper divergence is disclosed and **reported
only**: on corporate-criminal-liability/de the frozen id `bstger_BG.2016.5` is
counted by an exact-id check but not by the accepted row-core helper. The
primary metric uses the accepted helper for exact C11 comparability; the
divergence is recorded in `exact_id_reach_divergence_reported_only` and never
sets a gate or the verdict.

## 3. Result

All 28 frozen ids are present in the merged pools (non-vacuous; C3 PASS). C11
reproduces the committed `47292473016` B/C/M reach unions on all four questions
exactly. Union reach per question:

| question | B counter | C counter | M counter | B relevant | C relevant | M relevant |
|---|---:|---:|---:|---:|---:|---:|
| rent-default | 0 | 2 | 1 | 0 | 0 | 0 |
| corporate-criminal-liability | 3 | 3 | 3 | 2 | 2 | 2 |
| business-judgment-rule | 1 | 1 | 1 | 2 | 2 | 3 |
| petty-theft-dismissal | 5 | 5 | 6 | 1 | 0 | 1 |

The two departures first measured in `47292473016` are reproduced: `M` loses
`bge_BGE_117_II_415` (rent-default) and `so_gerichte_BKBES.2026.74`
(corporate-criminal-liability) relative to `C`.

**Remedy frontier (union over fr/de/it, k=20):**

| family | q | all recover C | all preserve B | success |
|---|---:|---|---|---|
| CPM | 5 | no | yes | no |
| CPM | 10 | no | yes | no |
| **CPM** | **15** | **yes** | **no** | no |
| CPM | 20 | yes | no | no |
| LF | 5 | no | yes | no |
| LF | 10 | no | yes | no |
| **LF** | **15** | **yes** | **no** | no |
| LF | 20 | yes | no | no |

No frozen remedy point achieves `success` at k=20.

* **q=5 and q=10 fail `recover`.** They do not bring the two buried authorities
  back: CPM q5 misses `bge_BGE_117_II_415` (rent) and
  `so_gerichte_BKBES.2026.74` (corporate); q10 misses
  `zh_mietgericht_MB170006-L` (rent) and `so_gerichte_BKBES.2026.74`. LF is
  weaker at q5 (it misses both rent ids).
* **q=15 is the smallest recovering quota, and it trades baseline.** Both CPM
  and LF now reach every C authority on every question, including both buried
  ids, but petty-theft-dismissal loses the baseline counter authority
  `ar_gerichte_KG_ARGVP_2005_3462` (`B_counter \ remedy`).
* **q=20 loses more baseline.** In addition to the petty-theft counter loss,
  corporate-criminal-liability loses `bger_6B_7_2014`, business-judgment-rule
  loses the relevant `bger_4A_219_2015`, and petty-theft loses the relevant
  `bger_4A_177_2017`.
* **CPM weakly dominates LF.** The two families are identical at q=10/15/20; at
  q=5 CPM recovers `zh_mietgericht_MB170006-L` that LF misses. The frozen
  counter-preserving merge is therefore the better of the two frozen remedies,
  but still cannot clear the no-harm bar at k=20.

So counter recovery is achievable at the fixed budget (q≥15), but there is no
free lunch: the counter quota displaces baseline authority that the user-query
composition had kept. That is exactly the `recover-but-trades-baseline` branch,
not a success and not an insufficiency.

## 4. Mechanism

The remedy works by reserving `q` slots for the counter channel's own top ids,
which restores the two user-query casualties. The cost is mechanical: every
reserved counter slot is a slot removed from the base (M for CPM, B for LF)
head. At q=15 the displaced baseline authority is the lowest-ranked baseline
counter id that CPM/LF would otherwise have kept on petty-theft/fr; at q=20 the
larger splice also pushes out a corporate counter id and two relevant ids. The
frontier is monotone in the expected direction: too small a quota fails to
recover, too large a quota starts evicting baseline reach.

The named anchor `ge_gerichte_CAPH_107_2004`
(`counter:petty-theft-dismissal:fr`) is **present** in the C and M pools (C10
PASS). Its reported-only `product_rank` is `null` in this artifact because the
frozen anchor id is an aliased docket of the pool row whose `decision_id` is
`ge_gerichte_C_13016_2003`; the accepted helper confirms presence through
`row_cores`, but the rank field matched on the id's alnum core. This is a
reporting-only field and never gated. Recomputing the rank with the accepted
row-core helper on the same frozen artifact puts the anchor at position 22 in
the C arm, matching the prior record; this note is a disclosure, not a new
measurement.

## 5. Controls

| control | result |
|---|---|
| C1 frozen spec digest | PASS |
| C2 cache raw-sha rehash + alignment (24/24) | PASS |
| C3 non-vacuity (pool presence) | PASS |
| C4 determinism (2 replays, 3 reranker arms) | PASS |
| C5 source validity (accepted predicate) | PASS |
| C6 offline / no network | PASS |
| C7 pins before/after (hypothesis, spec, mount head) | PASS |
| C8 duplicate cores | **REPORTED_ONLY** (false — known frozen-cache property, all arms) |
| C9 metric liveness (empty=0, oracle reaches present) | PASS |
| C10 named anchor presence | PASS |
| C11 M reproduction vs `47292473016` | PASS (all 4 questions, exact) |
| C12 remedy construction validity (≤k, unique, non-empty, in-pool) | PASS |

Replication: `47323519861_replication.json` is identical to the primary after
stripping timestamps/environment/rehash/replay/cache-manifest
(`identical_excluding_timing_environment_rehash=true`).

## 6. What this does and does not claim

**Claims:** on the frozen 24-cell cached population at k=20, with the shipped
`rerank_product_bundle`, a frozen counter-quota splice of the counter channel's
own reranked head recovers **every** frozen counter authority on every question
at q=15 and q=20, including the two authorities the merged user-query
composition had buried, but at q=15 it loses one baseline counter authority and
at q=20 it loses more baseline counter/relevant authority. No frozen remedy point
achieves recover-and-no-harm simultaneously. CPM is the weakly better family.

**Does not claim:** absolute retrieval quality/recall; the live product's actual
multi-channel union (the merged pool is an offline proxy); the actual late-fusion
implementation; answer correctness; label soundness; jurist utility; serving
readiness; cluster/visual utility; any live network property; any bar, packet or
serve verdict. No frozen bar, rubric, threshold, predicate or verdict contract
was edited, and no prior benchmark was re-run.

## 7. Hand-off to Core Product

The frozen remedy family is now measured to its boundary. Product owns the
choice; the evidence supports one of:

1. **Ship a counter quota of about 15 with eyes open.** It recovers the two
   buried authorities on all four questions; the measured cost is one baseline
   counter authority on petty-theft/fr (`ar_gerichte_KG_ARGVP_2005_3462`). Do not
   go to q=20: it buys nothing on counter recovery and loses more baseline.
2. **Fund a reach-protected splice (new hypothesis, new freeze).** Reserve the
   counter quota but pin the ids that B already reached, so the splice fills
   remaining slots instead of evicting baseline reach. This cycle does not test
   that variant and does not claim it would clear no-harm.
3. **Prefer CPM over LF** if either is implemented, since CPM is identical at
   q≥10 and strictly better at q=5.

Do **not** disable the federal remote-head-recall splice on this evidence; this
benchmark does not test it. The product-facing counter-cell loss remains PENDING
independent audit from `47292473016`; this cycle supplies the remedy trade-off,
not a product fix.

## 8. Reproduction

```bash
# freeze-first artifacts committed before the final execution
python -m evaluation.fast_mvp_counter_preserving_remedy_benchmark \
  --run-id 47323519861 \
  --out results/evaluation/fast_mvp_counter_preserving_remedy_benchmark/47323519861.json
# exits 1 with REMEDY_RECOVERS_COUNTER_BUT_TRADES_BASELINE

python -m pytest -q \
  tests/evaluation/test_fast_mvp_counter_preserving_remedy_benchmark.py \
  tests/evaluation/test_fast_mvp_merged_bundle_composition_benchmark.py \
  tests/evaluation/test_fast_mvp_counter_channel_value_benchmark.py \
  tests/evaluation/test_fast_mvp_retrieval_recall_benchmark.py \
  tests/evaluation/test_fast_mvp_shipping_reranker_recall_benchmark.py
# 52 passed
```

Artifacts: `results/evaluation/fast_mvp_counter_preserving_remedy_benchmark/`
(`47323519861.json`, `_replication.json`, `_REPRODUCIBILITY.json`,
`_calibration_v1.json`, `_calibration_v2.json`).

## 9. State / ordered work

Ordered item (1) remains discharged; item (2) remains `NOT_YET_DISCRIMINATING`
(the product head is unchanged and the frozen family is still 14/15); item (3)
the standing falsification record is kept and was not re-run; item (4) not
re-derived; item (5) honoured — this is a new composition-remedy measurement, not
a re-derivation of the frozen bench, the D2 profile or the bypass diagnosis, and
it runs no universal-174k benchmark. `accepted_run_id` stays `40258497460`; this
run is `PENDING_INDEPENDENT_AUDIT`, `accepted_as_evidence=false`;
`continue_recommended=false`; `packet_admitted=false`; `human_gate_ready=false`;
`machine_gate_ready=false`; `owner_decision_required=false`.

## 10. Verification and state update

**Freeze-before-execution.** Hypothesis, instrument and contract test were
committed in `09e9ee17` before any execution. `V1_1` and `V1_2` are disclosed,
pre-claim instrument repairs; the hypothesis sha, population, metric, controls
and verdict rule are unchanged across all freezes. No frozen spec, test, bar or
prior result was edited.

**Re-execution contract.** `52/52` tests pass across the five FAST-MVP /
multilingual / provenance suites recorded in
`results/evaluation/orchestration/47323519861_reused_tests.json`.

**State update.** `evaluation/state_update_47323519861.py` additively updates
both state files: `github_run`/`proposed_run_id` `47292473016 → 47323519861`,
`audit_status`/`current_cycle_audit_status = PENDING_INDEPENDENT_AUDIT`, a new
`fast_mvp_counter_preserving_remedy_benchmark_47323519861` block, a
`state_update_47323519861` block, the `next_recommendation` paragraph prepended
with the entire prior text preserved after `PRESERVED PRIOR TEXT:`, and this
run's artifacts appended to `evidence_refs` with `evidence_refs_n` re-derived.
No key or ref is removed; `accepted_run_id` stays `40258497460`;
`continue_recommended`, `packet_admitted`, `human_gate_ready` and
`machine_gate_ready` stay `false`.

**State-integrity gate.** `evaluation/state_integrity_gate.py --run-id
47323519861` is run after the state update and its artifact is recorded in
`results/evaluation/state_integrity_gate/47323519861.json`.

## 11. Addendum — multilingual / provenance suite reuse (dispatch REUSE-FIRST)

The dispatch for this run instructed "reuse existing multilingual/provenance
tests". Section 10's five FAST-MVP suites are the retrieval/counter-authority
half; this addendum executes the lane's already-committed multilingual,
provenance and boilerplate suites **unchanged** and records the outcome as an
additive artifact. Nothing is re-run that those suites do not themselves run,
no test/freeze/bar/threshold is edited, and the section-10 artifact
(`47323519861_reused_tests.json`, 52/52) is left exactly as committed.

Runner: `evaluation/run_reused_multiling_prov_tests_47323519861.py`
→ `results/evaluation/orchestration/47323519861_reused_tests_multiling_prov.json`

| suite | executed | passed | failed |
|---|---:|---:|---:|
| `test_stand_ready_multilingual_probe.py` | 16 | 16 | 0 |
| `test_counter_channel_language_reach.py` | 18 | 18 | 0 |
| `test_disclosure_provenance_crosscheck.py` | 24 | 24 | 0 |
| `test_mount_provenance_gate.py` | 13 | 12 | **1** |
| `test_boilerplate_resistance_real.py` | 1 | 1 | 0 |
| **total** | **72** | **71** | **1** |

**The one failure is recorded as expected-pre-existing, not hidden and not
claimed as a regression of this run.**
`test_check_provenance_on_the_committed_tree_does_not_re_derive` asserts
`n_do_not_re_derive == len(PROVENANCE_SOURCES) == 4`; the measured value is
`3`, because the `state/evaluation.json` pointer
`mapping_free_recall_falsifier.product_mount_head` is **ABSENT** — the key does
not exist — both before (`HEAD~1`) and after this run's commit, and this run's
commit touched **none** of the four `PROVENANCE_SOURCES` files
(`git show --stat HEAD` lists only the nine run-47323519861 paths). Three
sources record `577efeb8…` against live mount head `7be4480e…` (mismatch) and
one is absent, so `3 != 4` holds independently of anything this lane did. The
test file itself is unchanged since run `39231573047`.

**Clobber control (F-3B append-only).**
`test_disclosure_provenance_crosscheck.py::TestMountEndToEnd::
test_full_run_reproduces_the_committed_record` writes its live re-exec output
over `results/evaluation/disclosure_provenance_crosscheck/
test_local_reexec.json` as a side effect (run `39516448683`'s record). The
runner therefore re-homes that output under **this** run id at
`results/evaluation/disclosure_provenance_crosscheck/
47323519861_local_reexec.json` and immediately restores the historical file to
its committed bytes, proving `restored_sha256 ==
committed_bytes_sha256 ==
07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14baf5c9024fbd3ca0`. The
re-homed re-exec reproduces the committed record: verdict
`VERDICT_DISCLOSURE_PROVENANCE_VERIFIED_ZERO_DIVERGENCE`, `exit_code 0`,
`n_divergent 0`.

**State / gates after the addendum.**
`evaluation/state_update_47323519861_addendum.py` (idempotent, additive-only;
each ref is indexed only once its file exists so every `evidence_ref`
resolves) indexes this addendum's five paths in both state files —
`evidence_refs_n` `335 → 340` (root) and `242 → 247` (lane): the runner
script, the addendum script, the suite-reuse artifact, the re-homed re-exec
and the post-addendum gate. It adds the
`reused_tests_multiling_prov_47323519861` block. No key, ref, flag or
`next_recommendation` text is removed or changed; `accepted_run_id` stays
`40258497460` and every posture flag stays `false`. The state-integrity gate
is written to the **new** append-only artifact
`results/evaluation/state_integrity_gate/47323519861_post_addendum.json`
(the original `47323519861.json` is not touched), generated after the final
indexing so its recorded counts match the committed state: `ALL_CHECKS_PASS`,
11/11 checks, `failed_checks=[]`, root `340/340`, lane `247/247`.

**Ordered work is unchanged by this addendum:** item (1) discharged; item (2)
still `NOT_YET_DISCRIMINATING` (product head still `7be4480e` =
`origin/lab/product` tip, frozen family still 14/15); item (3) standing
falsification kept and not re-run; item (4) not quoted here, so not re-derived;
item (5) honoured — no frozen bench, D2 profile or bypass diagnosis was
re-derived, and no universal-174k benchmark was run. Claim ceiling unchanged.

```bash
# addendum reproduction (offline; these suites make no network call)
PYTHONPATH=$PWD:/tmp/lex_accepted/product \
  python evaluation/run_reused_multiling_prov_tests_47323519861.py
# -> results/evaluation/orchestration/47323519861_reused_tests_multiling_prov.json
#    totals: executed 72, passed 71, failed 1 (expected pre-existing)

python evaluation/state_update_47323519861_addendum.py     # idempotent
PYTHONPATH=$PWD:/tmp/lex_accepted/product python evaluation/state_integrity_gate.py \
  --run-id 47323519861 \
  --out results/evaluation/state_integrity_gate/47323519861_post_addendum.json
# -> ALL_CHECKS_PASS, 11/11, failed_checks=[]
```
