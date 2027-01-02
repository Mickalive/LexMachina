# v68 item-(2) precondition gate — operational recheck, run 53223212866

- Lane: **evaluation** · direction: **v68** · verdict: **NOT_YET_DISCRIMINATING** (exit 0)
- Product mount: `/tmp/lex_accepted/product` · mount HEAD `dfd1d947c0bb7e78ffea1a6092a309c7f504ad6f`
- Accepted product pointer: `CYCLE_40284658455` / `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83` (unchanged; mount HEAD is a later **unaccepted** product cycle `53075608384`)
- Freeze-first commit: `1aa5b547` · result: `results/evaluation/v68_item2_precondition_gate/53223212866.json` (sha256 `f95bf780889c2d725807fadfdbaa73687305c1e01963c79e17084832d3fa8cd9`)

## 1. What v68 orders, and what this operational cycle does

v68 ordered item (2) is a **conditional re-measure**: execute it ONLY IF Core Product has (a) landed the
rejection/incumbent leg AND (b) regenerated the full flagship family; otherwise record
`NOT_YET_DISCRIMINATING` and stop, without a synthetic stand-in and without re-running the standing
falsification. v68 item (5) adds that no further same-question cycle may re-derive closed work and that
zero-delta cycles must be recorded as **operational, not evidence**.

The prior precondition gate 50370939399 (verdict `NOT_YET_DISCRIMINATING`, result sha256 `d44dd694…`)
froze its pins against mount HEAD `fe3e1030` (state/product.json sha256 `31100e10…`; unaccepted product
cycle `48906470695`). The mounted product bytes have since advanced to `dfd1d947` (state/product.json
sha256 `38c1d704…`; product cycle `53075608384` unaccepted—answer-evidence display; accepted pointer
unchanged). This cycle therefore re-registers a **new freeze-first hypothesis/freeze pair**
(`evaluation/V68_ITEM2_PRECONDITION_GATE_53223212866_HYPOTHESIS_V1.json`, sha256 `f14ec8c4…`;
`evaluation/V68_ITEM2_PRECONDITION_GATE_53223212866_FREEZE_V1.json`, sha256 `bfb6714c…`) and
re-executes the **same P1/P2/P3 decision rule** on the current bytes with a v4 successor instrument
(`evaluation/v68_item2_precondition_gate_v4.py`, sha256 `db762e6c…`). The prior hypothesis, prior
gate results and accepted instrument are preserved unmodified.

The v4 instrument adds one reported-only field over v3: it explicitly inventories content-filtered
bundles under `results/product/live_cache_replay/` outside the flagship slices. It changes no decision
rule, no frozen family member, no packet check and no control threshold.

It does **not** re-run the frozen content bench, the D2 profile, the bypass diagnosis,
`d2_path_scope_probe` or the standing falsification on packet-of-record 39319405429, and it runs no
universal-174k benchmark. It executes no D1–D4 classifier and makes **0 network calls**. This is an
operational, zero-delta precondition recheck, not new claim-bearing evidence.

Decision rule frozen before execution: **EXECUTE_ITEM2 iff P1 AND P2 AND P3**, else
`NOT_YET_DISCRIMINATING`.

## 2. P1 — rejection/incumbent leg: LANDED

Read from the mounted source `product/query/counter_evidence_span.py` (sha256 `82cea131…`, matching the
hypothesis pin) and `state/product.json`:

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
(1 offline rent-default) = **15 members, roles offline/rent-default 11 + server/served 4**. All 15
member pins plus the mount state pin, frozen rules digest and accepted-instrument digest (18 pin checks)
re-hash identical before and after execution (controls C1a/C1b).

Post-repair flagship slice inventory = shipped bundles under `results/product/offline_slice` and
`results/product/server_slice` carrying `provenance.counter_evidence_span.content_filter`:
**52 bundles, path-identical to prior gate 50370939399** (`added_count = 0`, `removed_count = 0`).

| role | frozen family | post-repair | satisfied |
|---|---|---|---|
| offline/rent-default | 11 | **21** | yes |
| server/served | **4** | **3** | **no (deficit 1)** |
| offline/business-judgment-rule | 0 | 10 | yes |
| offline/corporate-criminal-liability | 0 | 9 | yes |
| offline/petty-theft-dismissal | 0 | 9 | yes |

The relation is a **multiset superset per role**, never a matched cardinality: overall totals
(15 vs 52) would falsely "satisfy" it, but `server/served` is still short one member. **P2 = false.**

**Reported-only delta and mount-advance context** (path-set difference only, no classifier call):
mount advanced `fe3e1030 → dfd1d947` (product cycle `48906470695 → 53075608384`, unaccepted), with
**0 added and 0 removed** flagship bundles. The two content-filtered `results/product/live_cache_replay/
CYCLE_*/rent-default-live-cache.bundle.json` bundles reported by v4 are unchanged and remain outside
the flagship slices (not counted in P2; roles `offline/rent-default-live-cache`). No server-served
bundle was added.

The exact unblock remains one more content-filtered server-served bundle (or an explicit control-plane
decision on the family definition).

## 4. P3 — packet-of-record 39319405429: VACUOUS

Frozen scored statuses from `RULES_LABEL.json` (sha256 `4457e971…`, unchanged): `candidate-contrary`,
`candidate-limiting`, `contrary_or_exception`, `limiting`. Packet bundle pins unchanged.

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
`CYCLE_40284658455` / `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83`, matching the hypothesis. The
`/tmp/lex_accepted/product` mount is shallow depth 1, so the accepted commit object `7be4480e` is
**not present offline** (`accept_commit_object_present=false`); mount HEAD `dfd1d947` is a later
unaccepted producer commit. This is disclosed rather than hidden, and no network call was made to
deepen the mount. It changes no precondition.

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

- `origin/lab/evaluation` carries accept commit `ea98384e` ("accept evaluation cycle 40265377500")
  while `state/evaluation.json` still records `accepted_run_id = 40258497460`. The pointer is **not
  advanced here**: that cycle's claim-bearing benchmark artifact does not resolve in the committed
  tree, and requirement 38 allows a pointer advance only to a run whose committed artifacts exist and
  resolve. `accepted_run_id` remains `40258497460`.
- The prior `next_recommendation` is archived under `prior_next_recommendation_before_53223212866`;
  the prior gate 50370939399 artifacts and earlier state keys are preserved unmodified.
- This run is `PENDING_INDEPENDENT_AUDIT`, `accepted_as_evidence=false`, `continue_recommended=false`.
  Posture flags stay FALSE: `packet_admitted=false`, `machine_gate_ready=false`,
  `human_gate_ready=false`, `ready_for_owner_session=false`, `owner_decision_required=false`.

## 9. Reused multilingual / provenance suites

pytest is **absent** in this image, so the lane's committed shim `evaluation.no_pytest_runner` was used
(counts are an upper bound; unsupported constructs are NOT-RUN, never passed). The runner
(`evaluation/run_reused_multiling_prov_tests_53223212866.py`) executes the committed suites unchanged
plus the new v4 contract test: **119 passed, 4 failed, 6 unsupported**. The 4 failures are pre-existing
or mount-advance pin-drift artifacts, not regressions of this run:

- `test_mount_provenance_gate.py::test_check_provenance_on_the_committed_tree_does_not_re_derive` —
  known pre-existing state-pointer failure;
- `test_multilingual_counter_probe_validity.py::test_full_evaluation_proves_benchmark_invalidity` —
  input pin drift on an advanced mount (already failing in runs 48875118218 and 50370939399);
- `test_v68_item2_precondition_gate.py::test_hypothesis_family_pins_resolve_on_the_mount_if_present` —
  the superseded v1 hypothesis pinned mount state sha256 `5638e579…`; current mount state is
  `38c1d704…`. The v1 hypothesis/result/test are preserved unmodified;
- `test_v68_item2_precondition_gate_50370939399.py::test_hypothesis_family_pins_resolve_on_the_mount_if_present`
  — the superseded v3 hypothesis pinned mount state sha256 `31100e10…`; current mount state is
  `38c1d704…` (head `fe3e1030 → dfd1d947`). The v3 hypothesis/result/test are preserved unmodified.

The new v4 contract test passed **12/12**, including the current-mount pin check. The disclosure suite's
side-effect clobber of `results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json` was
restored to its committed bytes (`07dff416…`) and the re-execution re-homed under this run id
(`results/evaluation/disclosure_provenance_crosscheck/53223212866_local_reexec.json`; F-3B
append-only).

## 10. Validation

- `evaluation.state_integrity_gate` (result: `results/evaluation/state_integrity_gate/53223212866.json`):
  **ALL_CHECKS_PASS** (11/11 checks, 0 failed, exit 0).
- `evaluation.lane_suite --skip-pytest` (result: `results/evaluation/lane_suite/53223212866.json`):
  **PASS** (88/88 checks, 0 failed, 0 skipped; `--skip-pytest`; wall 287.54 s; repeat-invariance nonzero
  rate 0/10 for both gate entry points, rate record preserved at
  `results/evaluation/lane_suite/53223212866_gate_entry_point_repeat_invariance.json`).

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
