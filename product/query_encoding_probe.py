#!/usr/bin/env python3
"""Verify deterministic query-encoding normalization on the offline slice.

    python3 product/query_encoding_probe.py \
        --out results/product/query_encoding_normalization/CYCLE_52700786391_normalization_probe.json

No network, no model call, no cache writes and no bundle file mutation.  Reuses
``product.query_cache_delta_audit.probe_canonical_replay`` (same non-loopback
trap and FileCache spy) on the clean canonical query and on the two mojibake
variants observed in snapshot 52695506124, then checks the adversarial probe
planner on mojibake-bearing answer prose.  This is a product capability probe,
not an audit gate and not a frozen-bar measurement.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import query_cache_delta_audit as da  # noqa: E402
from product.query import query_encoding as qenc  # noqa: E402
from product.query.adversarial_retrieval import plan_adversarial_queries  # noqa: E402
from product.query.pipeline import run_query_initial  # noqa: E402
from product.query.bundle import validate_bundle  # noqa: E402

CANONICAL_QUERY = "Kündigung Mietvertrag Mietrecht"
UPPER_MOJIBAKE = "KÃ¼ndigung Mietvertrag Mietrecht"
LOWER_MOJIBAKE_MARKERS = (
    "kã¼ndigung mietvertrag mietrecht Ausnahme Grenze "
    "Rechtsmissbrauch Treu und Glauben Einschränkung"
)
SCHEMA = "product-query-encoding-normalization-probe/1"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _plan_check() -> dict[str, Any]:
    prose = (
        "Bei KÃ¼ndigung des Mietvertrags kã¼ndigung mietvertrag mietrecht "
        "gilt Treu und Glauben; Einschränkung und Ausnahme sind zu prüfen."
    )
    clean, prov = qenc.normalize_query(prose)
    plan = plan_adversarial_queries(CANONICAL_QUERY, clean)
    dirty_plan = plan_adversarial_queries(CANONICAL_QUERY, prose)
    dirty_probes = [p["query"] for p in dirty_plan]
    clean_probes = [p["query"] for p in plan]
    return {
        "prose_normalized": clean != prose,
        "provenance": prov,
        "plan_count": len(plan),
        "probes_clean": (
            len(plan) == 4
            and not any(qenc.MOJIBAKE_PAIR_RE.search(q) for q in clean_probes)),
        "direct_caller_probes_also_clean": (
            len(dirty_plan) == 4
            and not any(qenc.MOJIBAKE_PAIR_RE.search(q) for q in dirty_probes)),
        "sample_probe": clean_probes[0] if clean_probes else "",
    }


def probe() -> dict[str, Any]:
    top_n = 150
    evidence = 12
    probes: dict[str, Any] = {}
    bundle_signatures: dict[str, dict[str, Any]] = {}
    # The two queries equivalent to the canonical clean query are replayed
    # end-to-end offline and compared byte-for-byte on their bundle digest.
    for label, raw in (("canonical_clean", CANONICAL_QUERY),
                       ("upper_mojibake", UPPER_MOJIBAKE)):
        probes[label] = da.probe_canonical_replay(raw, top_n, evidence, [])
        bundle = run_query_initial(raw, top_n=top_n, retrieval_mode="offline")
        digest = hashlib.sha256(
            json.dumps(bundle, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        # Timing and the new query_encoding provenance are expected to differ;
        # compare the substantive map/answer payload so content identity is
        # proven without hiding the provenance.
        content = {k: bundle.get(k) for k in
                   ("query", "decisions", "clusters", "relations", "answer")
                   if k in bundle}
        content_sha = hashlib.sha256(
            json.dumps(content, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        bundle_signatures[label] = {
            "bundle_sha256": digest,
            "substantive_content_sha256": content_sha,
            "query": bundle.get("query"),
            "query_encoding_provenance": (bundle.get("provenance") or {}).get("query_encoding"),
            "validate_errors": validate_bundle(bundle),
            "n_decisions": len(bundle.get("decisions") or []),
            "n_clusters": len(bundle.get("clusters") or []),
        }
    clean_sig = bundle_signatures["canonical_clean"]
    identity = (
        bundle_signatures["upper_mojibake"]["substantive_content_sha256"]
        == clean_sig["substantive_content_sha256"]
        and bundle_signatures["upper_mojibake"]["validate_errors"] == []
        and (bundle_signatures["upper_mojibake"]["query_encoding_provenance"] or {}).get("normalized") is True
    )
    clean_unchanged = (
        clean_sig["query_encoding_provenance"] is None
        and clean_sig["validate_errors"] == []
    )
    # The lowercased mojibake + clean counter-intent markers variant is a
    # distinct retrieval query, so it is checked at the normalization boundary
    # rather than against canonical offline cache keys.
    lower_repaired, lower_prov = qenc.normalize_query(LOWER_MOJIBAKE_MARKERS)
    lower_ok = (
        lower_repaired == (
            "kündigung mietvertrag mietrecht Ausnahme Grenze "
            "Rechtsmissbrauch Treu und Glauben Einschränkung")
        and not qenc.MOJIBAKE_PAIR_RE.search(lower_repaired)
        and (lower_prov or {}).get("normalized") is True
    )
    plan = _plan_check()
    guard_ok = all(
        p["network_guard"]["non_loopback_trap_armed"]
        and p["network_guard"]["cache_writes_observed"] == 0
        for p in probes.values()
    )
    status = "PASS" if (identity and clean_unchanged and lower_ok
                        and plan["probes_clean"]
                        and plan["direct_caller_probes_also_clean"] and guard_ok) else "FAIL"
    return {
        "schema": SCHEMA,
        "generated_at": _now(),
        "run_id": "52700786391",
        "direction_version": 68,
        "status": status,
        "input_queries": {
            "canonical_clean": CANONICAL_QUERY,
            "upper_mojibake": UPPER_MOJIBAKE,
            "lower_mojibake_markers": LOWER_MOJIBAKE_MARKERS,
        },
        "checks": {
            "normalized_variant_bundle_identical_to_clean": identity,
            "clean_query_byte_unchanged_no_provenance": clean_unchanged,
            "lower_mojibake_markers_repaired_cleanly": lower_ok,
            "adversarial_plan_clean": plan["probes_clean"],
            "adversarial_direct_caller_clean": plan["direct_caller_probes_also_clean"],
            "non_loopback_trap_armed_and_zero_writes": guard_ok,
        },
        "lower_mojibake_markers": {
            "repaired": lower_repaired,
            "provenance": lower_prov,
        },
        "bundle_signatures": bundle_signatures,
        "adversarial_plan": plan,
        "replay_probes": probes,
        "claim_ceiling": (
            "Offline deterministic normalization probe only. No fresh network "
            "retrieval, no frozen bar, no audit gate, no serve verdict and no "
            "claim about live OpenCaseLaw latency or answer quality."
        ),
        "source_sha256": {
            "product/query/query_encoding.py": _sha(REPO_ROOT / "product/query/query_encoding.py"),
            "product/query/pipeline.py": _sha(REPO_ROOT / "product/query/pipeline.py"),
            "product/server.py": _sha(REPO_ROOT / "product/server.py"),
            "product/query/adversarial_retrieval.py": _sha(
                REPO_ROOT / "product/query/adversarial_retrieval.py"),
        },
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True, help="output JSON path")
    args = ap.parse_args(argv)
    out = Path(args.out)
    if not out.is_absolute():
        out = REPO_ROOT / out
    report = probe()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(f"[{'PASS' if report['status'] == 'PASS' else 'FAIL'}] "
          f"{report['status']} -> {out}")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
