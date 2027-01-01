"""End-to-end fixture smoke for the shipped query_app.py server.

This proves the canonical MVP slice is runnable as one local command:
    python product/query_app.py --fixture --port 8787

It spawns the real server process, drives the same progressive API the
browser uses, and asserts the returned bundle contains a sourced answer,
counter-authority/status signals, clusters, coordinates and source links.
Offline/deterministic (fixture retrieval + fixture generation), no paid APIs.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERVER = ROOT / "product" / "query_app.py"
QUERY = "Kündigung Mietvertrag Mietrecht"


def _get_json(url: str, timeout: float = 60.0):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def test_query_app_fixture_serves_clickable_mvp_slice():
    proc = subprocess.Popen(
        [sys.executable, "-u", str(SERVER), "--fixture", "--port", "8879", "--quiet"],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        # wait for health
        deadline = time.time() + 30
        health = None
        while time.time() < deadline:
            if proc.poll() is not None:
                out = proc.stdout.read() if proc.stdout else ""
                raise AssertionError(f"server exited early:\n{out}")
            try:
                health = _get_json("http://127.0.0.1:8879/api/health", timeout=5)
                if health.get("ok"):
                    break
            except Exception:
                time.sleep(0.2)
        assert health and health.get("ok") is True
        assert health.get("fixture_mode") is True

        # index serves the UI
        with urllib.request.urlopen("http://127.0.0.1:8879/", timeout=10) as r:
            html = r.read().decode("utf-8", errors="ignore")
        assert "canvas" in html.lower()
        assert "/api/query/start" in html
        assert 'id="q"' in html

        # start -> map-ready bundle
        q = urllib.parse.quote(QUERY)
        start = _get_json(f"http://127.0.0.1:8879/api/query/start?q={q}&n=30", timeout=60)
        run_id = start["run_id"]
        b0 = start["bundle"]
        assert len(b0["decisions"]) >= 10
        assert len(b0.get("clusters") or []) >= 1
        assert b0.get("provenance", {}).get("phase") == "map_ready"
        assert all("x" in d and "y" in d for d in b0["decisions"])
        assert all(d.get("canonical_url") for d in b0["decisions"])

        # expand (wait)
        exp = _get_json(f"http://127.0.0.1:8879/api/query/expand?run_id={run_id}&wait_s=60", timeout=120)
        b1 = exp["bundle"]
        assert len(b1["decisions"]) >= len(b0["decisions"])

        # enrich (wait) -> sourced answer + counter pass
        enr = _get_json(f"http://127.0.0.1:8879/api/query/enrich?run_id={run_id}&wait_s=120", timeout=180)
        b2 = enr["bundle"]
        ans = b2.get("answer") or {}
        assert ans.get("status") == "ready"
        cited = ans.get("cited_decision_ids") or []
        assert len(cited) >= 1
        # answer text is exposed as `prose` (and/or structured statements)
        answer_text = (ans.get("prose") or ans.get("text") or "").strip()
        assert answer_text
        # cited ids resolve to decisions in bundle
        ids = {d.get("decision_id") for d in b2["decisions"]}
        assert set(cited).issubset(ids)

        # counter-authority/status signals present (may include cited/candidate rows)
        statuses = [d.get("counter_status") for d in b2["decisions"]]
        assert any(s and s != "none" for s in statuses)

        # clusters and coords preserved
        assert len(b2.get("clusters") or []) >= 1
        assert all("x" in d and "y" in d for d in b2["decisions"])
        assert all(d.get("canonical_url") for d in b2["decisions"])

        # bundle endpoint returns same run
        got = _get_json(f"http://127.0.0.1:8879/api/query/bundle?run_id={run_id}", timeout=10)
        assert got["bundle"]["query"] == b2["query"]

        # status endpoint reports done
        st = _get_json(f"http://127.0.0.1:8879/api/query/status?run_id={run_id}", timeout=10)
        assert st["jobs"]["enrich"]["status"] == "done"
        assert st["counts"]["decisions"] == len(b2["decisions"])

        # blocking convenience endpoint also works (used by scripts/smoke)
        one = _get_json(f"http://127.0.0.1:8879/api/query/run?q={q}&n=20", timeout=120)
        assert len(one.get("decisions") or []) >= 10
        assert (one.get("answer") or {}).get("status") == "ready"
        assert len((one.get("answer") or {}).get("cited_decision_ids") or []) >= 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
            proc.wait(timeout=5)
