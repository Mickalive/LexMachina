# FAST-MVP retrieval / counter-authority recall benchmark — operational verification

- **Run**: 46227244756 (GitHub Actions run id, lane=evaluation)
- **Direction**: v68
- **Date (UTC)**: 2026-10-26
- **Instrument**: `evaluation/fast_mvp_retrieval_recall_benchmark.py` (sha256 `fa5aa9a5bf1b865cd1e4b418432440fb9c9228afb4d7c47fa68a66f907263283`, unchanged)
- **Frozen inputs (re-hashed, unchanged)**: hypothesis `a9fe256cea627c0bbc9ecd8e316f68b00b1911ab4e99bf0c294576b60cafe4f7`, v1.1 `ce1a481d18048af5aadaceff4e00a3e23bf3968f4f30d4e0dcaabef009a50e47`, v1.2 `13f2eca1de6b85614f69d625f806656756399023fd0e13d147a56c8a4c30e710`, frozen spec `187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72`, cache manifest `ffc78e555a4d20ad853237664f027363587cfed86d4fdc2c39649c95eb998a0b` (24 envelopes), multilingual/provenance suite `tests/evaluation/test_retrieval_benchmark.py` sha256 `558e1f1b7143e09e704891d5e0d7401a9b688e8d9c3d4b389dc4229972dc47be` (protocol digest `e1a0b18d23d18bd1aafe54a66329fd0b04cd6f95f794d3d0336e0d867af41b7e`).
- **Product mount**: `/tmp/lex_accepted/product`, HEAD `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83` (`accept product cycle 40284658455`, both halves of requirement 4 verified on audit ref + origin/lab/product accept commit). Retrieval/qmap/relevance file hashes on mount: `retrieval.py 30ad4190a99165fab725132dcdca593e89806db4d85de379cc46811cd02ad5a1`, `qmap.py dada4de23b2d46de669e4fac14729578fa2b55f9b36aa05f416484385b4b2676`, `relevance.py 303168ef530c3e22f544695d1818ec7b628066cf0b4e7fc67c389f15d5886965`.
- **Network**: `network_calls=0` (measurement). Non-measurement: pip install of numpy/scipy/scikit-learn in producer image (versions 2.5.4/1.18.1/1.9.1, version-identical to prior accepted execution environment); no OpenCaseLaw/retrieval/model/paid-API call.

## Verdict

`PRODUCT_FALSIFIED_RECALL_LOSS` (exit 1). This is an **operational verification re-execution** of the already-frozen FAST-MVP retrieval recall benchmark on the current accepted product mount. It is **not** a new discriminating measurement, not a bar movement, and not a serve/gate/human-gate claim.

## Measurement (identical to prior records)

- Cells: 24 (4 questions x 2 channels x 3 languages), discriminating 10, not measured 14.
- Failed controls: [] (10 controls, 9 passed; C7b duplicate alnum cores reported-only per frozen V1.2 amendment).
- Aggregate (discriminating, @20): input_hits 17, product_hits 15, present_denominator 18, input_retention 0.9444444444444444, product_retention 0.8333333333333334.
- Baseline channel: 5 -> 3 (loss). Counter channel: 12 -> 12 (no loss).
- Language leg: fr 4->3 holds=false, de 12->11 holds=false, it 1->1 holds=true.
- Losses: `baseline:business-judgment-rule:de` (1.0 -> 0.0; bger_4A_219_2015, bger_4A_603_2014), `counter:petty-theft-dismissal:fr` (1.0 -> 0.0; ge_gerichte_CAPH_107_2004).

## Comparison (pre-registered fields)

| Field | 46227244756 (this, head 7be4480e) | 40261335674 (head 5fb312e4) | 40153908549 (head e53662be) |
|---|---:|---:|---:|
| verdict | PRODUCT_FALSIFIED_RECALL_LOSS | PRODUCT_FALSIFIED_RECALL_LOSS | PRODUCT_FALSIFIED_RECALL_LOSS |
| exit_code | 1 | 1 | 1 |
| aggregate input_hits | 17 | 17 | 17 |
| aggregate product_hits | 15 | 15 | 15 |
| failed_controls | [] | [] | [] |
| measurement cell diffs | - | 0 (timing-only 24) | 0 on compared measurement fields |

Machine comparison: `results/evaluation/operational_verification/fast_mvp_retrieval_recall_benchmark_46227244756_comparison.json`.

## Interpretation

The reranking recall-loss defect persists on the current accepted product mount. The measurement-bearing result is identical to accepted/pending prior runs; timing differs as expected and is reported-only. This confirms the defect remains open for Core Product; it does **not** create a new same-question discriminating claim beyond the existing record.

## Ordered work status (v68)

- Item 1 (bypass-clause correction): DISCHARGED elsewhere, not re-run.
- Item 2 (post-repair full-family re-measure): **NOT_YET_DISCRIMINATING**. Frozen 15-member family remains 14/15 at current product mount (server/served 3/4; per-role: offline/rent-default 18, business-judgment-rule 10, petty-theft-dismissal 9, corporate-criminal-liability 9, server/served 3; latest family `CYCLE_40257275384.json` n=49). No synthetic stand-in; no d2_path_scope_probe re-measure; no packet-of-record 39319405429 scoring.
- Item 3 (standing falsification of record): KEPT. Mapping-free falsifier PRODUCT_FALSIFIED on packet-of-record 39319405429 (measurement of record 40182692670) unchanged and not re-run.
- Item 4: reported-only where quoted; not quoted here.
- Item 5: honored; no 174k rerun, no frozen bench/profile/bypass re-derivation.

## Claim ceiling / non-claims

One relative, non-calibrated claim only: on these 24 cached OpenCaseLaw cells with frozen id sets at k=20, the product reranker loses ground-truth authorities its own input order kept. No absolute retrieval quality, no bar met, no serve readiness, no human-gate readiness, no jurist-utility claim, no live-network property (`network_calls=0`), no 174k rerun. `human_gate_ready=false`, `machine_gate_ready=false`, `owner_decision_required=false`, both DO-NOT-SERVE orders stand.
