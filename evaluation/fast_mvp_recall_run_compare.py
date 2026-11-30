"""Append-only comparison of two committed FAST-MVP recall benchmark records.

Reuses the frozen comparison schema of run 40261335674 without re-deriving any
frozen metric. Only reads committed result JSONs; writes one new JSON under the
caller-specified output path. Latency and environment fields are explicitly
reported-only and never used to soften a verdict.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

FIELDS = (
    "verdict",
    "exit_code",
    "claim.rule",
    "claim.n_discriminating_cells",
    "claim.aggregate",
    "claim.losses_by_cell",
    "claim.language_leg",
    "failed_controls",
    "n_controls",
    "n_controls_passed",
    "frozen_hypothesis_sha256",
    "frozen_spec_sha256",
)
CELL_FIELDS = (
    "query_key",
    "channel",
    "language",
    "slug",
    "raw_sha256",
    "discriminating",
    "input",
    "product",
    "input_k10",
    "product_k10",
    "liveness_empty",
    "liveness_oracle",
    "n_product_returned",
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def at(record: dict, dotted: str):
    node = record
    for part in dotted.split("."):
        node = node[part]
    return node


def compare(current: dict, prior: dict, current_id: str, prior_id: str) -> dict:
    fields = {}
    for field in FIELDS:
        a, b = at(prior, field), at(current, field)
        fields[field] = {
            f"prior_{prior_id}": a,
            f"current_{current_id}": b,
            "identical": json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True),
        }

    prior_cells = {c["query_key"]: c for c in prior["cells"]}
    current_cells = {c["query_key"]: c for c in current["cells"]}
    differing = []
    for key in sorted(prior_cells.keys() | current_cells.keys()):
        a, b = prior_cells.get(key), current_cells.get(key)
        if a is None or b is None:
            differing.append({"query_key": key, "reason": "cell absent on one side"})
            continue
        diffs = {
            field: {"prior": a.get(field), "current": b.get(field)}
            for field in CELL_FIELDS
            if json.dumps(a.get(field), sort_keys=True) != json.dumps(b.get(field), sort_keys=True)
        }
        if diffs:
            differing.append({"query_key": key, "fields": diffs})
    return {
        "field_comparison": fields,
        "all_fields_identical": all(v["identical"] for v in fields.values()),
        "n_cells_compared": len(prior_cells.keys() | current_cells.keys()),
        "cells_differing": differing,
        "n_cells_differing": len(differing),
        "reported_only": {
            "prior_rerank_latency": prior.get("rerank_latency_reported_only"),
            "current_rerank_latency": current.get("rerank_latency_reported_only"),
            "prior_numeric_environment": prior.get("numeric_environment"),
            "current_numeric_environment": current.get("numeric_environment"),
            "rule": "latency and numeric environment are disclosed, never scored, never used to soften a verdict",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--prior-run-id", required=True)
    parser.add_argument("--current-record", type=Path, required=True)
    parser.add_argument("--prior-record", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    current = json.loads(args.current_record.read_text(encoding="utf-8"))
    prior = json.loads(args.prior_record.read_text(encoding="utf-8"))
    if current["run_id"] != args.run_id or prior["run_id"] != args.prior_run_id:
        raise SystemExit("run id mismatch between CLI and committed records")
    if current["product_mount_head"] == prior["product_mount_head"]:
        raise SystemExit("refusing comparison: product head did not change")

    result = {
        "schema": "lex-evaluation-recall-run-comparison/1",
        "run_id": args.run_id,
        "prior_run": args.prior_run_id,
        "prior_record_sha256": sha256_file(args.prior_record),
        "current_record_sha256": sha256_file(args.current_record),
        "prior_product_mount_head": prior["product_mount_head"],
        "current_product_mount_head": current["product_mount_head"],
        "no_frozen_metric_rederived": True,
        "no_universal_174k_benchmark_rerun": True,
    }
    result.update(compare(current, prior, args.run_id, args.prior_run_id))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in (
        "schema", "run_id", "prior_run", "prior_product_mount_head",
        "current_product_mount_head", "all_fields_identical",
        "n_cells_compared", "n_cells_differing",
    )}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
