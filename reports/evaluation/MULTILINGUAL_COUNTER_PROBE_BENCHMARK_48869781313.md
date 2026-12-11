# Multilingual counter-authority probe benchmark — run 48869781313

- Direction: v68 · verdict: **MEASURED** · result: **MULTILINGUAL_COUNTER_PROBE_VALID**
- falsification_proven: **False** · `counter_vacuous_languages`: **[]**
- Machine record: `results/evaluation/multilingual_counter_probe_benchmark/48869781313.json`
- Freeze record: `evaluation/MULTILINGUAL_COUNTER_PROBE_BENCHMARK_48869781313_FREEZE_V1.json` (hypothesis sha256 `27af0174…`, frozen before execution)
- Frozen spec: `evaluation/retrieval_gate/frozen_retrieval_benchmark.json` sha256 `187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72` (re-hashed before AND after execution: match)
- Recompute: `python3 -m evaluation.multilingual_counter_probe_benchmark --run-id 48869781313`

## 1. The question

The accepted benchmark-validity cycle 48445475600 found that the two populations v68 ordered item (2) names do **not** jointly span FR/DE/IT *and* carry counter-authority candidates: the frozen 15-member product family collapses to 2 result sets (FR+DE, no IT query) and packet-of-record 39319405429 is trilingual but counter-vacuous (0/0). This cycle asks whether the lane's own 24 cached OpenCaseLaw envelopes (4 questions × 3 languages × 2 channels) can be replayed **per language** through the accepted producer and harness into a valid multilingual counter probe.

## 2. Population and method

- 24 committed HTTP-200 envelopes, replayed offline; every envelope is matched to frozen query text by exact string (control C2: 24/24).
- 12 members = 4 frozen questions (rent-default, corporate-criminal-liability, business-judgment-rule, petty-theft-dismissal) × 3 languages (de, fr, it). Each member replays only that language's baseline+counter envelopes.
- Counter candidate = the accepted harness `COUNTER_STATUSES` label emitted by `bundle_producer` iff the **frozen marker rule** (a norm token AND a limitation token in title+regeste+snippet) matches.
- Known-counter reach is published in two never-conflated readings: **labelled** (the accepted harness rubric over counter-labelled decisions) and **retrieved** (frozen id-match rules against the pool, whatever the label).

## 3. Results

### 3.1 Hypotheses (frozen before execution)

| hypothesis | result |
|---|---|
| H1 retrieval valid all 12 members | **TRUE** (12/12 measured, all harness checks pass) |
| H2 counter yield language-dependent | **TRUE** (rent-default de 5 / fr 12 / it 2; petty-theft de 3 / fr 2 / it 1) |
| H3 known-counter reach language-dependent (labelled) | **FALSE** (union never exceeds the best single language) |
| H4 probe valid: every language counter-discriminating | **TRUE** (counter-vacuous languages: none) |

### 3.2 Per-language aggregates

| language | members | harness pass | counter candidates | distinct ids | known-counter labelled | known-counter retrieved |
|---|---|---|---|---|---|---|
| de | 4 | 4 | 8 | 8 | 1 | 10 |
| fr | 4 | 4 | 14 | 14 | 0 | 4 |
| it | 4 | 4 | 3 | 3 | 0 | 3 |

Counter candidates appear in **all three query languages** (DE 8, FR 14, IT 3), so the constructed population jointly spans the three required languages **and** carries counter-authority candidates — the object the 48445475600 validity finding named as missing.

### 3.3 Honest negatives and nuances

- **2/4 questions remain counter-empty in every language**: corporate-criminal-liability and business-judgment-rule yield 0 marker-rule candidates in de, fr and it. This reproduces the accepted 40111496300 negative ("2/4 frozen questions zero counter candidates") and is a property of the frozen marker rule's lexical yield on these cached rows, not of a language.
- **H3 false, with a retrieved-reading caveat**: for rent-default no single language labels any known counter id, while the merged-language producer of 40111496300 labelled 3/9. The retrieved-only union is 3 (`gr_gerichte_PKG_2010_20`, `zh_mietgericht_MB170006-L` from DE; `bge_BGE_117_II_415` from FR) vs a single-language maximum of 2. Mechanism: duplicate suppression keeps the first-seen row per decision id (languages sorted de<fr<it, channels baseline<counter), so the kept row's snippet — and therefore the marker-rule outcome — depends on which language envelope is seen first. The merged run's labelled reach is thus a cross-language merge effect, not a per-language capability. This is reported as a post-hoc observation; the frozen H3 (labelled reading) remains **FALSE** and is not reinterpreted.
- The per-language decision pools are not language-pure (e.g. the FR query returns 75 FR + 3 DE + 1 IT decisions): the "language" of a member is the QUERY language, not the decision language. This is expected and disclosed in `members[*].languages`.

## 4. Controls (all hold)

| control | holds | measured |
|---|---|---|
| C1 frozen spec sha256 | True | `187b0e54…` before and after |
| C2 cache covers every (slug, channel, language) | True | 24/24 |
| C3 every member measured and non-empty | True | 12/12 |
| C4 deterministic rebuild | True | byte-identical final bundle sha |
| C5 counter contract non-vacuous | True | blanking a counter row's evidence makes `counter_classifications_supported` FALSE |

## 5. Ordered-work reconciliation (report-only; nothing re-run)

- **Item (1) correction of record**: already accepted and cited by path (`reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md`, instrument result `results/evaluation/bypass_clause_correction/40113448025.json`). Not re-run.
- **Item (2) conditional re-measure**: **NOT_YET_DISCRIMINATING**. Re-checked on the current product mount head `b8190ef9d6fa76645ffdac62c8b0eecb6ea6fd50` (recorded in `results/evaluation/multilingual_counter_probe_benchmark/48869781313_mount_provenance.json`; the instrument's `mount_head` field is null because the mount is a gitfile/worktree and the instrument was deliberately not edited after execution):
  - precondition (a) rejection/incumbent leg: **LANDED** (`product/query/counter_evidence_span.py` sha256 `82cea131…`, markers `_content_rejection_sweep` lines 809/903/1033, `n_incumbent_downgraded` lines 915/1035/1068, `REJECTION/INCUMBENT` lines 899/965);
  - precondition (b) full flagship family regenerated: **FALSE** — all **15/15** frozen family members are byte-identical to their frozen pins (0 changed, 0 absent) at this mount.
  No synthetic stand-in was substituted and the standing falsification was not re-run. The prior independent adjudication is run 40258497460.
- **Items (3), (4), (5)**: standing falsification kept as record (no re-run); non-blocking fixes are not quoted as counts in this report; this cycle does not repeat the frozen bench, the D2 profile or the bypass diagnosis.

## 6. Claim ceiling and posture

ONE narrowly scoped measurement: per-language retrieval/counter validity and frozen-marker-rule yield of the 24 committed cached OpenCaseLaw envelopes through the accepted evaluation producer and harness. It is **not** Core Product's counter channel, **not** a serve verdict, **not** a packet admission, **not** a claim that the map helps a jurist, and **not** a calibration of any learned counter classifier. No frozen bar, rubric, threshold, predicate or population member was edited; no universal-174k benchmark and no standing falsification was re-run; no live network call was made.

Posture stays fail-closed: `packet_admitted=false`, `machine_gate_ready=false`, `human_gate_ready=false`, `ready_for_owner_session=false`, `owner_decision_required=false`. Both DO-NOT-SERVE orders stand. This run is PENDING independent audit and `accepted_as_evidence=false`; `accepted_run_id` remains 40258497460.

Numeric environment: Python 3.14.4, pure-Python deterministic hashing/sorting (no BLAS-dependent component); determinism control C4 holds.
