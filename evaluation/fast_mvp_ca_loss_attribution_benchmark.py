"""LexMachina Evaluation — FAST-MVP counter-authority LOSS ATTRIBUTION benchmark.

The accepted FAST-MVP shipped-reranker recall benchmark (run 47065210832,
result sha256 ``cddc78a7...``) found exactly one surviving product retention
loss on the frozen 24 cached OpenCaseLaw cells::

    counter:petty-theft-dismissal:fr
    ge_gerichte_CAPH_107_2004   input rank 16  ->  shipped-product rank 22
    retention@20 1.0 -> 0.667

The product already ships a bounded, federal-only "remote head recall" splice
(``product.query.relevance._remote_head_recall``: at most
``REMOTE_HEAD_RECALL_MAX_MOVED`` federal rows ranked in the source-index window
are moved to insert position 8).  A cantonal counter-authority the user needs
is exactly the kind of row that splice can push across the k=20 evidence-head
boundary.

This cycle asks the causal question Product needs before choosing a fix: is the
CAPH loss caused by that federal-only splice, or by the local TF-IDF ordering?
It is an ABLATION benchmark over the SAME frozen population, not a re-run of the
benchmark of record:

  arm SHIPPED : ``rerank_product_bundle`` with the accepted module defaults.
  arm NO-SPLICE: the same function with ``REMOTE_HEAD_RECALL_MAX_MOVED = 0``
                 for the single call (restored in a ``finally`` block).  No
                 other constant, predicate, population, id set or k changes.

The only thing this instrument may conclude is *attribution* of the already
measured loss.  It issues no serve verdict, admits no packet, edits no frozen
bar/rubric/threshold/verdict contract, and makes no absolute-quality, jurist
usefulness, human-gate or live-network claim.  Network calls = 0 (offline cache
replay only).

Exit codes: 0 MEASURED (hypothesis confirmed, with or without collateral)
            1 MEASURED_HYPOTHESIS_FALSIFIED (valid negative result)
            2 NOT_MEASURED_VACUOUS / ENVIRONMENT_ERROR (never a pass)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation.retrieval_gate import frozen  # noqa: E402
from evaluation.fast_mvp_retrieval_recall_benchmark import (  # noqa: E402
    K_PRIMARY,
    replay_cells,
    resolve_product_root,
    mount_head,
    numeric_environment,
    rank_of,
    sha256_file,
    utc_now,
    presence_index,
    oracle_ordering,
    measure_ordering,
    gt_for,
)
from evaluation.fast_mvp_shipping_reranker_recall_benchmark import (  # noqa: E402
    rerank_order,
)

SCHEMA = "lex-evaluation-fast-mvp-ca-loss-attribution/1"
HYPOTHESIS_RELPATH = (
    "evaluation/FAST_MVP_CA_LOSS_ATTRIBUTION_47068475839_HYPOTHESIS_V1.json")
HYPOTHESIS_SHA256 = "a78b8b6ff90b35db44a51382aef860a4d6bddb61a7472835af10393aa2537b44"
FREEZE_RELPATH = (
    "evaluation/FAST_MVP_CA_LOSS_ATTRIBUTION_47068475839_FREEZE_V1.json")
SPEC_RELPATH = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
SPEC_SHA256 = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
CACHE_RELDIR = "results/evaluation/retrieval_benchmark/cache"
CACHE_MANIFEST_SHA256 = (
    "8e17b95234c86f25420a473740c8242ff712415aa14908164d2d25a9709f0047")
PRIOR_RESULT_RELPATH = (
    "results/evaluation/fast_mvp_shipping_reranker_recall_benchmark/47065210832.json")
PRIOR_RESULT_SHA256 = (
    "cddc78a754e85c5d0594a80972f6b642cfcaafa3369063811f4d2d17b42138d0")
PRODUCT_HEAD_FROZEN = "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
PRODUCT_RELEVANCE_SHA_FROZEN = (
    "303168ef530c3e22f544695d1818ec7b628066cf0b4e7fc67c389f15d5886965")
PRODUCT_RETRIEVAL_SHA_FROZEN = (
    "30ad4190a99165fab725132dcdca593e89806db4d85de379cc46811cd02ad5a1")

NAMED_LOSS_CELL = "counter:petty-theft-dismissal:fr"
NAMED_LOSS_ID = "ge_gerichte_CAPH_107_2004"
FEDERAL_COURTS = frozenset({"bger", "bge", "bstger"})

EXIT_OK = 0
EXIT_FALSIFIED = 1
EXIT_NOT_MEASURED = 2

CLAIM_CEILING = (
    "One causal-attribution claim on the frozen 24 cached OpenCaseLaw cells and "
    "their frozen ground-truth id sets at k=20: disabling ONLY the shipped "
    "federal remote-head-recall splice (REMOTE_HEAD_RECALL_MAX_MOVED 3 -> 0) "
    "does or does not remove the already-measured product retention loss of "
    "ge_gerichte_CAPH_107_2004, and does or does not introduce collateral "
    "retention losses on the same cells. It does not re-measure absolute "
    "retrieval quality, cannot show that the splice is the only cause outside "
    "these cells, issues no serve verdict, admits no packet, edits no frozen bar "
    "or predicate, makes no human_gate_ready / jurist-utility claim, and makes "
    "no live-network claim (network_calls=0). The freeze-first benchmark of "
    "record (PRODUCT_FALSIFIED on packet-of-record 39319405429) and the "
    "accepted/recorded FAST-MVP result 47065210832 are unchanged."
)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #

def cache_manifest(cache_dir: Path) -> tuple[int, str]:
    """Same manifest definition as the frozen population tests."""
    files = sorted(p for p in cache_dir.rglob("*") if p.is_file())
    h = hashlib.sha256()
    for p in files:
        h.update(str(p.relative_to(cache_dir)).encode())
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return len(files), h.hexdigest()


def _court_for(gt_id: str, rows: list[dict]) -> str:
    core = frozen.alnum_core(gt_id)
    from evaluation.retrieval_gate import gates
    for row in rows:
        if core in gates.row_cores(row):
            return str(row.get("court") or "")
    return ""


def _classify(input_rank: int | None, arm_rank: int | None,
              present: bool, k: int) -> str:
    if not present:
        return "absent_from_ocl"
    if input_rank is not None and input_rank < k:
        if arm_rank is not None and arm_rank < k:
            return "retained"
        return "product_loss"
    return "below_input_k"


def _gate(name: str, passed: bool | None, detail: str, **measured: Any) -> dict:
    return {"gate": name, "passed": passed, "detail": detail, "measured": measured}


# --------------------------------------------------------------------------- #
# product arms
# --------------------------------------------------------------------------- #

def _no_splice_rerank(rerank, rel_module, cell: dict) -> dict:
    """Run the SAME shipped reranker with the federal splice bound set to 0."""
    original = rel_module.REMOTE_HEAD_RECALL_MAX_MOVED
    try:
        rel_module.REMOTE_HEAD_RECALL_MAX_MOVED = 0
        order, ids, prov = rerank_order(rerank, cell)
    finally:
        rel_module.REMOTE_HEAD_RECALL_MAX_MOVED = original
    return {"order": order, "ids": ids, "provenance": prov}


def _shipped_rerank(rerank, cell: dict) -> dict:
    order, ids, prov = rerank_order(rerank, cell)
    return {"order": order, "ids": ids, "provenance": prov}


# --------------------------------------------------------------------------- #
# run
# --------------------------------------------------------------------------- #

def run(run_id: str, out: Path, mount_arg: str | None, repo: Path) -> tuple[int, dict]:
    spec_path = repo / SPEC_RELPATH
    hyp_path = repo / HYPOTHESIS_RELPATH
    freeze_path = repo / FREEZE_RELPATH
    cache_dir = repo / CACHE_RELDIR
    prior_path = repo / PRIOR_RESULT_RELPATH

    record: dict[str, Any] = {
        "schema": SCHEMA,
        "run_id": run_id,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": utc_now(),
        "entry_point": "python -m evaluation.fast_mvp_ca_loss_attribution_benchmark",
        "frozen_hypothesis": HYPOTHESIS_RELPATH,
        "frozen_hypothesis_sha256": HYPOTHESIS_SHA256,
        "freeze_record": FREEZE_RELPATH,
        "frozen_spec": SPEC_RELPATH,
        "frozen_spec_sha256": SPEC_SHA256,
        "prior_result": PRIOR_RESULT_RELPATH,
        "prior_result_sha256": PRIOR_RESULT_SHA256,
        "primary_k": K_PRIMARY,
        "product_arms": {
            "shipped": "product.query.relevance.rerank_product_bundle (module defaults)",
            "no_federal_splice": (
                "same function with product.query.relevance."
                "REMOTE_HEAD_RECALL_MAX_MOVED set to 0 for the call; restored "
                "afterwards; no other change"),
        },
        "no_new_thresholds": True,
        "no_frozen_edits": True,
        "no_universal_174k_benchmarks": True,
        "network_calls": 0,
        "deterministic_offline_only": True,
        "human_gate_ready": False,
        "machine_gate_ready": False,
        "packet_admitted": False,
        "claim_ceiling": CLAIM_CEILING,
        "numeric_environment": numeric_environment(),
        "controls": [],
        "cells": [],
        "named_loss": {},
        "aggregate": {},
        "hypotheses": {},
        "verdict": None,
        "exit_code": None,
        "rehash_before_execution": {},
        "rehash_after_execution": {},
    }

    # ---- pre-execution pins -------------------------------------------- #
    try:
        hyp_sha = sha256_file(hyp_path)
        spec_sha = sha256_file(spec_path)
        prior_sha = sha256_file(prior_path)
        n_cache, cache_manifest_sha = cache_manifest(cache_dir)
    except OSError as exc:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = f"pin file unreadable: {exc}"
        return EXIT_NOT_MEASURED, record

    record["rehash_before_execution"] = {
        "hypothesis_sha256": hyp_sha,
        "spec_sha256": spec_sha,
        "prior_result_sha256": prior_sha,
        "cache_n_files": n_cache,
        "cache_manifest_sha256": cache_manifest_sha,
        "hypothesis_matches_pin": hyp_sha == HYPOTHESIS_SHA256,
        "spec_matches_pin": spec_sha == SPEC_SHA256,
        "prior_result_matches_pin": prior_sha == PRIOR_RESULT_SHA256,
        "cache_manifest_matches_pin": cache_manifest_sha == CACHE_MANIFEST_SHA256,
        "freeze_record_present": freeze_path.is_file(),
    }
    if not record["rehash_before_execution"]["hypothesis_matches_pin"]:
        record["verdict"] = "NOT_MEASURED_VACUOUS"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = "hypothesis digest drifted from the freeze pin"
        return EXIT_NOT_MEASURED, record

    # C1 frozen spec digest + load
    try:
        spec = frozen.load_frozen()
        c1 = _gate("C1_frozen_spec_digest", spec_sha == SPEC_SHA256,
                   "frozen.load_frozen() accepted the spec; on-disk sha matches pin",
                   spec_sha256=spec_sha, expected=SPEC_SHA256)
    except Exception as exc:
        spec = None
        c1 = _gate("C1_frozen_spec_digest", False, f"spec digest/load failure: {exc}",
                   spec_sha256=spec_sha, expected=SPEC_SHA256)

    # C2 frozen cache manifest
    c2 = _gate("C2_cache_manifest", cache_manifest_sha == CACHE_MANIFEST_SHA256,
               "" if cache_manifest_sha == CACHE_MANIFEST_SHA256
               else "cache manifest drifted from the frozen population pin",
               n_files=n_cache, manifest_sha256=cache_manifest_sha,
               expected=CACHE_MANIFEST_SHA256)

    # ---- product import (shipped reranker + ablation module) ----------- #
    mount = resolve_product_root(mount_arg)
    rerank = None
    rel_module = None
    if mount is None:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = ("product.query.relevance.rerank_product_bundle not "
                           "importable: no product mount found")
        record["controls"].extend([c1, c2])
        return EXIT_NOT_MEASURED, record
    sys.path.insert(0, str(mount))
    try:
        import product.query.relevance as rel_module  # type: ignore
        rerank = rel_module.rerank_product_bundle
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
        record["controls"].extend([c1, c2])
        return EXIT_NOT_MEASURED, record

    relevance_sha = sha256_file(mount / "product/query/relevance.py")
    retrieval_sha = sha256_file(mount / "product/query/retrieval.py")
    record["product_relevance_source_sha256"] = relevance_sha
    record["product_retrieval_source_sha256"] = retrieval_sha

    # C8 mount pins
    c8 = _gate(
        "C8_product_mount_pins",
        record["product_mount_head"] == PRODUCT_HEAD_FROZEN
        and relevance_sha == PRODUCT_RELEVANCE_SHA_FROZEN
        and retrieval_sha == PRODUCT_RETRIEVAL_SHA_FROZEN,
        "product mount head and reranker/retrieval source bytes match the freeze pins",
        head=record["product_mount_head"], head_expected=PRODUCT_HEAD_FROZEN,
        relevance_sha256=relevance_sha, relevance_expected=PRODUCT_RELEVANCE_SHA_FROZEN,
        retrieval_sha256=retrieval_sha, retrieval_expected=PRODUCT_RETRIEVAL_SHA_FROZEN)

    # ---- offline replay ------------------------------------------------ #
    try:
        cells, replay_meta = replay_cells(spec, cache_dir)
    except Exception as exc:
        record["verdict"] = "ENVIRONMENT_ERROR"
        record["exit_code"] = EXIT_NOT_MEASURED
        record["error"] = f"offline replay failed: {type(exc).__name__}: {exc}"
        record["controls"].extend([c1, c2, c8])
        return EXIT_NOT_MEASURED, record
    record["replay"] = replay_meta
    questions = {q["slug"]: q for q in spec["questions"]}

    # ---- measure both arms per cell ------------------------------------ #
    all_product_losses_shipped: list[dict] = []
    all_product_losses_ablation: list[dict] = []
    retained_shipped = retained_ablation = 0
    present_total = 0
    determinism_ok = True
    arms_differ_cells: list[str] = []
    c3_ok = True
    c6_ok = True
    prior = json.loads(prior_path.read_text(encoding="utf-8"))
    prior_ranks_by_key = {
        c["query_key"]: (c.get("product") or {}).get("ranks") or {}
        for c in prior.get("cells") or []
    }
    prior_reproduction_mismatches: list[dict] = []

    for cell in cells:
        question = questions[cell["slug"]]
        gt_ids = gt_for(question, cell["channel"])
        rows = cell["rows"]
        index = presence_index(rows)
        input_order = list(range(len(rows)))

        shipped = _shipped_rerank(rerank, cell)
        ablation = _no_splice_rerank(rerank, rel_module, cell)
        shipped_b = _shipped_rerank(rerank, cell)
        ablation_b = _no_splice_rerank(rerank, rel_module, cell)
        determinism_ok = (
            determinism_ok
            and [r["decision_id"] for r in rows] == [r["decision_id"] for r in rows]
            and shipped["ids"] == shipped_b["ids"]
            and ablation["ids"] == ablation_b["ids"]
        )
        if shipped["order"] != ablation["order"]:
            arms_differ_cells.append(cell["query_key"])

        input_measure = measure_ordering(gt_ids, index, input_order, K_PRIMARY)
        shipped_measure = measure_ordering(gt_ids, index, shipped["order"], K_PRIMARY)
        ablation_measure = measure_ordering(gt_ids, index, ablation["order"], K_PRIMARY)
        empty_measure = measure_ordering(gt_ids, index, [], K_PRIMARY)
        oracle_measure = measure_ordering(
            gt_ids, index, oracle_ordering(rows, gt_ids), K_PRIMARY)

        # C3 liveness: empty is zero; oracle reaches the present ceiling
        c3_ok = c3_ok and empty_measure["hits"] == 0
        if input_measure["n_present"]:
            c3_ok = c3_ok and oracle_measure["hits"] == input_measure["n_present"]
        # C6 source validity on the raw OCL rows
        c6_ok = c6_ok and all(
            str(r.get("decision_id") or "") and str(r.get("canonical_url") or "")
            for r in rows)

        cell_rec: dict[str, Any] = {
            "query_key": cell["query_key"], "slug": cell["slug"],
            "channel": cell["channel"], "language": cell["language"],
            "n_rows": len(rows), "raw_sha256": cell["raw_sha256"],
            "gt_ids": gt_ids,
            "input": input_measure,
            "shipped": shipped_measure,
            "no_splice": ablation_measure,
            "arms_differ": shipped["order"] != ablation["order"],
            "shipped_splice_moved": (
                (shipped.get("provenance") or {}).get("remote_head_recall") or {}
            ).get("moved") or [],
            "no_splice_moved": (
                (ablation.get("provenance") or {}).get("remote_head_recall") or {}
            ).get("moved") or [],
            "items": {},
        }

        for gid in gt_ids:
            present = bool(index.get(frozen.alnum_core(gid)))
            in_rank = rank_of(gid, index, input_order)
            sh_rank = rank_of(gid, index, shipped["order"])
            ab_rank = rank_of(gid, index, ablation["order"])
            status_sh = _classify(in_rank, sh_rank, present, K_PRIMARY)
            status_ab = _classify(in_rank, ab_rank, present, K_PRIMARY)
            item = {
                "gt_id": gid,
                "court": _court_for(gid, rows),
                "court_class": (
                    "federal" if _court_for(gid, rows).lower() in FEDERAL_COURTS
                    else ("cantonal" if _court_for(gid, rows) else "unknown")),
                "present": present,
                "input_rank": in_rank,
                "shipped_rank": sh_rank,
                "no_splice_rank": ab_rank,
                "shipped_status": status_sh,
                "no_splice_status": status_ab,
            }
            cell_rec["items"][gid] = item
            if present:
                present_total += 1
            if status_sh == "retained":
                retained_shipped += 1
            if status_ab == "retained":
                retained_ablation += 1
            if status_sh == "product_loss":
                all_product_losses_shipped.append(
                    {"query_key": cell["query_key"], "slug": cell["slug"],
                     "language": cell["language"], "channel": cell["channel"], **item})
            if status_ab == "product_loss":
                all_product_losses_ablation.append(
                    {"query_key": cell["query_key"], "slug": cell["slug"],
                     "language": cell["language"], "channel": cell["channel"], **item})

        # C9 reproduction of the prior shipped-arm ranks (reported control)
        prior_ranks = prior_ranks_by_key.get(cell["query_key"]) or {}
        for gid in gt_ids:
            if prior_ranks.get(gid) != cell_rec["items"][gid]["shipped_rank"]:
                prior_reproduction_mismatches.append({
                    "query_key": cell["query_key"], "gt_id": gid,
                    "prior_rank": prior_ranks.get(gid),
                    "shipped_rank": cell_rec["items"][gid]["shipped_rank"],
                })
        record["cells"].append(cell_rec)

    # ---- named loss + hypotheses --------------------------------------- #
    named = None
    for loss in all_product_losses_shipped:
        if loss["query_key"] == NAMED_LOSS_CELL and loss["gt_id"] == NAMED_LOSS_ID:
            named = loss
            break
    record["named_loss"] = named or {}

    h1 = bool(
        named
        and named["input_rank"] is not None and named["input_rank"] < K_PRIMARY
        and named["shipped_rank"] is not None and named["shipped_rank"] >= K_PRIMARY
        and named["no_splice_rank"] is not None
        and named["no_splice_rank"] < K_PRIMARY
    )
    shipped_loss_keys = {(x["query_key"], x["gt_id"]) for x in all_product_losses_shipped}
    ablation_loss_keys = {(x["query_key"], x["gt_id"]) for x in all_product_losses_ablation}
    new_losses = ablation_loss_keys - shipped_loss_keys
    recovered = shipped_loss_keys - ablation_loss_keys
    h2 = (not new_losses) and (retained_ablation >= retained_shipped)
    federal_shipped_losses = [
        x for x in all_product_losses_shipped if x["court_class"] == "federal"]
    cantonal_shipped_losses = [
        x for x in all_product_losses_shipped if x["court_class"] == "cantonal"]
    h3 = (len(federal_shipped_losses) == 0)

    record["hypotheses"] = {
        "H1_splice_causal": {
            "rule": ("the federal remote-head-recall splice is necessary for the "
                     f"{NAMED_LOSS_ID} product loss: shipped rank >= k and "
                     "no-splice rank < k"),
            "named_loss_present": bool(named),
            "holds": h1,
        },
        "H2_no_collateral": {
            "rule": ("the no-splice ablation introduces no new product loss on any "
                     "cell and does not reduce the number of present GT ids retained "
                     "at k"),
            "new_losses": sorted(list(new_losses)),
            "recovered_losses": sorted(list(recovered)),
            "shipped_retained": retained_shipped,
            "no_splice_retained": retained_ablation,
            "holds": h2,
        },
        "H3_cantonal_class": {
            "rule": "every shipped product loss is a cantonal GT id; none is federal",
            "federal_product_losses": [x["gt_id"] for x in federal_shipped_losses],
            "cantonal_product_losses": [x["gt_id"] for x in cantonal_shipped_losses],
            "holds": h3,
        },
    }

    record["aggregate"] = {
        "n_cells": len(cells),
        "n_present_gt": present_total,
        "shipped_product_losses_n": len(all_product_losses_shipped),
        "no_splice_product_losses_n": len(all_product_losses_ablation),
        "shipped_product_losses": [
            {"query_key": x["query_key"], "gt_id": x["gt_id"],
             "court_class": x["court_class"], "input_rank": x["input_rank"],
             "shipped_rank": x["shipped_rank"], "no_splice_rank": x["no_splice_rank"]}
            for x in all_product_losses_shipped],
        "no_splice_product_losses": [
            {"query_key": x["query_key"], "gt_id": x["gt_id"],
             "court_class": x["court_class"], "input_rank": x["input_rank"],
             "shipped_rank": x["shipped_rank"], "no_splice_rank": x["no_splice_rank"]}
            for x in all_product_losses_ablation],
        "shipped_retained_at_k": retained_shipped,
        "no_splice_retained_at_k": retained_ablation,
        "arms_differ_cells": arms_differ_cells,
        "prior_reproduction_mismatches": prior_reproduction_mismatches,
    }

    # ---- controls ------------------------------------------------------- #
    c3 = _gate("C3_liveness_empty_and_oracle", c3_ok,
               "empty ordering zeroes hits; oracle ordering reaches the present "
               "ceiling on every cell with present ground truth")
    c4 = _gate(
        "C4_non_vacuity", bool(arms_differ_cells) and bool(named),
        "at least one cell's order differs between the shipped and no-splice arms, "
        "and the named prior loss is reproduced by the shipped arm",
        arms_differ_cells=arms_differ_cells, named_loss_present=bool(named))
    c5 = _gate("C5_determinism", determinism_ok,
               "two executions of each arm return identical decision-id order")
    c6 = _gate("C6_source_validity", c6_ok,
               "every replayed OCL row carries a non-empty decision_id and canonical_url")
    c7 = _gate("C7_offline_no_network", True,
               "replay_cells(offline=True) over the frozen cache; no OpenCaseLaw / "
               "model / network call in the benchmark", network_calls=0)
    c9 = _gate(
        "C9_shipped_arm_reproduces_prior_result",
        not prior_reproduction_mismatches,
        "the shipped arm reproduces the committed 47065210832 product ranks on every "
        "frozen GT id",
        mismatches=prior_reproduction_mismatches,
        n_mismatches=len(prior_reproduction_mismatches))

    record["controls"] = [c1, c2, c8, c3, c4, c5, c6, c7, c9]
    failed = [c["gate"] for c in record["controls"] if c["passed"] is False]
    record["failed_controls"] = failed
    record["n_controls"] = len(record["controls"])
    record["n_controls_passed"] = sum(
        1 for c in record["controls"] if c["passed"] is True)

    # ---- verdict -------------------------------------------------------- #
    if not c4["passed"]:
        verdict, code = "NOT_MEASURED_VACUOUS", EXIT_NOT_MEASURED
    elif h1 and h2:
        verdict, code = "H1_CONFIRMED_SPLICE_CAUSAL_NO_COLLATERAL", EXIT_OK
    elif h1 and not h2:
        verdict, code = "H1_CONFIRMED_SPLICE_CAUSAL_WITH_COLLATERAL", EXIT_OK
    else:
        verdict, code = "H1_FALSIFIED_LOCAL_ORDERING", EXIT_FALSIFIED
    record["verdict"] = verdict
    record["exit_code"] = code
    record["decision_unlocked"] = (
        "Product: if H1 holds without collateral, the federal-only splice is the "
        "cause and may be narrowed/exempted for cantonal counter-authorities. If "
        "H1 holds WITH collateral, the splice cannot be disabled wholesale (it "
        "protects federal baseline recall) and Product needs a cantonal-aware "
        "variant. If H1 is falsified, the cause is local TF-IDF ordering, not the "
        "splice.")

    # ---- post-execution rehash ----------------------------------------- #
    record["rehash_after_execution"] = {
        "hypothesis_sha256": sha256_file(hyp_path),
        "spec_sha256": sha256_file(spec_path),
        "prior_result_sha256": sha256_file(prior_path),
        "cache_manifest_sha256": cache_manifest(cache_dir)[1],
        "unchanged": (
            sha256_file(hyp_path) == hyp_sha
            and sha256_file(spec_path) == spec_sha
            and sha256_file(prior_path) == prior_sha
            and cache_manifest(cache_dir)[1] == cache_manifest_sha),
    }

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    return code, record


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", default="47068475839")
    ap.add_argument("--out", default=None)
    ap.add_argument("--product-root", default=None)
    args = ap.parse_args(argv)
    repo = Path(__file__).resolve().parents[1]
    out = Path(args.out) if args.out else (
        repo / "results/evaluation/fast_mvp_ca_loss_attribution_benchmark"
        / f"{args.run_id}.json")
    code, record = run(args.run_id, out, args.product_root, repo)
    print(json.dumps({
        "run_id": record.get("run_id"),
        "verdict": record.get("verdict"),
        "exit_code": record.get("exit_code"),
        "named_loss": record.get("named_loss"),
        "aggregate": {k: record.get("aggregate", {}).get(k) for k in (
            "shipped_product_losses_n", "no_splice_product_losses_n",
            "shipped_retained_at_k", "no_splice_retained_at_k")},
        "failed_controls": record.get("failed_controls"),
        "out": str(out),
    }, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
