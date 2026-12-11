# v68 item-(2) precondition gate — run 48875118218

- Lane: **evaluation** · direction: **v68** · verdict: **NOT_YET_DISCRIMINATING** (exit 0)
- Product mount: `/tmp/lex_accepted/product` · mount HEAD `b8190ef9d6fa76645ffdac62c8b0eecb6ea6fd50`
- Accepted product pointer: `CYCLE_40284658455` / `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83`
- Freeze-first commit: `f758b013` · result: `results/evaluation/v68_item2_precondition_gate/48875118218.json` (sha256 `3aa902ae…`)

## 1. What v68 orders, and what this cycle may do

v68 ordered item (2) is a **conditional re-measure**: execute it ONLY IF Core Product has (a) landed the
rejection/incumbent leg AND (b) regenerated the full flagship family; otherwise record
`NOT_YET_DISCRIMINATING` and stop, without a synthetic stand-in and without re-running the standing
falsification. This cycle therefore executes the **precondition gate itself** and nothing else. It does
not re-run the 51-bundle content bench, the D2 profile, the bypass diagnosis, `d2_path_scope_probe` or
the standing falsification, and runs no universal-174k benchmark.

The decision rule was frozen before execution (`evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json`,
sha256 `116230f0…`): **EXECUTE_ITEM2 iff P1 AND P2 AND P3**, else `NOT_YET_DISCRIMINATING`.

## 2. P1 — rejection/incumbent leg: LANDED

Read from the mounted source `product/query/counter_evidence_span.py` (sha256 `82cea131…`, matching the
hypothesis pin) and `state/product.json`:

| marker | lines |
|---|---|
| `_content_rejection_sweep` | 809, 903, 1033 |
| `n_incumbent_downgraded` | 915, 1035, 1068 |
| `REJECTION/INCUMBENT` | 899, 965 |
| `Content quality filter` | 385, 450, 1077 |

`state/product.json` → `v68_delivery.status = "LANDED"` (component: counter_evidence_span
rejection/incumbent leg). **P1 = true.**

## 3. P2 — full flagship family regenerated: NOT MET

The frozen family is taken from the **accepted** instrument
`evaluation/counter_evidence_quality_benchmark.py` (sha256 `aac86527…`) by hash-verified import, never
re-typed: `PROBE_BUNDLES` (10 offline rent-default + 4 server served) + `PRIOR_CYCLE_CONTROL` (1 offline
rent-default) = **15 members, roles offline/rent-default 11 + server/served 4**. All 15 member pins
re-hash identical before and after execution (control C1).

Post-repair population = shipped bundles carrying `provenance.counter_evidence_span.content_filter`:

| role | frozen family | post-repair | satisfied |
|---|---|---|---|
| offline/rent-default | 11 | 20 | yes |
| server/served | **4** | **3** | **no (deficit 1)** |
| offline/business-judgment-rule | 0 | 10 | yes |
| offline/corporate-criminal-liability | 0 | 9 | yes |
| offline/petty-theft-dismissal | 0 | 9 | yes |

The relation is a **multiset superset per role**, never a matched cardinality: overall totals
(15 vs 51) would falsely "satisfy" it, but `server/served` is short one member. **P2 = false.**
The exact unblock is one more content-filtered server-served bundle (or an explicit control-plane
decision on the family definition).

## 4. P3 — packet-of-record 39319405429: VACUOUS

Frozen scored statuses from `RULES_LABEL.json` (sha256 `4457e971…`, unchanged): `candidate-contrary`,
`candidate-limiting`, `contrary_or_exception`, `limiting`.

| bundle | query lang | decisions | scored counter candidates | verified scored |
|---|---|---|---|---|
| de-kapitalverletzung | de | 182 | 0 | 0 |
| fr-bail-entretien | fr | 185 | 0 | 0 |
| it-responsabilita-medica | it | 179 | 0 | 0 |

**P3 = false** (`VACUOUS_NO_COUNTER_CANDIDATES`). The packet cannot yield a counter-authority content
verdict regardless of family definition.

## 5. Language ledger (REPORTED ONLY, gates nothing)

The frozen family has **2 distinct query strings** (11× French rent-default, 4× German served) and
**no Italian query**. The packet is the only DE/FR/IT population, and it carries zero counter
candidates. So the lane directive's FR/DE/IT counter-authority robustness requirement is not validly
testable on either population: one gives languages without counter evidence, the other gives counter
evidence (none) without Italian. This is a benchmark-validity note, not a product verdict.

## 6. Controls

All 9 controls hold: C1 family/mount/rules/instrument pins identical before and after; C2 planted
absent token → no marker; C3 multiset relation synthetic cases (equal totals with a role deficit must
fail); C4 empty packet → 0 candidates; C5 frozen rules sha; C6 no forbidden invocation (no standing
falsifier, no D1–D4 classifier call, no `d2_path_scope_probe`, no 174k benchmark); C7 language
classifier on frozen texts; C8 hypothesis/freeze pins; C9 mount head git-resolved.

## 7. Ordered-work status

- **item (1) correction of record**: DISCHARGED by accepted cycle 40133253347; not re-run.
- **item (2) conditional re-measure**: **NOT_YET_DISCRIMINATING** (P1 true, P2 false, P3 false).
- **item (3) standing falsification record**: UNCHANGED; `PRODUCT_FALSIFIED` on packet-of-record
  39319405429 with the identical 4-gate set remains the benchmark of record; not re-run.
- **item (4) non-blocking required fixes of CYCLE_39965089504**: not quoted this cycle; unchanged
  (D1/D2 wording, D3 environment skip variance), non-blocking under a PASS gate.
- **item (5) no zero-delta re-derivation**: honoured.

## 8. State-hygiene disclosure

`origin/lab/evaluation` contains accept commit `ea98384e` ("accept evaluation cycle 40265377500") while
`state/evaluation.json` still records `accepted_run_id = 40258497460`. The pointer is **not advanced
here**: that cycle's claim-bearing benchmark artifact does not resolve in the committed tree (the
committed `test_40265377500.json` is a scratch/test record), and requirement 38 allows a pointer
advance only to a run whose committed artifacts exist and resolve. Disclosed, not silently repaired.

## 9. Recommendation: PIVOT_WITHIN_MISSION

No further same-question evaluation cycle is discriminating. The director should choose:

1. **Accept Product's 4+1 family definition explicitly** for item (2) and drop the multilingual claim
   from the family, moving FR/DE/IT counter coverage to the frozen 24-cell retrieval cache (which does
   carry Italian queries and frozen counter ids); or
2. **Commission one population** that both spans DE/FR/IT (≥1 query each) and carries scored
   counter-authority candidates.

Until one of those decisions (or new product bytes: the missing server-served bundle *and* a
3-language counter population), re-dispatching this lane produces repeats, not evidence.

## 10. Reused multilingual / provenance suites

pytest is **absent** in this image, so the lane's committed shim `evaluation.no_pytest_runner` was used
(counts are an upper bound; unsupported constructs are NOT-RUN, never passed). Totals: **96 passed,
3 failed, 6 unsupported**. The 3 failures are pre-existing and not regressions of this run:

- `test_mount_provenance_gate.py::test_check_provenance_on_the_committed_tree_does_not_re_derive` —
  known pre-existing state-pointer failure;
- `test_minimal_retrieval_ca_benchmark.py` (2 assertions) — historical commit-provenance drift
  (`0821c428` vs `b1015e7b` / `c9d97b50`), files untouched by this run;
- `test_multilingual_counter_probe_validity.py` (1 assertion) — input pin drift because the mount
  advanced from the pending probe's `de704d48` to `b8190ef9`.

The disclosure suite's side-effect clobber of
`results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json` was restored to its
committed bytes (`07dff416…`) and the re-execution re-homed under this run id (F-3B append-only).

## 11. Post-freeze amendment (disclosed)

The first gate execution returned `INTEGRITY_FAILURE` (exit 2) because control C8 read
`freeze.hypothesis_sha256` while the freeze nests the digest at `freeze.hypothesis.sha256`; the
hypothesis digest itself matched exactly. The instrument was fixed to read either layout and the
failure record is preserved at
`results/evaluation/v68_item2_precondition_gate/48875118218_first_execution_integrity_failure.json`
(sha256 `e761206b…`). No measured quantity, rule, population or control semantics changed
(`..._FREEZE_V1_1_AMENDMENT.json`, sha256 `0289143d…`). A record before the shallow-fetch deepening
(`48875118218_before_deepen.json`, sha256 `e0acfe7b…`) is also preserved; the final record differs only
in the now-resolvable accept-commit provenance, timestamp and elapsed time.

## Claim ceiling

One narrowly scoped decision only: whether the v68 item-(2) protocol is executable now, decided under a
pre-registered rule from committed accepted artifacts. It adds no quality measurement, moves no bar,
issues no serve verdict, admits no packet, and makes no jurist-utility or human-gate claim.
Posture stays fail-closed: `packet_admitted=false`, `machine_gate_ready=false`,
`human_gate_ready=false`, `ready_for_owner_session=false`, `owner_decision_required=false`; both
DO-NOT-SERVE orders stand.
