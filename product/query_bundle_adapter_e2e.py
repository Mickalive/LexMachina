#!/usr/bin/env python3
"""End-to-end check of the ``query_result_bundle`` adapter seam.

Why this exists
---------------
Snapshot d00b792d (producer run 50275528910) added four routes to
``product/query_app.py`` so the *existing* map shell can consume a query-
specific result set instead of the legacy universal-174k map:

    /data/bundle.json        -> the current query_result_bundle
    /data/visualization.json -> decisions + clusters + relations + bounds
    /api/overview            -> counts/languages/bounds for the status bar
    /api/map                 -> the renderMap payload (decisions/clusters/...)

Those routes were shipped with no test.  This instrument boots the README's
one-command entry point (``python3 product/query_app.py --fixture``), runs a
real query over a socket, and checks that all four views agree with the same
bundle the browser reads at ``/api/query/bundle``.  ``evaluate_adapter`` is
pure so the unit test can mutate each view and prove the checker discriminates
(a check that cannot fail is not evidence).

Upstream OpenCaseLaw latency is not measured here: fixture mode replays a
local cache.  No live/answer-quality/legal-usefulness/frozen-bar/serve claim is
made.  REUSE-FIRST: the server harness is imported from vertical_slice_e2e.

Usage
-----
    python3 product/query_bundle_adapter_e2e.py --json
    python3 product/query_bundle_adapter_e2e.py --run-id 50278215348
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import vertical_slice_e2e as vse  # noqa: E402

FIXTURE_QUERY = vse.FIXTURE_QUERY  # one canonical query, no second fixture
OUT_DIR = ROOT / "results" / "product" / "vertical_slice"
SCHEMA = "product-query-bundle-adapter-e2e/1"
SCHEMA_ONE_SHOT = "product-query-bundle-adapter-one-shot/1"
ADAPTER_ROUTES = (
    "/data/bundle.json", "/data/visualization.json",
    "/api/overview", "/api/map",
)


def _body_text(body: Any) -> str:
    return body.decode("utf-8", "replace") if isinstance(body, (bytes, bytearray)) else body


def evaluate_adapter(bundle: dict, data_bundle: dict, viz: dict,
                     overview: dict, map_data: dict) -> list[str]:
    """Return failed obligations for the four adapter views of one bundle.

    Pure: no I/O, no clock.  Each check names the invariant it enforces so a
    caller can show which mutation a run detects.
    """
    failures: list[str] = []

    decisions = bundle.get("decisions") or []
    clusters = bundle.get("clusters") or []
    relations = bundle.get("relations") or []

    # 1. /data/bundle.json is the SAME bundle the browser reads.
    if not data_bundle:
        failures.append("data_bundle_present: empty")
    else:
        if (data_bundle.get("query") or "") != (bundle.get("query") or ""):
            failures.append("data_bundle_query_matches: "
                            f"{data_bundle.get('query')!r} != {bundle.get('query')!r}")
        if len(data_bundle.get("decisions") or []) != len(decisions):
            failures.append("data_bundle_decision_count_matches: "
                            f"{len(data_bundle.get('decisions') or [])} != {len(decisions)}")

    # 2. /data/visualization.json carries the mapped set with finite bounds.
    if not viz:
        failures.append("viz_present: empty")
    else:
        vd = viz.get("decisions") or []
        if len(vd) != len(decisions):
            failures.append("viz_decision_count_matches: "
                            f"{len(vd)} != {len(decisions)}")
        if len(viz.get("clusters") or []) != len(clusters):
            failures.append("viz_cluster_count_matches:  mismatch")
        if len(viz.get("relations") or []) != len(relations):
            failures.append("viz_relation_count_matches: mismatch")
        bounds = viz.get("bounds") or {}
        required_bounds = ("x_min", "x_max", "y_min", "y_max")
        if not all(isinstance(bounds.get(k), (int, float))
                   and math.isfinite(bounds[k]) for k in required_bounds):
            failures.append("viz_bounds_finite: missing/non-finite bound")
        else:
            # bounds must actually contain every mapped point
            for d in vd:
                x, y = d.get("x"), d.get("y")
                if not (isinstance(x, (int, float)) and isinstance(y, (int, float))
                        and math.isfinite(x) and math.isfinite(y)):
                    failures.append(f"viz_points_finite: {d.get('decision_id')}")
                    break
                if not (bounds["x_min"] <= x <= bounds["x_max"]
                        and bounds["y_min"] <= y <= bounds["y_max"]):
                    failures.append(f"viz_bounds_contain_points: {d.get('decision_id')}")
                    break
        summary = viz.get("summary") or {}
        if summary.get("n_decisions") != len(decisions):
            failures.append("viz_summary_count_matches: mismatch")

    # 3. /api/overview agrees with the visualization summary.
    if not overview:
        failures.append("overview_present: empty")
    else:
        if overview.get("n_decisions") != len(decisions):
            failures.append("overview_decision_count_matches: "
                            f"{overview.get('n_decisions')} != {len(decisions)}")
        if overview.get("n_clusters") != len(clusters):
            failures.append("overview_cluster_count_matches: mismatch")
        if not isinstance(overview.get("bounds"), dict):
            failures.append("overview_bounds_present: missing")

    # 4. /api/map is the renderMap payload: decisions + clusters + relations.
    if not map_data:
        failures.append("map_present: empty")
    else:
        if len(map_data.get("decisions") or []) != len(decisions):
            failures.append("map_decision_count_matches: mismatch")
        if len(map_data.get("clusters") or []) != len(clusters):
            failures.append("map_cluster_count_matches: mismatch")
        if len(map_data.get("relations") or []) != len(relations):
            failures.append("map_relation_count_matches: mismatch")
        if not isinstance(map_data.get("summary"), dict):
            failures.append("map_summary_present: missing")

    return failures


_OBLIGATIONS = [
    "data_bundle_present", "data_bundle_query_matches",
    "data_bundle_decision_count_matches", "viz_present",
    "viz_decision_count_matches", "viz_cluster_count_matches",
    "viz_relation_count_matches", "viz_bounds_finite", "viz_points_finite",
    "viz_bounds_contain_points", "viz_summary_count_matches",
    "overview_present", "overview_decision_count_matches",
    "overview_cluster_count_matches", "overview_bounds_present",
    "map_present", "map_decision_count_matches", "map_cluster_count_matches",
    "map_relation_count_matches", "map_summary_present",
]


def run(run_id: str) -> dict[str, Any]:
    checks: list[dict] = []
    timings: dict[str, float] = {}
    failures: list[str] = []

    def check(name: str, ok: bool, detail: Any) -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        if not ok:
            failures.append(f"{name}: {detail}")

    with vse._App() as app:
        health = vse._json(app.port, "/api/health")
        check("adapter_server_fixture_mode", health.get("fixture_mode") is True,
              health.get("fixture_mode"))

        # Before any query the adapter has nothing to serve (404, not stale data).
        for path in ("/data/bundle.json", "/data/visualization.json",
                     "/api/overview", "/api/map"):
            code, _h, body = vse._get(app.port, path)
            check(f"cold_{path.strip('/').replace('/', '_')}_no_data",
                  code == 404, f"HTTP {code}")

        # Run one real query, the same way the browser does.
        q = urllib.parse.quote(FIXTURE_QUERY)
        start = vse._json(app.port,
                          f"/api/query/start?q={q}&n=100",
                          timeout=vse.BUDGET_S["first_page_lt_120"])
        rid = start.get("run_id") or ""
        check("start_returns_run_id", bool(rid), rid[:80])
        for name in ("expand", "enrich"):
            vse._json(app.port,
                      f"/api/query/{name}?run_id={rid}&wait_s=180", timeout=200)
        payload = vse._json(app.port, f"/api/query/bundle?run_id={rid}")
        bundle = payload.get("bundle") or {}

        adapter: dict[str, dict] = {}
        for path in ("/data/bundle.json", "/data/visualization.json",
                     "/api/overview", "/api/map"):
            adapter[path] = vse._json(app.port, path)

    adapter_failures = evaluate_adapter(
        bundle,
        adapter.get("/data/bundle.json") or {},
        adapter.get("/data/visualization.json") or {},
        adapter.get("/api/overview") or {},
        adapter.get("/api/map") or {},
    )
    failed_names = {f.split(":", 1)[0] for f in adapter_failures}
    for failure in adapter_failures:
        name, _, detail = failure.partition(":")
        check(name, False, detail.strip())
    for name in _OBLIGATIONS:
        if not any(c["check"] == name for c in checks):
            check(name, name not in failed_names, "obligation satisfied")

    verdict = "PASS" if not failures else "FAIL"
    return {
        "schema": SCHEMA,
        "run_id": run_id,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "entry_point": "python3 product/query_app.py --fixture --port <free>",
        "query": FIXTURE_QUERY,
        "network": "none (fixture mode: local cache replay)",
        "adapter_routes": [
            "/data/bundle.json", "/data/visualization.json",
            "/api/overview", "/api/map",
        ],
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "checks": checks,
        "bundle_decisions": len(bundle.get("decisions") or []),
        "bundle_clusters": len(bundle.get("clusters") or []),
        "bundle_relations": len(bundle.get("relations") or []),
        "failures": failures,
        "verdict": verdict,
        "claim_ceiling": (
            "Engineering socket check that the four query_result_bundle adapter "
            "routes added in snapshot d00b792d serve ONE coherent query-specific "
            "result set to the existing map shell. No live OpenCaseLaw latency, "
            "answer-quality, legal-usefulness, frozen-bar or serve claim is made; "
            "fail-closed posture unchanged."
        ),
    }


def run_one_shot(run_id: str) -> dict[str, Any]:
    """Check that the one-shot ``/api/query/run`` entry point seeds the adapter.

    The progressive ``/api/query/start`` path calls ``_remember``; the README's
    documented one-command query uses ``/api/query/run``.  Before run
    50285904403 the latter never populated ``_LATEST_BUNDLE``/``_LATEST_VIZ``,
    so every map-shell route stayed cold (404) after a completed one-shot
    query.  This check is pure over a real fixture socket and fails if either
    the cold contract or the warm coherence contract is broken.
    """
    checks: list[dict] = []
    failures: list[str] = []

    def check(name: str, ok: bool, detail: Any) -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        if not ok:
            failures.append(f"{name}: {detail}")

    with vse._App() as app:
        health = vse._json(app.port, "/api/health")
        check("one_shot_server_fixture_mode", health.get("fixture_mode") is True,
              health.get("fixture_mode"))

        # Cold: before any query the adapter serves nothing (404, not stale).
        for path in ADAPTER_ROUTES:
            code, _h, _b = vse._get(app.port, path)
            check(f"one_shot_cold_{path.strip('/').replace('/', '_')}_no_data",
                  code == 404, f"HTTP {code}")

        # One-shot query, the README's documented entry point.
        q = urllib.parse.quote(FIXTURE_QUERY)
        code, _h, body = vse._get(app.port, f"/api/query/run?q={q}&n=60")
        check("one_shot_run_http_200", code == 200, f"HTTP {code}")
        run_payload = json.loads(_body_text(body))
        rid = run_payload.get("run_id") or ""
        check("one_shot_returns_run_id", bool(rid), rid[:80])
        check("one_shot_has_decisions",
              len(run_payload.get("decisions") or []) >= 10,
              len(run_payload.get("decisions") or []))

        # Warm: all four map-shell routes now serve the same result set.
        adapter: dict[str, dict] = {}
        for path in ADAPTER_ROUTES:
            wcode, _wh, wbody = vse._get(app.port, path)
            check(f"one_shot_warm_{path.strip('/').replace('/', '_')}_http_200",
                  wcode == 200, f"HTTP {wcode}")
            adapter[path] = json.loads(_body_text(wbody))

        # The run_id must also address the same bundle via the browser route.
        browser_payload = json.loads(_body_text(
            vse._get(app.port, f"/api/query/bundle?run_id={rid}")[2]))
        browser_bundle = browser_payload.get("bundle") or {}

    adapter_failures = evaluate_adapter(
        browser_bundle,
        adapter.get(ADAPTER_ROUTES[0]) or {},
        adapter.get(ADAPTER_ROUTES[1]) or {},
        adapter.get(ADAPTER_ROUTES[2]) or {},
        adapter.get(ADAPTER_ROUTES[3]) or {},
    )
    for failure in adapter_failures:
        name, _, detail = failure.partition(":")
        check(name, False, detail.strip())

    verdict = "PASS" if not failures else "FAIL"
    return {
        "schema": SCHEMA_ONE_SHOT,
        "run_id": run_id,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "entry_point": "python3 product/query_app.py --fixture --port <free>",
        "query_endpoint": "/api/query/run?q=<fixture>&n=60",
        "query": FIXTURE_QUERY,
        "network": "none (fixture mode: local cache replay)",
        "adapter_routes": list(ADAPTER_ROUTES),
        "seed_run_id": rid,
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "checks": checks,
        "bundle_decisions": len(browser_bundle.get("decisions") or []),
        "failures": failures,
        "verdict": verdict,
        "claim_ceiling": (
            "Engineering socket check that the documented one-shot /api/query/run "
            "entry point seeds the same query_result_bundle adapter as the "
            "progressive path, so the map shell's four routes serve one coherent "
            "query-specific result set. No live OpenCaseLaw latency, answer-quality, "
            "legal-usefulness, frozen-bar or serve claim; fail-closed posture unchanged."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", default="manual")
    ap.add_argument("--json", action="store_true", help="print only the JSON")
    ap.add_argument("--out", default="", help="optional artifact path")
    ap.add_argument("--one-shot", action="store_true",
                    help="check the /api/query/run one-shot adapter seed instead")
    args = ap.parse_args(argv)
    result = run_one_shot(args.run_id) if args.one_shot else run(args.run_id)
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    if args.json:
        print(text)
    else:
        print(f"verdict={result['verdict']} "
              f"checks={result['checks_passed']}/{result['checks_total']}")
        for f in result["failures"]:
            print("  FAIL", f)
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
