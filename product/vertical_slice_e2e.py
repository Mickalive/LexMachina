#!/usr/bin/env python3
"""End-to-end check of the CANONICAL one-command query-map vertical slice.

The README's product front door is::

    python product/query_app.py --port 8787          # live OpenCaseLaw
    python product/query_app.py --fixture --port 8787  # offline, deterministic

``product/progressive_smoke.py`` drives ``product/server.py --query-mode``
(the larger preserved server) and ``product/slice_smoke.py`` drives the LIVE
path; nothing exercised ``query_app.py`` itself over a real socket, so a
regression in the documented one-command command could ship unnoticed.

This instrument boots ``query_app.py --fixture`` as a real subprocess and
drives it exactly the way the browser does:

    /api/health -> / -> /api/query/start -> /api/query/status
                -> /api/query/expand  -> /api/query/enrich
                -> /api/query/bundle

and checks the canonical product obligations on the bytes that come back:

  1. a query-specific first-page MAP (decisions + clusters + finite x/y);
  2. a SOURCED answer whose cited decision ids resolve to decisions that are
     actually in the bundle (no citation into the void);
  3. an independent COUNTER-AUTHORITY pass that ran and published its counts
     through the owning module's predicates;
  4. SOURCE LINKS and relation edges so every point/detail is clickable back
     to the public decision;
  5. a QUERY_MAP_MVP §7 proximity explanation: every rendered point names its
     bounded nearest neighbours as drawn, and those neighbours resolve inside
     the bundle.

Everything runs offline in fixture mode: no network, no paid inference.

Usage
-----
    python3 product/vertical_slice_e2e.py --run-id <id>   # write artifact
    python3 product/vertical_slice_e2e.py --json          # print only

Exit code is 0 only when every check passes.  ``evaluate_bundle`` is a pure
function so the unit test can feed it a mutated bundle and prove the checker
actually discriminates (a checker that cannot fail is not evidence).
"""
from __future__ import annotations

import argparse
import json
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

APP = ROOT / "product" / "query_app.py"
OUT_DIR = ROOT / "results" / "product" / "vertical_slice"
FIXTURE_QUERY = "Kündigung Mietvertrag Mietrecht"

# QUERY_MAP_MVP 9A budgets we can assert locally (fixture upstream is local, so
# the "after the first upstream page arrives" local budget applies to the whole
# first-page call).  Upstream OpenCaseLaw latency is measured elsewhere and is
# NEVER claimed here.
BUDGET_S = {
    "boot_lt_60": 60.0,
    "first_page_lt_120": 120.0,
    "local_first_page_lt_1_5": 1.5,
    "expand_lt_180": 180.0,
    "enrich_lt_300": 300.0,
    "bundle_lt_30": 30.0,
}


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _get(port: int, path: str, timeout: float = 60.0):
    url = f"http://127.0.0.1:{port}{path}"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers or {}), exc.read()


def _json(port: int, path: str, timeout: float = 60.0) -> dict:
    status, _headers, body = _get(port, path, timeout=timeout)
    if status != 200:
        raise AssertionError(f"{path} -> HTTP {status}: {body[:400]!r}")
    return json.loads(body.decode("utf-8"))


class _App:
    """The shipped one-command app, launched exactly as the README launches it."""

    def __init__(self) -> None:
        self.port = _free_port()
        self.proc: subprocess.Popen | None = None
        self.log = ""
        self.boot_s = 0.0

    def __enter__(self) -> "_App":
        started = time.time()
        self.proc = subprocess.Popen(
            [sys.executable, str(APP), "--fixture", "--port", str(self.port)],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        deadline = time.time() + BUDGET_S["boot_lt_60"]
        while time.time() < deadline:
            if self.proc.poll() is not None:
                out = self.proc.stdout.read() if self.proc.stdout else ""
                raise AssertionError("query_app exited before /api/health:\n" + out[-4000:])
            try:
                status, _h, _b = _get(self.port, "/api/health", timeout=5)
                if status == 200:
                    self.boot_s = round(time.time() - started, 3)
                    return self
            except Exception:  # noqa: BLE001 - not up yet
                time.sleep(0.2)
        raise AssertionError("query_app did not answer /api/health in budget")

    def __exit__(self, *_exc) -> None:
        if self.proc is not None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if self.proc is not None and self.proc.stdout is not None:
            self.log = self.proc.stdout.read() or ""


# ---------------------------------------------------------------------------
# Pure evaluation: feed it bundles, get back failures.  No I/O, so the unit
# test can mutate an input and prove the checker discriminates.
# ---------------------------------------------------------------------------

def evaluate_bundle(bundle: dict, status: dict, timings: dict) -> list[str]:
    """Return the list of failed obligations for one enriched bundle + status."""
    failures: list[str] = []
    decisions = bundle.get("decisions") or []
    ids = {str(d.get("decision_id") or "") for d in decisions}
    counts = (status.get("counts") or {})

    def fail(name: str, detail) -> None:
        failures.append(f"{name}: {detail}")

    # 1. query-specific map
    if len(decisions) < 10:
        fail("map_has_decisions", f"n={len(decisions)}")
    clusters = bundle.get("clusters") or []
    if not clusters:
        fail("map_has_clusters", "0 clusters")
    unlabelled = [c for c in clusters if not (c.get("label") or c.get("name"))]
    if clusters and len(unlabelled) == len(clusters):
        fail("cluster_labels_present", f"0/{len(clusters)} labelled")
    if decisions:
        bad_xy = [d for d in decisions
                 if not isinstance(d.get("x"), (int, float))
                 or not isinstance(d.get("y"), (int, float))]
        if bad_xy:
            fail("map_points_have_numeric_xy", f"{len(bad_xy)}/{len(decisions)}")
        if not all(str(d.get("decision_id") or "") for d in decisions):
            fail("map_points_have_ids", "a decision has no decision_id")

    # 2. sourced answer whose citations resolve inside the bundle
    answer = bundle.get("answer") or {}
    if answer.get("status") != "ready":
        fail("answer_status_ready", answer.get("status"))
    prose = answer.get("prose") or answer.get("answer") or answer.get("text") or ""
    statements = answer.get("statements") or []
    if not (str(prose).strip() and statements):
        fail("answer_carries_text", {"prose_chars": len(prose),
                                     "statements": len(statements)})
    cited = [str(x) for x in (answer.get("cited_decision_ids")
                              or answer.get("cited") or [])]
    if not cited:
        fail("answer_has_citations", 0)
    dangling = [c for c in cited if c not in ids]
    if dangling:
        fail("answer_citations_resolve_in_bundle",
             f"{len(dangling)}/{len(cited)} dangling: {dangling[:3]}")

    # 3. independent counter-authority pass ran and published its counts
    #    (the count keys are owned by query_app's status payload:
    #     ``counter_authorities`` / ``counter_status_bearing_rows``)
    if "counter_authorities" not in counts:
        fail("counter_pass_publishes_counts", sorted(counts))
    if "counter_status_bearing_rows" not in counts:
        fail("counter_pass_publishes_bearing_rows", sorted(counts))
    prov = bundle.get("provenance") or {}
    if "adversarial_retrieval" not in prov:
        fail("counter_pass_provenance_present", sorted(prov)[:8])

    # 4. source links + relations so the map is clickable back to the source
    with_url = [d for d in decisions if str(d.get("source_url") or "").strip()]
    if decisions and not with_url:
        fail("decisions_carry_source_urls", 0)
    if not (bundle.get("relations") or []):
        fail("relations_present_for_selection", 0)

    # budgets are reported, not guessed: a missing timing is a failure so the
    # artifact can never silently claim an unmeasured budget.
    if "first_page_total_s" not in timings:
        fail("first_page_timing_recorded", sorted(timings))
    elif timings["first_page_total_s"] >= BUDGET_S["local_first_page_lt_1_5"]:
        fail("local_first_page_within_1_5s", timings["first_page_total_s"])

    # 5. QUERY_MAP_MVP §7 minimum semantics: spatial proximity must be
    #    explainable from the bundle's own bytes — every rendered point names
    #    its bounded nearest neighbours as drawn, and every named neighbour is
    #    a decision that is actually in the map.
    prox = bundle.get("proximity") or {}
    entries = prox.get("entries") or {}
    if prox.get("applied") is not True:
        fail("proximity_explanation_present", f"applied={prox.get('applied')}")
    elif decisions:
        missing = [str(d.get("decision_id")) for d in decisions
                   if not isinstance(entries.get(str(d.get("decision_id"))), list)]
        if missing:
            fail("proximity_explanation_present",
                 f"{len(missing)}/{len(decisions)} rows without entries: "
                 f"{missing[:3]}")
        dangling = sorted({str(e.get("neighbor_id"))
                           for row in entries.values() for e in (row or [])
                           if str(e.get("neighbor_id")) not in ids})
        if dangling:
            fail("proximity_neighbours_resolve_in_bundle",
                 f"{len(dangling)} unknown: {dangling[:3]}")
    return failures


def run(run_id: str) -> dict:
    checks: list[dict] = []
    timings: dict[str, float] = {}
    failures: list[str] = []

    def check(name: str, ok: bool, detail) -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        if not ok:
            failures.append(f"{name}: {detail}")

    with _App() as app:
        t0 = time.time()
        health = _json(app.port, "/api/health")
        timings["health_s"] = round(time.time() - t0, 3)
        check("health_fixture_mode", health.get("fixture_mode") is True,
              health.get("fixture_mode"))
        check("health_pipeline_stages",
              (health.get("stages") or []) == ["first_page", "expand", "enrich"],
              health.get("stages"))
        timings["server_boot_s"] = app.boot_s
        check("server_boot_within_60s", app.boot_s < BUDGET_S["boot_lt_60"],
              app.boot_s)

        # the actual page the jurist opens
        t0 = time.time()
        status_code, headers, body = _get(app.port, "/", timeout=30)
        timings["index_s"] = round(time.time() - t0, 3)
        page = body.decode("utf-8", "replace")
        check("index_served_as_html",
              status_code == 200 and (headers.get("Content-Type") or "")
              .startswith("text/html") and len(body) > 0,
              f"HTTP {status_code} bytes={len(body)}")
        for marker in ("id=\"q\"", "id=\"cv\"", "api/query/start"):
            check(f"index_contains_{marker.strip(chr(34))}",
                  marker in page, marker)

        # --- first-page map -------------------------------------------------
        q = urllib.parse.quote(FIXTURE_QUERY)
        t0 = time.time()
        start = _json(app.port, f"/api/query/start?q={q}&n=100",
                      timeout=BUDGET_S["first_page_lt_120"])
        timings["first_page_s"] = round(time.time() - t0, 3)
        run_id_seen = start.get("run_id") or ""
        check("start_returns_run_id", bool(run_id_seen), run_id_seen[:80])
        first = start.get("bundle") or {}
        first_rows = first.get("decisions") or []
        check("first_page_nonempty", len(first_rows) >= 10, len(first_rows))
        check("first_page_has_clusters", bool(first.get("clusters")),
              len(first.get("clusters") or []))

        # --- status / expand / enrich --------------------------------------
        t0 = time.time()
        status = _json(app.port, f"/api/query/status?run_id={run_id_seen}",
                       timeout=30)
        timings["status_s"] = round(time.time() - t0, 3)
        check("status_reports_jobs", "expand" in (status.get("jobs") or {}),
              sorted(status.get("jobs") or {}))

        t0 = time.time()
        try:
            expand = _json(app.port,
                           f"/api/query/expand?run_id={run_id_seen}"
                           f"&wait_s={int(BUDGET_S['expand_lt_180'])}",
                           timeout=BUDGET_S["expand_lt_180"])
            expand_err = None
        except AssertionError as exc:
            expand, expand_err = {}, str(exc)
        timings["expand_s"] = round(time.time() - t0, 3)
        check("expand_completed", expand_err is None,
              (expand_err or (expand.get("job") or {}).get("status")))

        t0 = time.time()
        try:
            enrich = _json(app.port,
                           f"/api/query/enrich?run_id={run_id_seen}"
                           f"&wait_s={int(BUDGET_S['enrich_lt_300'])}",
                           timeout=BUDGET_S["enrich_lt_300"])
            enrich_err = None
        except AssertionError as exc:
            enrich, enrich_err = {}, str(exc)
        timings["enrich_s"] = round(time.time() - t0, 3)
        check("enrich_completed", enrich_err is None,
              (enrich_err or (enrich.get("job") or {}).get("status")))

        # --- the bundle the browser actually reads --------------------------
        t0 = time.time()
        payload = _json(app.port, f"/api/query/bundle?run_id={run_id_seen}",
                        timeout=BUDGET_S["bundle_lt_30"])
        timings["bundle_s"] = round(time.time() - t0, 3)
        bundle = payload.get("bundle") or {}
        status = payload.get("status") or status

        # 9A timing inputs recorded from the product's own provenance (the
        # first-page local total is published as ``local_total_s``; upstream
        # OpenCaseLaw time is a separate key and is never claimed here).
        prov_timing = ((bundle.get("provenance") or {}).get("timing")
                       or status.get("timing") or {})
        if isinstance(prov_timing.get("first_page_total_s"), (int, float)):
            timings["first_page_total_s"] = float(prov_timing["first_page_total_s"])
        elif isinstance(prov_timing.get("local_total_s"), (int, float)):
            timings["first_page_total_s"] = float(prov_timing["local_total_s"])
        for key in ("expand_total_s", "expand_local_s", "enrich_total_s",
                    "local_map_s", "upstream_retrieval_s"):
            if isinstance(prov_timing.get(key), (int, float)):
                timings[key] = float(prov_timing[key])

        # --- canonical obligations -----------------------------------------
        bundle_failures = evaluate_bundle(bundle, status, timings)
        # Record every canonical obligation as its own flat check, whether it
        # passed or failed, so the artifact reads as a checklist rather than
        # as a list of surprises.
        failed_names = {f.split(":", 1)[0] for f in bundle_failures}
        for failure in bundle_failures:
            name, _, detail = failure.partition(":")
            check(name, False, detail.strip())
        obligations = [
            "map_has_decisions", "map_has_clusters", "cluster_labels_present",
            "map_points_have_numeric_xy", "answer_status_ready",
            "answer_carries_text", "answer_has_citations",
            "answer_citations_resolve_in_bundle",
            "counter_pass_publishes_counts",
            "counter_pass_publishes_bearing_rows",
            "counter_pass_provenance_present",
            "decisions_carry_source_urls",
            "relations_present_for_selection",
            "first_page_timing_recorded", "local_first_page_within_1_5s",
            "proximity_explanation_present",
            "proximity_neighbours_resolve_in_bundle",
        ]
        for name in obligations:
            if not any(c["check"] == name for c in checks):
                check(name, name not in failed_names,
                      "obligation satisfied" if name not in failed_names
                      else next(f for f in bundle_failures
                                if f.startswith(name)))

    verdict = "PASS" if not failures else "FAIL"
    return {
        "schema": "product-vertical-slice-e2e/1",
        "run_id": run_id,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "entry_point": "python3 product/query_app.py --fixture --port <free> "
                       "(the README one-command path)",
        "query": FIXTURE_QUERY,
        "network": "none (fixture mode: local cache replay + fixture generation)",
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "checks": checks,
        "timings_s": timings,
        "budgets_9a": {
            "server_boot_lt_60s": timings.get("server_boot_s", 999)
            < BUDGET_S["boot_lt_60"],
            "local_first_page_lt_1_5s": timings.get("first_page_total_s", 999)
            < BUDGET_S["local_first_page_lt_1_5"],
            "upstream_open caselaw": "not measured here (fixture replay); "
                                     "live upstream latency stays deferred",
        },
        "failures": failures,
        "verdict": verdict,
        "claim_ceiling": (
            "Engineering end-to-end check of the shipped one-command query-map "
            "slice in fixture mode over a real socket: it proves the first-page "
            "map, the sourced answer with in-bundle citations, the "
            "counter-authority counts and the source links exist in the bytes "
            "the browser reads. It makes no live OpenCaseLaw latency claim, no "
            "answer-quality claim, no legal-usefulness claim, no frozen-bar or "
            "serve claim; the fail-closed posture is unchanged."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run-id", default="dev")
    ap.add_argument("--json", action="store_true", help="print only")
    args = ap.parse_args(argv)
    result = run(args.run_id)
    if not args.json:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = OUT_DIR / f"CYCLE_{args.run_id}_vertical_slice_e2e.json"
        out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                       encoding="utf-8")
        print(f"{result['verdict']}: {result['checks_passed']}/"
              f"{result['checks_total']} checks -> {out}")
        for failure in result["failures"]:
            print(f"  FAIL {failure}")
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
