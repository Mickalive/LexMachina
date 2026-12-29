#!/usr/bin/env python3
"""Record the remote-safeguard channel-eligibility measurement.

Before/after audit of the business-judgment-rule offline slice:

* before: the recorded 40247189361 bundle, where the three global leading-case
  giants (``channels=["leading_case"]``, citation counts 6984/5710/4138) were
  lifted by the remote safeguard to ranks 1/2/5 and two of them were cited by
  the sourced answer;
* after: the 52590052521 bundle built by the same offline slice after the
  safeguard required query-relevance channel attribution, where those rows are
  skipped (with explicit provenance disclosure) and the answer cites the
  top-ranked relevance-backed rows instead.

Usage:
    python3 product/safeguard_channel_probe.py [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OLD_BUNDLE = (
    ROOT / "results" / "product" / "offline_slice"
    / "40247189361-business-judgment-rule"
    / "business-judgment-rule.bundle.json"
)
NEW_BUNDLE = (
    ROOT / "results" / "product" / "offline_slice"
    / "52590052521-business-judgment-rule"
    / "business-judgment-rule.bundle.json"
)
DEFAULT_OUT = (
    ROOT / "results" / "product" / "safeguard_channel"
    / "CYCLE_52590052521.json"
)
RUN_ID = "52590052521"


def _leading_case_rows(bundle: dict) -> list[dict]:
    return [
        d for d in bundle.get("decisions") or []
        if list(d.get("channels") or []) == ["leading_case"]
    ]


def _snapshot(bundle: dict) -> dict:
    rows = {d["decision_id"]: d for d in bundle.get("decisions") or []}
    leading = _leading_case_rows(bundle)
    lifted_leading = [
        d["decision_id"] for d in sorted(leading, key=lambda r: r.get("rank", 10**9))
        if d.get("remote_safeguard")
    ]
    answer_ids = list((bundle.get("answer") or {}).get("cited_decision_ids") or [])
    leading_ids = {d["decision_id"] for d in leading}
    prov = ((bundle.get("provenance") or {}).get("product_rerank") or {})
    safeguard = prov.get("remote_safeguard") or {}
    head = (prov.get("remote_head_recall") or {}).get("moved") or []
    return {
        "bundle_query": bundle.get("query"),
        "n_decisions": len(bundle.get("decisions") or []),
        "answer_cited_decision_ids": answer_ids,
        "answer_cited_leading_case_ids": [x for x in answer_ids if x in leading_ids],
        "lifted_leading_case_ids": lifted_leading,
        "leading_case_ranks": {
            d["decision_id"]: d.get("rank")
            for d in sorted(leading, key=lambda r: r.get("rank", 10**9))
        },
        "safeguard": {
            k: safeguard.get(k) for k in (
                "eligible_channels",
                "legacy_rows_without_channels_eligible",
                "n_lifted",
                "lifted_ids",
                "n_skipped_non_relevance_channel",
                "skipped_non_relevance_channel_ids",
            )
        },
        "head_recall_moved_ids": [m.get("decision_id") for m in head],
        "top_ranks": [
            {
                "rank": d.get("rank"),
                "decision_id": d.get("decision_id"),
                "channels": d.get("channels"),
                "remote_safeguard": d.get("remote_safeguard"),
                "remote_head_recall": d.get("remote_head_recall"),
            }
            for d in sorted(bundle.get("decisions") or [],
                            key=lambda r: r.get("rank", 10**9))[:12]
        ],
    }


def build_report(old_bundle: dict, new_bundle: dict) -> dict:
    before = _snapshot(old_bundle)
    after = _snapshot(new_bundle)
    return {
        "schema": "product-safeguard-channel-audit/1",
        "run_id": RUN_ID,
        "claim_ceiling": (
            "OFFLINE WIRING/AUDIT EVIDENCE ONLY: recorded-fixture replay of "
            "query -> bundle -> rerank -> answer; no frozen gate, no live "
            "retrieval claim and no legal-usefulness claim."
        ),
        "before": {
            "bundle": str(OLD_BUNDLE.relative_to(ROOT)),
            "lifted_leading_case_ids": before["lifted_leading_case_ids"],
            "answer_cited_leading_case_ids": before["answer_cited_leading_case_ids"],
            "answer_cited_decision_ids": before["answer_cited_decision_ids"],
            "leading_case_ranks": before["leading_case_ranks"],
        },
        "after": {
            "bundle": str(NEW_BUNDLE.relative_to(ROOT)),
            "lifted_leading_case_ids": after["lifted_leading_case_ids"],
            "skipped_non_relevance_channel_ids": (
                after["safeguard"].get("skipped_non_relevance_channel_ids") or []
            ),
            "answer_cited_decision_ids": after["answer_cited_decision_ids"],
            "leading_case_ranks": after["leading_case_ranks"],
            "head_recall_moved_ids": after["head_recall_moved_ids"],
            "top_ranks": after["top_ranks"],
            "safeguard": after["safeguard"],
        },
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--old", default=str(OLD_BUNDLE))
    ap.add_argument("--new", default=str(NEW_BUNDLE))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args(argv)
    old_bundle = json.loads(Path(args.old).read_text(encoding="utf-8"))
    new_bundle = json.loads(Path(args.new).read_text(encoding="utf-8"))
    report = build_report(old_bundle, new_bundle)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True),
                   encoding="utf-8")
    print(f"wrote {out}")
    print(json.dumps({
        "before_lifted": report["before"]["lifted_leading_case_ids"],
        "before_cited_leading": report["before"]["answer_cited_leading_case_ids"],
        "after_lifted": report["after"]["lifted_leading_case_ids"],
        "after_skipped": report["after"]["skipped_non_relevance_channel_ids"],
        "after_cited": report["after"]["answer_cited_decision_ids"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
