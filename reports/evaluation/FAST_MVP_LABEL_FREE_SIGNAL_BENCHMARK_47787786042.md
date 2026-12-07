# FAST-MVP label-free protection-signal benchmark — run 47787786042

**Lane:** evaluation · **Direction:** v68 · **Mode:** FAST MVP (offline, network_calls=0)
**Verdict:** `LABEL_FREE_SIGNAL_INSUFFICIENT_AT_BUDGET` (exit 1)
**Controls:** 12/13 blocking controls pass; the one non-passing control is C8,
`REPORTED_ONLY` (frozen-cache duplicate cores, identical for every arm).
`failed_controls=[]`.
**Claim-bearing run:** `47787786042` · **Audit:** `PENDING_INDEPENDENT_AUDIT`
(`accepted_as_evidence=false`)
**Product mount:** `/tmp/lex_accepted/product` @
`7d92530c1495822c3c7adc068409ac8f3f619480` (the same accepted head the
committed `47728627507` RRF cycle used).

---

## 1. The question this cycle had to answer

Cycle `47728627507` (PENDING audit) measured reciprocal rank fusion (RRF) of the
two independently reranked channel heads and returned `RRF_INSUFFICIENT_AT_BUDGET`.
Its own `next_recommendation` says a further same-family RRF re-run is
non-discriminating and that a next cycle is justified **only** if it
pre-registers a genuinely new **label-free** importance signal (e.g. a
per-channel rank-margin or cross-lingual-agreement score) on the same cache.

This cycle is that measurement. It pre-registers a small fixed family of
**label-free, rank-only protection signals** that splice selected single-channel
ids ahead of the RRF fill and asks, at the **same** k=20 budget:

> Does any frozen label-free signal recover, on every question, every frozen
> known counter authority the dedicated counter channel C reached alone, while
> also preserving every frozen known counter and relevant authority the baseline
> channel B reached?

The protection rules receive **only** the two reranked id orders and an integer
budget. No ground-truth id, counter label, language label, similarity threshold
or per-question parameter enters any rule (control C13 and a unit test verify the
function signatures).

## 2. What was frozen before execution

Freeze-first commit `6106476d`.

* Hypothesis `evaluation/FAST_MVP_LABEL_FREE_SIGNAL_47787786042_HYPOTHESIS_V1.json`
  sha256 `439be9836e69fea1f5489db2ed0150058d2e84efe424bab4887da84f485ba5cb`.
* Freeze record `evaluation/FAST_MVP_LABEL_FREE_SIGNAL_47787786042_FREEZE_V1.json`
  (sha256 `daef91957c9e28e2e80eced875307d8d9acd11a07c359394ff49a36614d2dccd`).
* Instrument `evaluation/fast_mvp_label_free_signal_benchmark.py`
  sha256 `c0ce3659fb4f2b1c46aeaa4e32bfc90db707d89be28c503ac038e02872b59ede`.
* Contract tests `tests/evaluation/test_fast_mvp_label_free_signal_benchmark.py`
  — **12/12 pass**.
* Imported dependency pinned: `evaluation/fast_mvp_rank_fusion_benchmark.py`
  sha256 `97a130061c689e3b0d457a41515933210108c6b639b6bdb274a7882ff2a10e04`
  (`rrf_ids` is reused unchanged; RRF is only the **fill** behind the protected
  head, never re-tuned).

**Population.** The same 4 frozen questions × baseline|counter × fr|de|it = 24
cached OpenCaseLaw cells; 28 frozen `known_counter_ids` and 9 frozen
`authority_ids`. Frozen spec
`evaluation/retrieval_gate/frozen_retrieval_benchmark.json` sha256
`187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72`; cache
manifest `8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047`.
Label soundness is not re-verified.

**Pre-freeze disclosure (verbatim in the freeze record).** Before freezing we
inspected only the frozen pool structure, the GT ids' OCL raw and
shipped-reranker ranks, the committed B/C reach unions of
`47292473016`/`47728627507`, and the position of GT ids inside the candidate
priority orderings (a rank-only population fact). No arm reach, recover/noharm
outcome or success flag was computed before the freeze.

## 3. Frozen arms

Let `B` = shipped-reranker order of the baseline cell, `C` = shipped-reranker
order of the counter cell, both at k=20. Let
`b_single` = B[:20] ids absent from C[:20], `c_single` = C[:20] ids absent from
B[:20], `agreement` = B[:20] ∩ C[:20], all unique by alnum core. The final arm
is always `first_k(priority + RRF(B,C); rrf_k=60)`.

| arm | protected head (before RRF fill) |
|---|---|
| `AGREE_ALT` | agreement, then `alternate(b_single, c_single)` — parameter-free |
| `FLOOR_B12_C8` | `b_single[:12]`, then `c_single[:8]` |
| `FLOOR_B8_C12` | `b_single[:8]`, then `c_single[:12]` |
| `FLOOR_B10_C10` | `b_single[:10]`, then `c_single[:10]` |
| `AGREE_FLOOR_B10_C10` | agreement, then `b_single[:10]`, then `c_single[:10]` |

**Metric.** Reach = union over fr/de/it of frozen GT ids in the first k=20
positions, scored with the accepted `reach_and_present` row-core helper.
`success = recover_counter AND noharm_counter AND noharm_relevant` on every
question — the **same conjunctive rule as the RRF cycle**, so the two cycles are
directly comparable. The family succeeds iff at least one frozen arm succeeds.

## 4. Result

**No frozen label-free arm succeeds on all four questions at k=20 →
`LABEL_FREE_SIGNAL_INSUFFICIENT_AT_BUDGET`.**

Best arm (parameter-free `AGREE_ALT`):

| question | recover (vs C) | noharm counter (vs B) | noharm relevant (vs B) | missing id |
|---|---|---|---|---|
| corporate-criminal-liability | ✅ | ✅ | ✅ | — |
| business-judgment-rule | ✅ | ✅ | ✅ | — |
| rent-default | ❌ | ✅ | ✅ | C only: `zh_mietgericht_MB170006-L` |
| petty-theft-dismissal | ✅ | ❌ | ✅ | B only: `ar_gerichte_KG_ARGVP_2005_3462` |

`AGREE_ALT` is exactly two single-channel German ids short of success, on two
different questions: one **counter-channel-only** id buried on rent-default and
one **baseline-only** id buried on petty-theft-dismissal. The four floor arms do
worse because a fixed single-channel quota displaces the multi-channel
(agreement) ids that carry most of the reach (e.g. `bge_BGE_146_IV_68`,
`so_gerichte_ZZ.1990.7`, `zh_handelsgericht_HG120149`). `AGREE_FLOOR_B10_C10`
recovers+covers business and petty but misses the deep C-only id
`so_gerichte_BKBES.2026.74` (corporate) and `zh_mietgericht_MB170006-L`
(rent-default).

Per-arm success at k=20 (`recover_and_noharm_relevant` is the REPORTED-ONLY
relaxation that drops the baseline channel's incidental counter reach):

| arm | success | recover | noharm | recover ∧ noharm_relevant (reported-only) |
|---|---|---|---|---|
| `AGREE_ALT` | ❌ | ❌ | ❌ | ❌ |
| `FLOOR_B12_C8` | ❌ | ❌ | ❌ | ❌ |
| `FLOOR_B8_C12` | ❌ | ❌ | ❌ | ❌ |
| `FLOOR_B10_C10` | ❌ | ❌ | ❌ | ❌ |
| `AGREE_FLOOR_B10_C10` | ❌ | ❌ | ✅ | ❌ |

## 5. The actionable boundary: budget, not signal

REPORTED-ONLY, never the headline: recomputing the **same parameter-free
`AGREE_ALT`** signal at a wider budget succeeds on **all four questions** at
k=30 and k=40:

| k | success (recover ∧ noharm, all 4) |
|---|---|
| 20 | ❌ |
| 30 | ✅ |
| 40 | ✅ |

So the frozen union of required ids fits inside a 30-item list: the loss at
k=20 is a **list-budget** boundary, not a missing importance signal. At the
shipped budget a free rank-only signal cannot protect both single-channel German
ids without sacrificing a multi-channel id; at k≈30 it can. This is a concrete
product lever (widen the served list / evidence pack) rather than a request for a
paid or learned importance model. It is reported only and does not move the
frozen k=20 verdict.

## 6. Controls

All blocking controls pass: C1 frozen-spec digest · C2 cache raw-sha rehash +
manifest · C3 non-vacuity (28 counter, 9 authority) · C4 determinism (two
replays, two reranker executions, two arm constructions identical) · C5 source
validity · C6 offline/no-network · C7 pins before/after · C9 metric liveness ·
C10 named-anchor presence (`ge_gerichte_CAPH_107_2004`, counter rank 22,
reported) · C11 B/C reach reproduction vs committed `47728627507` (8/8 arms ×
channels match) · C12 arm construction validity (≤k unique non-empty ids, all in
the merged pool) · C13 label-free purity (no protection function takes a
GT/label parameter). C8 duplicate-core check is `REPORTED_ONLY` and
non-blocking; `failed_controls=[]`.

The exact-id re-implementation of reach diverges from the accepted row-core
helper only on `bstger_BG.2016.5` (corporate/de, B and C; exact-only), identical
across arms and reported only.

## 7. Replication and provenance

* Primary result `results/evaluation/fast_mvp_label_free_signal_benchmark/47787786042.json`
  sha256 `0f237af122979f76b35878d2fe5e268fe21199965f59272a81a9df5ef6f64f6e`.
* Replication `.../47787786042_replication.json` sha256
  `8957af9292dbd8561a88a2fd400712ffe17f27e3551ce54a7bbffcd76234cc68`.
* Reproducibility `.../47787786042_REPRODUCIBILITY.json` sha256
  `a3fad812ecce4dbe68525f8b0e24c164e6e043cc39c965178dfe55fb52e64a4f`:
  `differing_keys=[]`, identical after stripping timing/environment/rehash
  fields.
* Reused multilingual/provenance + FAST-MVP contract suites (executed unchanged,
  including the new suite): **147 executed, 146 passed, 1 failed**. The single
  failure is the **pre-existing**
  `test_mount_provenance_gate.py::test_check_provenance_on_the_committed_tree_does_not_re_derive`
  (the root state lacks a `mapping_free_recall_falsifier.product_mount_head`
  pointer; this run touched no provenance source). The disclosure suite's
  in-place `test_local_reexec.json` was restored byte-identically
  (`07dff416…`) and the live output re-homed under
  `47787786042_local_reexec.json` per the F-3B append-only rule.

### 7a. Independent re-execution and post-restore verification (same run)

Everything in §4–§7 was re-executed from the committed freeze tree during this
producer session; nothing below was taken on trust from the first pass.

* **Benchmark reproduced.** A fresh
  `python -m evaluation.fast_mvp_label_free_signal_benchmark --run-id
  47787786042` into a scratch directory returned **exit 1** with
  `differing_keys=[]` against the committed primary artifact after the frozen
  strip of timing/environment/rehash fields (`compare_runs`), and the same for
  the committed replication. Verdict, arms, per-question outcomes and
  `failed_controls=[]` all reproduce.
* **Contract suite green.** `pytest -q
  tests/evaluation/test_fast_mvp_label_free_signal_benchmark.py` → **12
  passed**.
* **Reuse runner re-run.** `evaluation/run_reused_multiling_prov_tests_47787786042.py`
  re-run → the same **147 / 146 / 1** totals and the same single pre-existing
  `test_mount_provenance_gate.py` failure, and it again restored
  `test_local_reexec.json` to `07dff416…`.

**Defect found and repaired in-lane (recorded, not hidden).** A full-suite pass
at `2026-12-07T09:34:12Z` — run *after* the reuse runner's restore — clobbered
the historical `test_local_reexec.json` again, so on disk the file contradicted
the state's `restored_to_committed_bytes: true`. Disposition, under the F-3B
append-only rule and via the committed
`evaluation/state_update_47787786042_postrestore.py`:

1. the `09:34:12Z` bytes are **preserved verbatim**, nothing deleted, as
   `results/evaluation/disclosure_provenance_crosscheck/47787786042_local_reexec_second.json`
   (sha256 `c3029058…`);
2. `test_local_reexec.json` is **restored to the committed bytes** and the
   restoration is proven by re-hash — `07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14baf5c9024fbd3ca0`
   on disk, identical to `git show HEAD:…`, and re-asserted inside the state's
   `state_update_47787786042_postrestore.restored_sha256`;
3. the three artifacts proving it are appended to `evidence_refs` of both state
   files (368 → **373** in `state/evaluation.json`, 275 → **280** in
   `evaluation/state/evaluation.json`), and no key, ref or prior block was
   removed.

Post-restore gates, both re-executed after the repair:

| instrument | record | verdict |
|---|---|---|
| `evaluation/state_integrity_gate.py` | `results/evaluation/state_integrity_gate/47787786042_postrestore.json` | `ALL_CHECKS_PASS`, 11/11, `n_failed=0` (373/373 and 280/280) |
| `evaluation/nested_evidence_refs_guard.py` | `results/evaluation/orchestration/47787786042_nested_evidence_refs.json` | `NESTED_REFS_RESOLVED`, 373 top-level refs, 0 unresolved |

The earlier gate record `…/47787786042.json` (`ALL_CHECKS_PASS` at n=368) is
kept untouched as the measurement of the state as it stood before this repair;
it is superseded only for the ref count, not for any verdict.

### 7b. Two state-test failures observed — disclosed as PRE-EXISTING, not fixed

Running the state/f3b test family over this cycle's state edits surfaced two
failures. Neither was hidden, neither was "repaired" by editing a test:

| failing test | stale assertion |
|---|---|
| `test_state_preservation_guard.py::test_root_and_lane_state_carry_the_same_run_identity` | pins `accepted_run_id == 40159747851` and `github_run == "40258497460"` (string) |
| `test_f3b_record_adjudication.py::test_state_file_no_longer_claims_an_owner_decision_is_required` | reads `st["summary"]["owner_decision_required"]` (no `summary` key) and expects `continue_recommended is True` |

They are proven pre-existing by the committed instrument
`evaluation/run_preexisting_state_test_check_47787786042.py`, which runs the
same two node IDs in **ARM_A** (this producer worktree) and **ARM_B** (a
throwaway `git worktree --detach` of freeze head `6106476d`, i.e. the tree as
committed *before* this cycle's state edits). Result artifact
`results/evaluation/orchestration/47787786042_preexisting_state_test_failures.json`:

* verdict `PRE_EXISTING_FAILURES_CONFIRMED`, `exit_code=0`;
* ARM_A failed=2, ARM_B failed=2, the **same two node IDs**;
* `regressions_introduced_by_this_cycle=[]`;
* `no_test_edited=true`, `no_frozen_edit=true`.

The rest of the state/f3b family is green: **41 passed, 1 skipped, 2 failed**
across `test_state_integrity_gate.py`, `test_state_preservation_guard.py`,
`test_nested_evidence_refs_guard.py`, `test_f3b_restore_disposition.py` and
`test_f3b_record_adjudication.py`. Repairing the stale pins is a separate,
explicitly-reasoned edit to a preservation guard and is **not** done silently
here; the failures are recorded as evidence.

## 8. What this cycle does and does not claim

Establishes: on the frozen 4-question/24-cell population at k=20, **no**
pre-registered label-free rank-only protection signal recovers frozen counter
authority while preserving frozen baseline counter and relevant authority on
every question; the parameter-free agreement+alternate signal is two
single-channel German ids short on two questions; a fixed single-channel quota
is worse because it displaces multi-channel ids; and, reported only, the same
parameter-free signal clears every question at k=30.

Does **not** claim: live product behaviour, the actual live composition, absolute
retrieval quality/recall, answer correctness, label soundness, jurist/visual
utility, serving readiness, latency, or any live network property. No frozen
bar/rubric/threshold/predicate/verdict contract was edited; no universal-174k
benchmark was run; `network_calls=0`.

## 9. Next step

The composition family is now measured to a clean boundary: at the current k=20
a free rank-only signal cannot satisfy the conjunctive recover+noharm rule, but
the same signal satisfies it at k=30 on every question. The next move is a
**Product decision**, not another same-cache splice: either widen the served list
budget to ≈30 (cheapest, already measured to succeed on the frozen population),
or keep k=20 and accept one lost single-channel authority per query. A further
evaluation cycle that re-tunes RRF or re-splices the same two channel heads at
k=20 would be zero delta. This run is `PENDING_INDEPENDENT_AUDIT`;
`accepted_run_id` remains `40258497460`; `accepted_as_evidence=false`.

## 10. Reproduction

Non-destructive form (writes to a scratch directory; used for the independent
re-execution in §7a — it must report `differing_keys=[]` against the committed
primary artifact and exit 1):

```bash
mkdir -p /tmp/lex_repro
PYTHONPATH=$PWD:/tmp/lex_accepted/product \
  python -m evaluation.fast_mvp_label_free_signal_benchmark \
  --run-id 47787786042 \
  --out /tmp/lex_repro/47787786042.json \
  --replication-out /tmp/lex_repro/47787786042_replication.json   # exit 1 expected
PYTHONPATH=$PWD:/tmp/lex_accepted/product \
  python -m pytest -q tests/evaluation/test_fast_mvp_label_free_signal_benchmark.py   # 12 passed
```

In-place form (the command that produced the committed artifacts; note it
rewrites this run's own result files and re-clobbers-then-restores the
historical disclosure record — run it only when you intend to re-measure):

```bash
PYTHONPATH=$PWD:/tmp/lex_accepted/product \
  python -m evaluation.fast_mvp_label_free_signal_benchmark \
  --run-id 47787786042 \
  --out results/evaluation/fast_mvp_label_free_signal_benchmark/47787786042.json \
  --replication-out results/evaluation/fast_mvp_label_free_signal_benchmark/47787786042_replication.json
PYTHONPATH=$PWD:/tmp/lex_accepted/product \
  python evaluation/run_reused_multiling_prov_tests_47787786042.py
PYTHONPATH=$PWD:/tmp/lex_accepted/product \
  python evaluation/state_update_47787786042_postrestore.py
PYTHONPATH=$PWD:/tmp/lex_accepted/product \
  python evaluation/state_integrity_gate.py --run-id 47787786042 \
  --out results/evaluation/state_integrity_gate/47787786042_postrestore.json
PYTHONPATH=$PWD:/tmp/lex_accepted/product \
  python evaluation/nested_evidence_refs_guard.py --run-id 47787786042 \
  --out-dir results/evaluation/orchestration
PYTHONPATH=$PWD:/tmp/lex_accepted/product \
  python evaluation/run_preexisting_state_test_check_47787786042.py
```
