"""Reproducible artifact for enrich-stage progress reporting (FAST-MVP, v68).

Runs the deterministic fixture pipeline and records the stage trail that the
shipped server now exposes through ``/api/query/status``.  Offline only: no
network, no model, no paid inference.

    python product/enrich_progress_probe.py            # CYCLE_unknown.json
    python product/enrich_progress_probe.py 48927945967
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

PRODUCT = Path(__file__).resolve().parent
REPO_ROOT = PRODUCT.parent
for _p in (str(PRODUCT), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from query import enrich_query_bundle, run_query_first_page  # noqa: E402
from query.gate_admissibility import (  # noqa: E402
    counter_authority_count,
    counter_status_bearing_count,
)

QUERY = "Kündigung Mietvertrag Mietrecht"
OUT_DIR = REPO_ROOT / "results" / "product" / "enrich_progress"


def main(run_id: str) -> int:
    trail: list[dict] = []
    t0 = time.time()

    def progress(stage: str, info: dict) -> None:
        trail.append({
            "stage": stage,
            "elapsed_s": round(time.time() - t0, 4),
            "info": {k: info[k] for k in sorted(info) if k in {
                "model", "method", "cited", "n_candidates", "retrieval_mode",
                "evidence_count",
            }},
        })

    first = run_query_first_page(QUERY, top_n=60, retrieval_mode="fixture")
    final = enrich_query_bundle(
        first,
        retrieval_mode="fixture",
        fixture_generation=True,
        progress=progress,
    )

    record = {
        "run_id": run_id,
        "direction_version": 68,
        "capability": "enrich-stage progress reporting (QUERY_MAP_MVP §9A)",
        "mode": "fixture",
        "query": QUERY,
        "deterministic": True,
        "network": False,
        "stage_trail": trail,
        "stages": [s["stage"] for s in trail],
        "answer_status": final["answer"]["status"],
        "answer_method": final["answer"].get("method"),
        "n_decisions": len(final["decisions"]),
        "n_clusters": len(final.get("clusters") or []),
        "counter_authorities": counter_authority_count(final["decisions"]),
        "counter_status_bearing_rows": counter_status_bearing_count(final["decisions"]),
        "enrich_total_s": final.get("provenance", {}).get("timing", {}).get("enrich_total_s"),
        "server_job_detail": {
            "surfaced_by": "product/query_app.py::_enrich_task -> /api/query/status jobs.enrich.detail",
            "fields": ["stage", "stages_seen", "model", "method", "cited",
                       "n_candidates", "retrieval_mode"],
        },
        # Motivating measurement from this cycle's live smoke (before the fix):
        # the enrich job detail stayed {} until completion.  Recorded as an
        # observation, not a claim about the fixed build's live latency.
        "motivating_live_observation": {
            "query": QUERY,
            "enrich_elapsed_s": 348.6,
            "job_detail_during_run": {},
            "answer_status": "degraded",
            "answer_method": "concept_coverage_extractive_v1",
            "counter_authorities": 7,
            "n_decisions": 147,
            "n_clusters": 8,
            "note": "pre-fix observation; live extractive/answer reliability and latency remain deferred as directed",
        },
        "claim_ceiling": (
            "Observability only. No retrieval, answer-quality, legal-usefulness, "
            "frozen-bar, packet or serve claim. The stage trail explains which "
            "leg a slow enrich is in; it never changes the bundle."
        ),
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"CYCLE_{run_id}.json"
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"artifact": str(path.relative_to(REPO_ROOT)),
                      "stages": record["stages"],
                      "answer_status": record["answer_status"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "unknown"))
