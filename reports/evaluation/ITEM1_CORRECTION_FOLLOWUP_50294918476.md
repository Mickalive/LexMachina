# Follow-up citation of the v68 item-(1) correction of record — run 50294918476

- **Direction:** v68 · **Lane:** evaluation · **Mode:** OPERATIONAL RESUME (snapshot 50293279626, head `ad056798`)
- **Corrects nothing; discloses an already-recorded gap.** The claim-bearing correction note
  `reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md` is preserved byte-exact at
  sha256 `b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d` and is NOT edited by this run.
- **Machine record:** `results/evaluation/operational_resume_50294918476/item1_claim_recheck.json`
- **Claim ceiling:** citation/provenance hygiene only. No falsifier re-run, no re-measure, no frozen edit,
  no bar movement, no serve verdict, no packet admission, no human decision.

## 1. Why this follow-up exists

The independent audit of the correction cycle (`results/audit/evaluation/CYCLE_40133253347_GATE.json`,
`gate=PASS`, `safe_to_integrate=true`) carries a **non-blocking required fix** whose operative sentence is:

> "… commit 51d306c is not resolvable in the product mount's git history … This is a mount history
> availability limitation, not a substantive error. **Document the gap in any follow-up citation of this
> correction.**"

This is that follow-up citation. It discharges the disclosure requirement additively; the historical note,
its instrument record and its gate are untouched.

## 2. What reproduces (mechanism and measurement)

Recomputed this run from committed artifacts:

- Bundle `results/product/offline_slice/20261024T142517Z/rent-default.bundle.json` at the accepted head has
  sha256 `6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9`, with
  `provenance.counter_evidence_span.applied=true`, `n_candidates=1`, `n_selected=0`, `n_abstained=1`,
  `abstained_ids=["gr_gerichte_ERZ 2010 25"]`, `abstention_reasons={"pivot_absent":1}`, and
  `frozen_rules_sha256=4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608`.
- The four defective incumbent rows remain `counter_evidence_verified=true`:
  `gr_gerichte_ERZ 2010 25`, `bge_BGE_110_II_391`, `ge_gerichte_CAPH_107_2004`, `bge_BGE_121_III_260`.
- The 40105794124 aggregate is unchanged: `n_enriched=5`, `n_verified_scored_rows_total=5`,
  `n_defective_verified_scored_rows_total=4`, histogram `D2=2 / D3=2 / D4=1`, one sound row
  (`bstger_SK.2023.49`), verdict `SOUND_COUNTER_ROW_PRESENT`, `falsification_proven=false`.

So the correction's **mechanism and measurement stand**. This run did not re-run the falsifier.

## 3. The file:line the original note omits (supplied here, scoped)

The correction instrument's own committed record
`results/evaluation/bypass_clause_correction/40113448025.json:535-542` inventories the code path at the
historical accepted head `8b5b08dd`:

- `product/query/pipeline.py:1339` — `if adversarial_retrieval:`
- `product/query/pipeline.py:1343` — `audited = apply_verified_span_selection(`
- `product/query/pipeline.py:1347` / `:1348` — separate `if not fixture_generation:` around
  `apply_counter_emission_repair(audited)`
- `product/query/pipeline.py:1357` — second `if not fixture_generation:`
- `product/offline_slice.py:79` — `retrieval_mode="fixture", fixture_generation=True)`

**Scope.** These anchors are head-relative to `8b5b08dd`. The live accepted mount is now
`fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3` (`product/query/pipeline.py` sha256 `82cea131…`), where the
same constructs sit at lines 1371 / 1400 / 1404; the historical strings are absent verbatim. No line number
is asserted against the current mount as if it were the historical head.

## 4. The gap, stated as a negative result (not upgraded)

The companion instrument record `results/evaluation/bypass_clause_correction/40113448025.json` reports:

- `verdict=CORRECTION_NOT_CONFIRMED`, `exit_code=1`, `n_claims_ok=9/11`, `n_controls_ok=5/5`;
- `failed_claims=["CC6_accepted_code_path_file_line", "CC7_51d306c_diff_provenance"]`;
- `git show 51d306c:product/query/pipeline.py` does not resolve in the product mount's git history, so the
  commit attribution `51d306c` / integrated unit `e2270c37..85e816f` is **UNVERIFIED as a commit claim**;
- the gate itself records that the observable code state byte-matches the freeze-pinned expected blob and
  calls the failure "a mount history availability limitation, not a substantive error".

Therefore the note's lines 6–7 and 12, which state the commit attribution as fact, are **not claimable as
commit provenance** from this mount. The mechanism is established by the bundle provenance (§2) and the
byte-matched file:line inventory (§3), not by the unresolvable commit id. The D3/D4 clause at note line 37
is likewise read as a scope/ceiling statement here, not as a newly named class-level measurement.

## 5. Disposition

`ITEM1_PRESERVED_MECHANISM_REPRODUCES_COMMIT_ATTRIBUTION_GAP_DISCLOSED`. The correction remains the
report of record; this follow-up makes it auditable under requirement 33 without rewriting it. The
4/5 measurement is unchanged. Item (2) stays `NOT_YET_DISCRIMINATING` (see the run's audit-ready report),
no frozen bar moved, and all posture flags stay false.

---

**AUTHORED BY RUN 50294918476** — additive follow-up; no claim-bearing predecessor file edited.
