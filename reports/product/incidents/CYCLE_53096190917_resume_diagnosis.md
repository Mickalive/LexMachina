# Product resume diagnosis — run 53098356907 (resuming 53096190917)

## Scope
Operational resume. No product code changed. Existing valid deliverable preserved.

## Diagnosed failure (orchestration/validation)
- HEAD at resume: `f22cbef5 product cycle 53096190917 repair 0` (2027-01-01T06:03:52Z).
- Commit contents: **136 JSON files only** under `results/product/query_cache/` (136 insertions, 36 deletions). No code, no tests, no report, no state.
- Mechanical cause: `results/product/query_cache/` is not covered by root `.gitignore` (root `.gitignore` ignores only `__pycache__/` and `product/results/fractal_map/user_imports/imported_positions.jsonl`). A prior probe/run touched the query cache; the repair workflow committed the resulting tracked-cache dirt as if it were a deliverable.
- Classification: orchestration/commit-scope hygiene failure. Not a product/runtime regression.
- Control-plane note (not patched here): add `results/product/query_cache/` (or `product/results/`) to ignore policy at control-plane scope, or have workflows clean transient cache before commit. `.gitignore` is root/control-plane-adjacent and was not edited.

## Preserved deliverable (verified, not restarted)
Valid deliverable is `dfd1d947 product cycle 53075608384: sourced-answer supporting excerpts in answer and detail panels`.
Verification on this checkout (2027-01-01):

| Check | Result |
|---|---|
| `node product/answer_evidence_probe.js results/product/CYCLE_fixture_bundle.json` | 19/19 invariants true, `failed_invariants: []` (105 decisions, 8 clusters) |
| `python3 -m pytest product/tests/test_answer_evidence_display_53075608384.py -q` | 13 passed |
| 17 UI/map pytest modules (answer/counter/detail/relation/keyboard/hover/canvas/cluster/served-page) | 137 passed |
| query_map_mvp + offline_slice + answer_evidence + counter_content_rejection_v68 | 91 passed (1 sklearn stop_words warning, non-blocking) |
| `node product/verify_query_page.js results/product/CYCLE_fixture_bundle.json` | PASS 109 assertions |
| `node product/verify_query_page.js results/product/offline_slice/40247189361-rent-default/rent-default.bundle.json` | PASS 109 assertions |
| `python3 product/server_slice.py --no-write` | PASS (100 decisions, 8 clusters, 2 cited, page_contract 110 assertions, total 1.495s) |

## cycle_verify (53075608384) — 72/78
6 FAILs are pre-existing/environment/state-hygiene, not regressions from 53075608384:
- `test_delta`: harness could not collect via its python path (`No module named pytest` in that invocation); direct `python3 -m pytest` works (pytest 9.1.1 installed) and collection shows 1841 tests.
- `guards` citation-sweep scope drift: published 19/12 vs measured 21/16 on this tree.
- `handoff`/frontier adoption: accepted Frontier mount absent (`/tmp/lex_accepted/frontier` empty) so decision is unreachable by design.
- `counter_instability` pinned Evaluation digest: pin commit not present in this checkout (`git show` failed).

Passing scope claim confirms working tree stayed inside lane write scope.

## Posture (unchanged, FAIL-CLOSED)
continue_recommended=true; human_gate_ready=false; machine_gate_ready=false; packet_admitted=false; ready_for_owner_session=false. No frozen bar scored. No serve verdict changed. No admission changed. Zero external spend.

## Audit-ready conclusion
Deliverable 53075608384 is runnable, tested, and evidenced (code+tests+probe+artifact+report+state). The 53096190917 cache-only commit is diagnosed as noise; no restart needed. Next product delta should remain a FAST-MVP auditable UI/slice improvement reusing existing server/UI/clustering; do not commit query_cache churn.
