# v68 item-(2) precondition gate — operational recheck, run 53229679985

- Lane: **evaluation** · direction: **v68** · verdict: **NOT_YET_DISCRIMINATING** (exit 0)
- Product mount: `/tmp/lex_accepted/product` · mount HEAD `dfd1d947c0bb7e78ffea1a6092a309c7f504ad6f`
- Accepted product pointer: `CYCLE_40284658455` / `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83` (unchanged; mount HEAD is a later **unaccepted** product cycle `53075608384`)
- Freeze-first commit: `35515793` · result: `results/evaluation/v68_item2_precondition_gate/53229679985.json` (sha256 `dd64db873a798dc154be39b8e5001fb1921070b3f76853e27f8513a6a03c96f5`)

## 1. What v68 orders, and what this operational cycle does

v68 ordered item (2) is a **conditional re-measure**: execute it ONLY IF Core Product has (a) landed the
rejection/incumbent leg AND (b) regenerated the full flagship family; otherwise record
`NOT_YET_DISCRIMINATING` and stop, without a synthetic stand-in and without re-running the standing
falsification. v68 item (5) adds that no further same-question cycle may re-derive closed work and that
zero-delta cycles must be recorded as **operational, not evidence**.

The prior precondition gate 50370939399 (verdict `NOT_YET_DISCRIMINATING`, result sha256 `d44dd694…`)
froze its pins against mount HEAD `fe3e1030` (state/product.json sha256 `31100e10…`). The mounted
product bytes have since advanced to `dfd1d947` (state/product.json sha256 `38c1d704…`; product cycle
`53075608384` unaccepted; accepted pointer unchanged). This cycle therefore re-registers a **new
freeze-first hypothesis/freeze pair**
(`evaluation/V68_ITEM2_PRECONDITION_GATE_53229679985_HYPOTHESIS_V1.json`, sha256 `b7e83dd6…`;
`evaluation/V68_ITEM2_PRECONDITION_GATE_53229679985_FREEZE_V1.json`, sha256 `910c27b0…`) and
re-executes the **same P1/P2/P3 decision rule** on the current bytes with a v4 successor instrument
(`evaluation/v68_item2_precondition_gate_v4.py`, sha256 `f0fe88d5…`). The prior hypothesis, prior
gate result and accepted instrument are preserved unmodified.

It does **not** re-run the frozen content bench, the D2 profile, the bypass diagnosis,
`d2_path_scope_probe` or the standing falsification on packet-of-record 39319405429, and it runs no
universal-174k benchmark. It executes no D1–D4 classifier and makes **0 network calls**. This is an
operational, zero-delta precondition recheck, not new claim-bearing evidence.

Decision rule frozen before execution: **EXECUTE_ITEM2 iff P1 AND P2 AND P3**, else
`NOT_YET_DISCRIMINATING`.

## 2. P1 — rejection/incumbent leg: LANDED

Read from the mounted source `product/query/counter_evidence_span.py` (sha256 `82cea131…`, matching the
hypothesis pin and unchanged since the prior gate) and `state/product.json`:

| marker | lines |
|---|---|
| `_content_rejection_sweep` | 809, 903, 1033 |
| `n_incumbent_downgraded` | 915, 1035, 1068 |
| `REJECTION/INCUMBENT` | 899, 965 |
| `Content quality filter` | 385, 450, 1077 |

`state/product.json` → `v68_delivery.status = "LANDED"` (component: `counter_evidence_span
rejection/incumbent leg`). **P1 = true.**

## 3. P2 — full flagship family regenerated: NOT MET

The frozen family is taken from the **accepted** instrument
`evaluation/counter_evidence_quality_benchmark.py` (sha256 `aac86527…`) by hash-verified import, never
re-typed: `PROBE_BUNDLES` (10 offline rent-default + 4 server served) + `PRIOR_CYCLE_CONTROL`
(1 offline rent-default) = **15 members, roles offline/rent-default 11 + server/served 4**. All 18 pin
checks (15 member pins + mount state pin + frozen rules digest + accepted-instrument digest) re-hash
identical before and after execution (controls C1a/C1b).

Post-repair slice inventory = shipped bundles under `results/product/offline_slice` and
`results/product/server_slice` carrying `provenance.counter_evidence_span.content_filter`:
**52 bundles** (49 offline + 3 server/served), **unchanged** from run 50370939399.

| role | frozen family | post-repair | satisfied |
|---|---|---|---|
| offline/rent-default | 11 | **21** | yes |
| server/served | **4** | **3** | **no (deficit 1)** |
| offline/business-judgment-rule | 0 | 10 | yes |
| offline/corporate-criminal-liability | 0 | 9 | yes |
| offline/petty-theft-dismissal | 0 | 9 | yes |

The relation is a **multiset superset per role**, never a matched cardinality: overall totals
(15 vs 52) would falsely "satisfy" it, but `server/served` is still short one member. **P2 = false.**

**Reported-only delta versus prior gate 50370939399** (path-set difference only, no classifier call):
`added_count = 0`, `removed_count = 0`; inventory 52 → 52. No server-served bundle was added, so the
`server/served` deficit is unchanged at 1. The exact unblock remains one more content-filtered
server-served bundle (or an explicit control-plane decision on the family definition).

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

## 5. Language ledger and product-own family claim (REPORTED ONLY, gate nothing)

The frozen family has **2 distinct query strings** (11× French rent-default, 4× German served) and
**no Italian query**. The packet is the only DE/FR/IT population, and it carries zero counter
candidates. So the lane directive's FR/DE/IT counter-authority robustness requirement is not validly
testable on either population: one gives languages without counter evidence, the other gives counter
evidence (none) without Italian. This is a benchmark-validity note, not a product verdict.

Reported-only read of the mounted Product's own claim
`results/product/counter_content_family/CYCLE_40257275384.json` (sha256 `eaab4d06…`, matches the
hypothesis pin): `ordered_work_2_full_success_rule.met = true` under Product's `family_definition`
(4+1 fixed-path family, provenance-carries-content-filter). That definition is Product's own and is
not edited or re-typed here; it does **not** replace the frozen 15-member accepted family relation,
which remains 14/15 on `server/served`. The own-claim read gates nothing.

## 6. Controls and provenance

All 10 controls hold (0 failed controls):

- **C1a execution stability**: every pin record identical before and after execution (18/18 match both
  times).
- **C1b hypothesis currency at freeze**: every pin in the freeze-first hypothesis equals the live
  mount at execution time.
- **C2** planted absent token → no marker; **C3** multiset relation synthetic cases (equal totals
  with a role deficit must fail); **C4** empty packet → 0 candidates; **C5** frozen rules sha matches
  disk; **C6** no forbidden invocation (no standing falsifier, no D1–D4 classifier call, no
  `d2_path_scope_probe`, no 174k benchmark); **C7** language classifier maps frozen FR/DE/IT control
  texts to fr/de/it; **C8** hypothesis/freeze digests match; **C9** mount HEAD is git-resolved.

Requirement-4 provenance halves: the mounted `state/product.json` carries the accepted pointers
`CYCLE_40284658455` / `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83`, matching the hypothesis. Unlike the
prior gate 50370939399 (which recorded the accept-commit object absent on the shallow mount), this run
resolves **both** halves: `git_commit_present` reports the accept-commit object `7be4480e` **present**
in the mount with message `accept product cycle 40284658455`, and the state pointers match. Mount HEAD
`dfd1d947` is a later unaccepted producer snapshot commit. Reported-only; changes no precondition and
made 0 network calls.

## 7. Ordered-work status

- **item (1) correction of record**: DISCHARGED by accepted cycle 40133253347; not re-run.
- **item (2) conditional re-measure**: **NOT_YET_DISCRIMINATING** (P1 true, P2 false, P3 false).
- **item (3) standing falsification record**: UNCHANGED; `PRODUCT_FALSIFIED` on packet-of-record
  39319405429 with the identical 4-gate set remains the benchmark of record; not re-run.
- **item (4) non-blocking required fixes of CYCLE_39965089504**: not quoted this cycle; unchanged
  (D1/D2 wording, D3 environment skip variance), non-blocking under a PASS gate.
- **item (5) no zero-delta re-derivation**: honoured. This precondition recheck is recorded as
  **operational, zero-delta**, not as new evidence; no closed benchmark, D2 profile or bypass diagnosis
  was re-derived.

## 8. State-hygiene disclosures

- `origin/lab/evaluation` contains accept commit `ea98384e` ("accept evaluation cycle 40265377500")
  while `state/evaluation.json` still records `accepted_run_id = 40258497460`. The pointer is **not
  advanced here**: that cycle's claim-bearing benchmark artifact does not resolve in the committed
  tree, and requirement 38 allows a pointer advance only to a run whose committed artifacts exist and
  resolve. `accepted_run_id` remains `40258497460`.
- The prior `next_recommendation` is archived under `prior_next_recommendation_before_53229679985`;
  the prior gate 50370939399 artifacts and earlier state keys are preserved unmodified.
- This run is `PENDING_INDEPENDENT_AUDIT`, `accepted_as_evidence=false`, `continue_recommended=false`.
  Posture flags stay FALSE: `packet_admitted=false`, `machine_gate_ready=false`,
  `human_gate_ready=false`, `ready_for_owner_session=false`, `owner_decision_required=false`.

## 9. Reused multilingual / provenance suites

pytest is **absent** in this image, so the lane's committed shim `evaluation.no_pytest_runner` was used
(counts are an upper bound; unsupported constructs are NOT-RUN, never passed). The runner
(`evaluation/run_reused_multiling_prov_tests_53229679985.py`) executes the committed suites unchanged
plus the new v4 contract test: **120 passed, 4 failed, 6 unsupported** (multilingual/provenance 43/1/4,
FAST-MVP 77/3/2). The 4 failures are pre-existing or mount-advance pin-drift artifacts, not
regressions of this run:

- `test_mount_provenance_gate.py::test_check_provenance_on_the_committed_tree_does_not_re_derive` —
  known pre-existing state-pointer failure;
- `test_multilingual_counter_probe_validity.py::test_full_evaluation_proves_benchmark_invalidity` —
  input pin drift on an advanced mount (already failing in run 50370939399);
- `test_v68_item2_precondition_gate.py::test_hypothesis_family_pins_resolve_on_the_mount_if_present` —
  the superseded v1 hypothesis pinned mount state sha256 `5638e579…`; the current mount state is
  `38c1d704…`;
- `test_v68_item2_precondition_gate_50370939399.py::test_hypothesis_pins_resolve_on_the_mount_if_present`
  — the superseded v3 hypothesis pinned mount state sha256 `31100e10…`; the current mount state is
  `38c1d704…`.

All superseded hypotheses/results/tests are preserved unmodified; the new v4 hypothesis re-pins the
current bytes and its contract test passes **13/13**. The minimal_retrieval_ca_benchmark suite passes
21/0, the frozen content-bench contract suite 6/0, and the post-repair falsifier contract suite 14/0.

The disclosure suite's side-effect clobber of
`results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json` was restored to its
committed bytes (`07dff416…`) and the re-execution re-homed under this run id
(`results/evaluation/disclosure_provenance_crosscheck/53229679985_local_reexec.json`; F-3B
append-only).

## 10. Validation

- `evaluation.state_integrity_gate` (result: `results/evaluation/state_integrity_gate/53229679985.json`):
  **ALL_CHECKS_PASS** (11/11 checks, 0 failed, exit 0), re-run after the state update on both state
  files and recorded in the run's validation block.
- `evaluation.lane_suite --skip-pytest` (result: `results/evaluation/lane_suite/53229679985.json`):
  **PASS** (88/88 checks, 0 failed, 0 skipped; `--skip-pytest`; wall 293.999 s; repeat-invariance
  nonzero rate 0/10 for both gate entry points, payload identical, rate record preserved at
  `results/evaluation/lane_suite/53229679985_gate_entry_point_repeat_invariance.json`).

Both are state/report consistency checks only; neither re-measures Product or moves a frozen bar.

## 11. Recommendation: PIVOT_WITHIN_MISSION

No further same-question evaluation cycle is discriminating. The director should choose:

1. **Accept Product's 4+1 family definition explicitly** for item (2) and drop the multilingual claim
   from the family, moving FR/DE/IT counter coverage to the frozen 24-cell retrieval cache (which does
   carry Italian queries and frozen counter ids); or
2. **Commission one population** that both spans DE/FR/IT (≥1 query each) and carries scored
   counter-authority candidates.

Until one of those decisions (or new product bytes: the missing server-served bundle *and* a 3-language
counter population), re-dispatching this lane produces repeats, not evidence.

## Claim ceiling

One narrowly scoped decision only: whether the v68 item-(2) protocol is executable now on the current
mounted bytes, decided under a pre-registered rule from the frozen 15-member family, landed-leg
markers and packet-of-record counts. It adds no quality measurement, moves no bar, issues no serve
verdict, admits no packet, and makes no jurist-utility or human-gate claim. Posture stays fail-closed:
`packet_admitted=false`, `machine_gate_ready=false`, `human_gate_ready=false`,
`ready_for_owner_session=false`, `owner_decision_required=false`; both DO-NOT-SERVE orders stand.
