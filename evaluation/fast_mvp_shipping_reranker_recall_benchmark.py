"""LexMachina Evaluation — FAST-MVP SHIPPED-reranker RECALL@K benchmark.

Measures the ranking that the product actually ships, on the same frozen inputs
and the same frozen rule as the recalled FAST-MVP recall benchmark.

Provenance finding (static, checked against committed bytes at product head
7be4480e): the recalled benchmark's product arm is
``product.query.retrieval.retrieve``, which has ZERO importers in the product
package. The shipped hot path calls
``product.query.relevance.rerank_product_bundle`` (product/query/pipeline.py:941,
and again in the adversarial pass). The product tree itself composes that
function offline in product/diagnose_absent_ids.py:40 and
product/probe_absent_id_spans.py:137.

What is measured, per frozen cell (4 questions x 2 channels x 3 languages):
  * coverage    - how much of the frozen ground truth the OCL search returns at all
  * recall@k    - |gt in top k| / |gt| for the INPUT order (OpenCaseLaw return
                  order) and for the SHIPPED product order (rerank_product_bundle)
  * retention@k - |gt in top k| / |gt present in corpus|  -> the claim metric:
                  it isolates the reranker from the search layer's reach

Claim (frozen, relative, no invented threshold): the shipped product reranker
must not drop a frozen known-relevant / known-counter authority that its own
candidate input kept in the top-20.

Reuse: frozen spec, 24 cached envelopes, gates/alnum_core matching, k=20/10 and
the replay/metric helpers all come from the accepted evaluation modules. Only
the product ordering function changes, and only because the shipping function
was previously not the one measured.

Exit codes: 0 BENCHMARK_VALID_NO_FALSIFICATION | 1 PRODUCT_FALSIFIED_RECALL_LOSS
            2 NOT_MEASURED_VACUOUS / ENVIRONMENT_ERROR (never a pass)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation.retrieval_gate import frozen, gates  # noqa: E402
from evaluation.fast_mvp_retrieval_recall_benchmark import (  # noqa: E402
    DEFAULT_MOUNTS,
    K_PRIMARY,
    K_SECONDARY,
    _gate,
    gt_for,
    measure_ordering,
    mount_head,
    numeric_environment,
    oracle_ordering,
    presence_index,
    replay_cells,
    resolve_product_root,
    sha256_file,
    utc_now,
)

SCHEMA = "lex-evaluation-fast-mvp-shipping-reranker-recall-benchmark/1"
HYPOTHESIS_RELPATH = (
    "evaluation/FAST_MVP_SHIPPING_RERANKER_RECALL_47065210832_HYPOTHESIS_V1.json")
HYPOTHESIS_SHA256 = (
    "742f769596b1c1ad272f8cbe406a4563c0fe3e5d4a5a407d9ba56c3e12c4ed7f")
FREEZE_RELPATH = (
    "evaluation/FAST_MVP_SHIPPING_RERANKER_RECALL_47065210832_FREEZE_V1.json")
SPEC_RELPATH = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
SPEC_SHA256 = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
CACHE_RELDIR = "results/evaluation/retrieval_benchmark/cache"
ACCEPTED_TEST_RELPATH = "tests/evaluation/test_retrieval_benchmark.py"
PRIOR_RESULT_RELPATH = (
    "results/evaluation/fast_mvp_retrieval_recall_benchmark/47052569794.json")

EXIT_OK = 0
EXIT_FALSIFIED = 1
EXIT_NOT_MEASURED = 2

CLAIM_CEILING = (
    "One relative, non-calibrated claim: on these 24 cached OpenCaseLaw cells, with "
    "these frozen id sets at k=20, the SHIPPED product reranker "
    "(product.query.relevance.rerank_product_bundle) does or does not lose "
    "ground-truth authorities that its own input order kept. It does not claim "
    "absolute retrieval quality, any bar met, serving readiness, human_gate_ready "
    "(stays false), jurist utility, calibrated uncertainty, answer correctness, or "
    "any property of live network retrieval (network_calls=0). Coverage limitation "
    "is part of the claim: a PASS means 'no loss observed on the discriminating "
    "cells', never 'retrieval works'. Corpus docs use gates.row_text "
    "(title+regeste+snippet), not the product's production full_text pipeline; the "
    "corpus is the per-cell OCL response, not the product's unioned deduped pipeline."
)


# --------------------------------------------------------------------------- #
# shipped product arm
# --------------------------------------------------------------------------- #

def build_product_decisions(cell: dict) -> list[dict]:
    """1:1 product-decision view of a cell's rows, in OCL return order.

    Carries exactly the fields the shipped reranker reads/mutates plus an extra
    ``_src_index`` that lets the reranked order map back to the input row even
    though the reranker reorders/splices. ``_src_index`` never enters full_text.
    """
    lang = cell.get("language") or ""
    decisions = []
    for i, (raw, row) in enumerate(zip(cell["raw_docs"], cell["rows"])):
        text = gates.row_text(raw)
        citation = (
            row.get(f"citation_string_{lang}")
            or row.get("citation_string_de")
            or row.get("docket_number")
            or ""
        )
        decisions.append({
            "decision_id": row["decision_id"],
            "court": row.get("court", ""),
            "language": row.get("language", ""),
            "score": row.get("relevance_score"),
            "title": "",
            "citation": citation,
            "regeste": "",
            "snippet": text,
            "full_text": text,
            "channels": ["search"],
            "_src_index": i,
        })
    return decisions


def rerank_order(rerank, cell: dict) -> tuple[list[int], list[str], dict]:
    """Run the shipped reranker once; return (row order, id order, provenance)."""
    bundle = {
        "query": cell["query"],
        "query_variants": [],
        "decisions": build_product_decisions(cell),
        "provenance": {},
    }
    out = rerank(bundle)
    decisions = list(out.get("decisions") or [])
    order = [int(d["_src_index"]) for d in decisions if "_src_index" in d]
    ids = [str(d.get("decision_id") or "") for d in decisions]
    prov = (out.get("provenance") or {}).get("product_rerank") or {}
    return order, ids, prov


# --------------------------------------------------------------------------- #
# run
# --------------------------------------------------------------------------- #

def run(run_id: str, out: Path, mount_arg: str | None, repo: Path) -> tuple[int, dict]:
    spec_path = repo / SPEC_RELPATH
    hyp_path = repo / HYPOTHESIS_RELPATH
    freeze_path = repo / FREEZE_RELPATH

    record: dict[str, Any] = {
        "schema": SCHEMA, "run_id": run_id, "lane": "evaluation",
        "direction_version": 68, "generated_at_utc": utc_now(),
        "entry_point": ("python -m "
                        "evaluation.fast_mvp_shipping_reranker_recall_benchmark"),
        "frozen_hypothesis": HYPOTHESIS_RELPATH,
        "frozen_hypothesis_sha256": HYPOTHESIS_SHA256,
        "freeze_record": FREEZE_RELPATH,
        "frozen_spec": SPEC_RELPATH,
        "frozen_spec_sha256": SPEC_SHA256,
        "accepted_test_file": ACCEPTED_TEST_RELPATH,
        "primary_k": K_PRIMARY,
        "secondary_k_reported_only": K_SECONDARY,
        "product_arm": "product.query.relevance.rerank_product_bundle",
        "product_arm_is_shipped_hot_path": True,
        "prior_product_arm": "product.query.retrieval.retrieve",
        "prior_product_arm_is_shipped_hot_path": False,
        "no_new_thresholds": True,
        "no_universal_174k_benchmarks": True,
        "network_calls": 0,
        "deterministic_offline_only": True,
        "human_gate_ready": False,
        "claim_ceiling": CLAIM_CEILING,
        "numeric_environment": numeric_environment(),
        "controls": [], "cells": [], "claim": {}, "prior_arm_comparison_reported_only": {},
        "rehash_before_execution": {}, "rehash_after_execution": {},
    }

    # ---- pre-execution pins -------------------------------------------- #
    try:
        hyp_sha = sha256_file(hyp_path)
        spec_sha = sha256_file(spec_path)
    except OSError as exc:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = f"pin file unreadable: {exc}"
        return EXIT_NOT_MEASURED, record

    record["rehash_before_execution"] = {
        "hypothesis_sha256": hyp_sha, "spec_sha256": spec_sha,
        "hypothesis_matches_freeze_pin": hyp_sha == HYPOTHESIS_SHA256,
        "spec_matches_pin": spec_sha == SPEC_SHA256,
        "freeze_record_present": freeze_path.is_file(),
    }
    if not record["rehash_before_execution"]["hypothesis_matches_freeze_pin"]:
        record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = "hypothesis digest drifted from the freeze pin"
        return EXIT_NOT_MEASURED, record

    # C1 frozen spec digest + accepted gate load
    try:
        spec = frozen.load_frozen()
        c1 = _gate("C1_frozen_spec_digest", True,
                   "frozen.load_frozen() accepted the spec and the on-disk sha "
                   "matches the pre-execution pin",
                   spec_sha256=spec_sha, expected=SPEC_SHA256)
    except Exception as exc:
        spec = None
        c1 = _gate("C1_frozen_spec_digest", False, f"spec digest/load failure: {exc}",
                   spec_sha256=spec_sha, expected=SPEC_SHA256)

    # ---- product import (shipped reranker) ----------------------------- #
    mount = resolve_product_root(mount_arg)
    rerank = None
    if mount is None:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = ("product.query.relevance.rerank_product_bundle not "
                           "importable: no product mount found (env "
                           "LEX_PRODUCT_ROOT, --product-root, "
                           f"{DEFAULT_MOUNTS}, cwd)")
        record["controls"].append(c1)
        return EXIT_NOT_MEASURED, record
    sys.path.insert(0, str(mount))
    try:
        from product.query.relevance import rerank_product_bundle  # type: ignore
        rerank = rerank_product_bundle
        product_import_error = None
    except Exception as exc:
        product_import_error = f"{type(exc).__name__}: {exc}"
    record["product_mount"] = str(mount)
    record["product_mount_head"] = mount_head(mount)
    record["product_import_error"] = product_import_error
    if product_import_error:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = f"product import failed: {product_import_error}"
        record["controls"].append(c1)
        return EXIT_NOT_MEASURED, record

    # ---- replay --------------------------------------------------------- #
    cache_dir = repo / CACHE_RELDIR
    try:
        cells, replay_meta = replay_cells(spec, cache_dir)
    except Exception as exc:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = f"offline replay failed: {type(exc).__name__}: {exc}"
        record["controls"].append(c1)
        return EXIT_NOT_MEASURED, record
    record["replay"] = replay_meta

    questions = {q["slug"]: q for q in spec["questions"]}

    # C2 cache raw sha rehash + alignment
    c2_bad = [c["query_key"] for c in cells
              if c["status"] != 200 or not c["from_cache"]
              or c["cache_body_rehash"] != c["raw_sha256"]
              or c["cache_body_sha256_field"] != c["raw_sha256"]
              or not c["rows_aligned"]]
    c2 = _gate("C2_cache_raw_sha_rehash", not c2_bad,
               "" if not c2_bad else
               f"cache/re-hash/alignment mismatch in cells: {c2_bad}",
               n_cells=len(cells), offenders=c2_bad)

    # second replay for determinism (part of C6)
    cells_b, _ = replay_cells(spec, cache_dir)
    c6_replay = all(
        [r["decision_id"] for r in a["rows"]] == [r["decision_id"] for r in b["rows"]]
        for a, b in zip(cells, cells_b))

    # ---- measure each cell --------------------------------------------- #
    rerank_seconds: list[float] = []
    determinism_ok = True
    for cell in cells:
        question = questions[cell["slug"]]
        gt_ids = gt_for(question, cell["channel"])
        rows = cell["rows"]
        index = presence_index(rows)
        input_order = list(range(len(rows)))

        t0 = time.perf_counter()
        product_order, product_ids, rerank_prov = rerank_order(rerank, cell)
        elapsed = time.perf_counter() - t0
        rerank_seconds.append(elapsed)
        _, product_ids_b, _ = rerank_order(rerank, cell)
        determinism_ok = determinism_ok and product_ids == product_ids_b

        base = measure_ordering(gt_ids, index, input_order, K_PRIMARY)
        prod = measure_ordering(gt_ids, index, product_order, K_PRIMARY)
        base10 = measure_ordering(gt_ids, index, input_order, K_SECONDARY)
        prod10 = measure_ordering(gt_ids, index, product_order, K_SECONDARY)

        # C3 / C4 liveness probes on THIS cell
        empty = measure_ordering(gt_ids, index, [], K_PRIMARY)
        oracle = measure_ordering(gt_ids, index, oracle_ordering(rows, gt_ids),
                                  K_PRIMARY)

        discriminating = base["n_gt"] > 0 and base["n_present"] > 0
        cell_rec = {
            "query_key": cell["query_key"], "slug": cell["slug"],
            "channel": cell["channel"], "language": cell["language"],
            "n_rows": len(rows), "raw_sha256": cell["raw_sha256"],
            "gt_ids": gt_ids,
            "discriminating": discriminating,
            "input": base, "product": prod,
            "input_k10": base10, "product_k10": prod10,
            "liveness_empty": {"hits": empty["hits"],
                               "recall": empty["recall"],
                               "retention": empty["retention"]},
            "liveness_oracle": {"hits": oracle["hits"],
                                "recall": oracle["recall"],
                                "retention": oracle["retention"],
                                "coverage": oracle["coverage"]},
            "rerank_seconds": round(elapsed, 6),
            "n_product_returned": len(product_order),
            "product_rerank_method": rerank_prov.get("method"),
            "product_rerank_remote_head_recall": (
                (rerank_prov.get("remote_head_recall") or {}).get("n_spliced")),
        }
        if discriminating:
            lost = [g for g, r in prod["ranks"].items()
                    if r is None or r >= K_PRIMARY]
            kept_by_input = [g for g, r in base["ranks"].items()
                             if r is not None and r < K_PRIMARY]
            cell_rec["lost_by_product_k20"] = sorted(set(lost))
            cell_rec["kept_by_input_k20"] = sorted(kept_by_input)
            cell_rec["loss_vs_input"] = sorted(
                set(g for g in kept_by_input) & set(lost))
        cell["doc"] = cell_rec

    record["cells"] = [c["doc"] for c in cells]

    # ---- controls ------------------------------------------------------- #
    record["controls"].append(c1)
    record["controls"].append(c2)

    disc = [c for c in record["cells"] if c["discriminating"]]
    n_gt_total = sum(len(c["gt_ids"]) for c in record["cells"])
    auth_ids = sum(len(gt_for(q, "baseline")) for q in questions.values())
    ctr_ids = sum(len(gt_for(q, "counter")) for q in questions.values())
    present_anywhere = any(c["input"]["n_present"] > 0 for c in record["cells"])
    c5_ok = bool(disc) and auth_ids == 9 and ctr_ids == 28 and present_anywhere
    record["controls"].append(_gate(
        "C5_non_vacuity", c5_ok,
        "" if c5_ok else
        ("zero discriminating cells or frozen ground-truth totals drifted"),
        n_discriminating=len(disc), n_cells=len(record["cells"]),
        authority_ids=auth_ids, known_counter_ids=ctr_ids,
        n_gt_id_cells=n_gt_total))

    c6_ok = c6_replay and determinism_ok
    record["controls"].append(_gate(
        "C6_deterministic_rerank", c6_ok,
        "" if c6_ok else "two replays and/or two reranks disagreed",
        replay_identical=c6_replay, rerank_identical=determinism_ok))

    # C7 reuse accepted predicates over the replayed record (accepted format)
    accepted_record = [{"slug": c["slug"], "status": c["status"],
                        "rows": c["rows"], "query_key": c["query_key"],
                        "language": c["language"]} for c in cells]
    c7_rows = [gates.source_rows_valid(q, accepted_record)
               for q in questions.values()]
    c7_dup = [gates.unique_ids(q, accepted_record) for q in questions.values()]
    c7a_ok = all(g["passed"] for g in c7_rows)  # blocking
    c7b_ok = all(g["passed"] for g in c7_dup)  # reported-only
    record["controls"].append(_gate(
        "C7a_source_validity_blocking", c7a_ok,
        "" if c7a_ok else "accepted source_rows_valid predicate failed",
        source_gates=[g["gate"] for g in c7_rows],
        offenders=[g for g in c7_rows if not g["passed"]][:6]))
    record["controls"].append(_gate(
        "C7b_duplicates_reported_only", c7b_ok,
        "REPORTED_ONLY: duplicate alnum-core failures are known for this frozen "
        "cache and apply to both orderings, so they cannot favour the product in "
        "a relative claim",
        duplicate_gates=[g for g in c7_dup],
        offenders=[g for g in c7_dup if not g["passed"]][:6],
        reported_only=True))

    # C3 metric liveness: empty ordering zeroes every discriminating cell
    c3_bad = [c["query_key"] for c in disc
              if c["liveness_empty"]["recall"] != 0.0
              or c["liveness_empty"]["retention"] != 0.0]
    record["controls"].append(_gate(
        "C3_empty_ranking_zeroes_metric", not c3_bad,
        "" if not c3_bad else f"empty ordering did not zero metrics in {c3_bad}",
        n_discriminating=len(disc), offenders=c3_bad))

    # C4 oracle ordering reaches the achievable ceiling
    c4_bad = [c["query_key"] for c in disc
              if c["liveness_oracle"]["retention"] != 1.0
              or abs((c["liveness_oracle"]["recall"] or 0)
                     - (c["input"]["coverage"] or 0)) > 1e-12]
    record["controls"].append(_gate(
        "C4_oracle_ordering_reaches_achievable_ceiling", not c4_bad,
        "" if not c4_bad else
        f"oracle ordering missed retention=1.0 / recall=coverage in {c4_bad}",
        n_discriminating=len(disc), offenders=c4_bad,
        note=("recall is normalised by the FULL frozen gt set, so the achievable "
              "ceiling for a partial-coverage corpus is coverage, not 1.0; "
              "retention's ceiling is 1.0")))

    # R1 latency (report only, never a threshold)
    record["rerank_latency_reported_only"] = {
        "cells": len(rerank_seconds),
        "mean_seconds": round(sum(rerank_seconds) / max(len(rerank_seconds), 1), 6),
        "max_seconds": round(max(rerank_seconds) if rerank_seconds else 0.0, 6),
        "total_seconds": round(sum(rerank_seconds), 6),
        "threshold_applied": False,
        "note": "no rerank latency budget exists in the frozen spec; inventing one "
                "would be a new bar. Published for the lane's latency requirement."}

    # ---- claim ---------------------------------------------------------- #
    losses_by_cell = []
    for c in disc:
        base, prod = c["input"], c["product"]
        if (prod["retention"] is not None and base["retention"] is not None
                and prod["retention"] < base["retention"]):
            losses_by_cell.append({
                "query_key": c["query_key"],
                "input_retention": base["retention"],
                "product_retention": prod["retention"],
                "loss_vs_input": c.get("loss_vs_input", []),
                "lost_by_product_k20": c.get("lost_by_product_k20", []),
            })

    def micro(key_input: str, key_product: str) -> dict:
        bi = sum(c[key_input]["hits"] for c in disc)
        pi = sum(c[key_product]["hits"] for c in disc)
        denom = sum(c[key_input]["n_present"] for c in disc)
        return {"input_hits": bi, "product_hits": pi, "present_denominator": denom,
                "input_retention": (bi / denom) if denom else None,
                "product_retention": (pi / denom) if denom else None}

    agg = {"all": micro("input", "product")}
    for ch in frozen.CHANNELS:
        sub = [c for c in disc if c["channel"] == ch]
        if sub:
            agg[ch] = {"input_hits": sum(c["input"]["hits"] for c in sub),
                       "product_hits": sum(c["product"]["hits"] for c in sub),
                       "n_cells": len(sub)}
    lang_leg = []
    for lang in frozen.LANGUAGES:
        sub = [c for c in disc if c["language"] == lang]
        bi = sum(c["input"]["hits"] for c in sub)
        pi = sum(c["product"]["hits"] for c in sub)
        lang_leg.append({"language": lang, "n_cells": len(sub),
                         "input_hits": bi, "product_hits": pi,
                         "holds": not (bi > 0 and pi < bi)})

    agg_ok = (agg["all"]["product_hits"] >= agg["all"]["input_hits"])
    lang_ok = all(x["holds"] for x in lang_leg)
    record["claim"] = {
        "rule": ("(a) every discriminating cell product_retention@20 >= "
                 "input_retention@20; (b) micro-aggregate product_hits@20 >= "
                 "input_hits@20 over discriminating cells; (c) no language with "
                 "input_hits@20 > 0 has product_hits@20 < input_hits@20"),
        "product_arm": "product.query.relevance.rerank_product_bundle",
        "n_discriminating_cells": len(disc),
        "n_cells_not_measured": len(record["cells"]) - len(disc),
        "losses_by_cell": losses_by_cell,
        "aggregate": agg,
        "language_leg": lang_leg,
        "rule_a_no_cell_loss": not losses_by_cell,
        "rule_b_aggregate": agg_ok,
        "rule_c_language": lang_ok,
    }

    # ---- prior arm comparison (REPORTED-ONLY, never enters the verdict) -- #
    prior_path = repo / PRIOR_RESULT_RELPATH
    if prior_path.is_file():
        try:
            prior = json.loads(prior_path.read_text(encoding="utf-8"))
            prior_claim = prior.get("claim") or {}
            record["prior_arm_comparison_reported_only"] = {
                "file": PRIOR_RESULT_RELPATH,
                "sha256": sha256_file(prior_path),
                "prior_run_id": prior.get("run_id"),
                "prior_product_arm": prior.get("product_arm")
                or "product.query.retrieval.retrieve",
                "prior_verdict": prior.get("verdict"),
                "prior_aggregate": prior_claim.get("aggregate"),
                "prior_losses_by_cell": prior_claim.get("losses_by_cell"),
                "prior_language_leg": prior_claim.get("language_leg"),
                "this_run_aggregate": record["claim"]["aggregate"],
                "this_run_losses_by_cell": losses_by_cell,
                "this_run_language_leg": lang_leg,
                "note": ("Reported only. The prior result is read from the committed "
                         "record verbatim; this run is never blended into it and the "
                         "claim-side rules above use only this run's input-vs-product "
                         "orderings."),
            }
        except Exception as exc:
            record["prior_arm_comparison_reported_only"] = {
                "file": PRIOR_RESULT_RELPATH,
                "error": f"{type(exc).__name__}: {exc}",
            }

    record["rehash_after_execution"] = {
        "spec_sha256": sha256_file(spec_path),
        "hypothesis_sha256": sha256_file(hyp_path),
        "spec_unchanged": sha256_file(spec_path) == SPEC_SHA256,
        "hypothesis_unchanged": sha256_file(hyp_path) == HYPOTHESIS_SHA256,
    }

    # ---- verdict -------------------------------------------------------- #
    controls_ok = (c1["passed"] and c2["passed"] and c6_ok and c5_ok and
                   not c3_bad and not c4_bad and c7a_ok)
    if not controls_ok:
        failed = []
        if not c1["passed"]: failed.append(c1["gate"])
        if not c2["passed"]: failed.append(c2["gate"])
        if not c6_ok: failed.append("C6_deterministic_rerank")
        if not c5_ok: failed.append("C5_non_vacuity")
        if c3_bad: failed.append("C3_empty_ranking_zeroes_metric")
        if c4_bad: failed.append("C4_oracle_ordering_reaches_achievable_ceiling")
        if not c7a_ok: failed.append("C7a_source_validity_blocking")
        record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["failed_controls"] = failed
    elif losses_by_cell or not agg_ok or not lang_ok:
        record["verdict"] = "PRODUCT_FALSIFIED_RECALL_LOSS"
        record["exit_code"] = EXIT_FALSIFIED
        record["failed_controls"] = []
    else:
        record["verdict"] = "BENCHMARK_VALID_NO_FALSIFICATION"
        record["exit_code"] = EXIT_OK
        record["failed_controls"] = []

    record["n_controls"] = len(record["controls"])
    record["n_controls_passed"] = sum(1 for c in record["controls"] if c["passed"])
    record["human_gate_ready"] = False
    record["no_174k_benchmark_rerun"] = True
    return record["exit_code"], record


def _emit(out: Path | None, record: dict) -> None:
    payload = json.dumps(record, indent=2, ensure_ascii=False, sort_keys=False)
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload + "\n", encoding="utf-8")
    print(payload)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--product-root", default=None)
    ap.add_argument("--repo", type=Path, default=REPO_ROOT)
    args = ap.parse_args(argv)
    code, record = run(args.run_id, args.out, args.product_root, args.repo)
    _emit(args.out, record)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
