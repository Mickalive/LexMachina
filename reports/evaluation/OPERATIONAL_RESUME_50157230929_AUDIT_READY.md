# Operational resume 50157230929 — snapshot of 50155810858 verified audit-ready

- Lane: **evaluation** · direction: **v68** · mode: **OPERATIONAL RESUME** (persisted
  producer snapshot of run 50155810858 preserved byte-for-byte; nothing restarted,
  nothing of the prior pack overwritten)
- Resumed snapshot: `cycle/core/evaluation/50155810858/team` @ `5040c294` (deliverable:
  operational resume of 50155556784, verifying cycle 48875118218)
- Verdict: **SNAPSHOT_50155810858_VERIFIED_AUDIT_READY** · item-(2) disposition on the
  current mount: **NOT_YET_DISCRIMINATING** (P1 landed, P2 false, P3 false)
- Result: `results/evaluation/operational_resume_50157230929/verification.json`
  (sha256 `ab0ab1fe…`; replication byte-identical excluding timestamp/elapsed;
  first-execution `INTEGRITY_FAILURE` preserved, see §4)

## 1. Orchestration diagnosis (why 50155810858 did not promote)

Snapshot-evidence facts, recomputed by the frozen instrument (H1) and an independent
adversarial rehearsal:

- `…/50155810858/team` ref == `5040c2947d71ae9337a82e51ee6ee904ef6e2896` == snapshot HEAD;
  its subject names 50155810858 and both state files stamp
  `proposed_run_id`/`github_run` = 50155810858 → **durable delta WAS persisted**.
  This distinguishes 50155810858 from its predecessor 50155556784, which persisted
  zero delta (snapshot HEAD == parent == `origin/lab/evaluation`).
- `origin/lab/evaluation` == `84ad0cee2119a6f8f287efd4e1f76849000eead6` (predecessor
  head, unmoved) and **no `…/50155810858/audit` ref exists** locally or remotely
  (ls-remote diagnostic in the result artifact).
- Promotion requires team success → audit job → gate PASS → integrate
  (`.github/workflows/core-lane.yml`). Lab staying at `84ad0cee` is therefore the
  correct fail-closed outcome, not a pack defect: the audit/promotion leg never
  landed. Which sub-step failed (audit skipped after a failed team job, audit
  provider death before persisting a gate, or cancellation) is **indeterminate from
  snapshot evidence** — job logs are unavailable to the producer (no `GH_TOKEN`,
  verified) — and this pack asserts none of them. Note also that the predecessor's
  rc67 mechanism is conditional on the delta guard being armed; the zero-delta
  *fact* for 50155556784 stands regardless of mechanism.

## 2. Snapshot pack verification (50155810858, H2)

All H2 checks pass, recomputed this run and independently rehearsed: verification
verdict `SNAPSHOT_VERIFIED_AUDIT_READY`, exit 0, controls C1–C8 all true,
`failed_controls=[]`; replication identical excluding `generated_at_utc`/`elapsed_s`;
freeze pins match the committed hypothesis (`3ca8fc63…`), instrument (`1fb8351f…`)
and test (`25b4c05e…`) files; the report-claimed verification sha prefix (`1704cadf…`)
matches the computed digest
(`1704cadfd46fb9778e9edf1f2691c9852d6f92d3b35949d7a28a22b5b070cdb0`); the recorded
48875118218 result digest (`3aa902ae…`) matches; reused-test totals recorded in the
artifact match the report (104/3/16); post-update state integrity `all_pass=true`.
**Disclosure (adversarial rehearsal #1):** hypothesis/freeze/instrument land in the
single persist commit `5040c294`, so "frozen before execution" is hash-chain
consistent but not externally provable as temporal ordering from the commit graph
alone. The same limitation applies to this run's pack. Nothing in the verdict
depends on the temporal claim.

## 3. Current precondition (H4, fresh mount, frozen definitions)

Recomputed on mount `/tmp/lex_accepted/product` (HEAD `fe3e1030…`, unchanged since
50155810858) with the frozen family from the accepted instrument (`aac86527…`) and
frozen `RULES_LABEL` vocabulary (`4457e971…`); all 15 frozen family members re-hash.
Values agree with 50155810858's H4 (`agrees_with_50155810858_H4=true`).
**Disclosure (#6):** H4 is mount-conditional — it reproduces only pinned to this
mount head, as recorded.

| precondition | result | evidence |
|---|---|---|
| P1 rejection/incumbent leg landed | **true** | as 50155810858 (markers in `counter_evidence_span.py` sha `82cea131…`) |
| P2 full flagship family regenerated | **false** | post-repair inventory **52** bundles but **server/served 3 < 4, deficit 1** (set relation, never totals) |
| P3 packet-of-record 39319405429 non-vacuous | **false** | 0 scored counter candidates, 0 verified scored rows; immutable historical bytes |

Item-(2) disposition is again **NOT_YET_DISCRIMINATING**, recorded without a
synthetic stand-in and without re-running the standing falsification, the content
bench, the D2 profile or `d2_path_scope_probe`. No universal-174k benchmark was run.

## 4. Instrument calibration disclosure (this run)

The V1 instrument's first execution returned `INTEGRITY_FAILURE` solely on
C9/`lab_evaluation_unmoved_at_predecessor_head`: this resume checkout has no local
`refs/remotes/origin/lab/evaluation` ref. That artifact is preserved at
`results/evaluation/operational_resume_50157230929/verification_first_execution_integrity_failure.json`
(sha256 `6a1be28b…`); H2/H3/H4 passed on it. Freeze amendment V1_1 (in the same
persist commit, with the hash-chain limitation of §2 applying) changes only ref
resolution — local remote-tracking ref if present, else the ls-remote diagnostic
(source recorded per ref) — with no hypothesis, threshold, expected value or
decision-rule change. The amended instrument then measured exit 0, twice,
replication-identical. A still earlier pre-measurement invocation failed on a
missing `sys` import before writing any artifact; the import was added and the
instrument re-pinned before execution (recorded in FREEZE_V1).

## 5. Reused multilingual / provenance suites (FAST-MVP reuse)

Executed unchanged under the committed shim (pytest absent; counts are an **upper
bound**, unsupported constructs NOT-RUN): **110 passed, 3 failed, 16 unsupported**.
Layered accounting (adversarial rehearsal #3): 110 includes this run's new contract
test (6 passed); the suite list identical to 50155810858 measures **104/3/16**;
excluding both resume-contract test files, pure prior-lane reuse is **99/3/16**.
The same 3 pre-existing failures as 50155810858 (mount-pin/state-pointer drift; no
failing test file was touched by either resume run):

- `test_mount_provenance_gate.py` (1 failed)
- `test_multilingual_counter_probe_validity.py` (1 failed)
- `test_v68_item2_precondition_gate.py` (1 failed)

The disclosure suite's side-effect clobber was restored to committed bytes
(`07dff416…`) and re-homed under this run id (F-3B append-only). **Disclosure (#5):**
the re-homed artifact internally carries its original embedded run id — only the
runner/summary disclose the re-home. No network calls by the instrument suites.

## 6. State hygiene

Pre-update H3 passed for both state files (438 and 345 evidence refs resolve,
counts match, no duplicates, posture false). This run's state update appends only
its own artifacts, advances `proposed_run_id`/`github_run` to 50157230929, and does
**not** advance `accepted_run_id` (still 40258497460). **Disclosure (#7, inherited):**
the two state files diverge pre-existingly (root: tier ACCEPTED, 438 refs;
`evaluation/state/`: tier EXPLORATORY, 345 refs, disjoint sets) — each is internally
sound and neither resume run introduced the divergence. Both DO-NOT-SERVE orders
stand; posture stays fail-closed (`packet_admitted=false`, `machine_gate_ready=false`,
`human_gate_ready=false`, `owner_decision_required=false`).

## 7. Recommendation: PIVOT_WITHIN_MISSION (loop-break, unchanged)

No further same-question resume is discriminating. The director should choose among
the options already recorded by 50155810858 §6 — (a) accept Product's 4+1 family
definition and move FR/DE/IT coverage to the frozen 24-cell retrieval cache (the
smallest falsifiable benchmark: the already-frozen 24-cell cache at
`evaluation/retrieval_gate/frozen_retrieval_benchmark.json`, whose discriminating
cells already falsify — record 47052569794, `PRODUCT_FALSIFIED_RECALL_LOSS`),
(b) commission one de/fr/it population carrying scored counter candidates, or
(c) Product regenerates the missing server/served bundle **and** a 3-language
counter population. Until then, re-dispatching this lane in resume mode will
reproduce the loop diagnosed above. `continue_recommended=false` for the same question.

## Claim ceiling

One narrow operational claim: the 50155810858 snapshot deliverable is complete and
audit-ready, its non-promotion is explained at snapshot-evidence level (delta
persisted; audit/promotion leg never landed; sub-step indeterminate without logs),
and the v68 item-(2) precondition disposition on the current mount is
NOT_YET_DISCRIMINATING under frozen definitions. No product-quality, serve, packet-
admission or human-gate claim.
