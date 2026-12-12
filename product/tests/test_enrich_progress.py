"""Enrich-stage progress reporting for the query-map product (FAST-MVP, v68).

QUERY_MAP_MVP §9A requires the slow answer/counter-authority leg to expose
progress and never freeze the already-rendered map.  A measured live run
(2026-12-12, query "Kündigung Mietvertrag Mietrecht") took 348.6 s end to end
and the enrich job's ``detail`` stayed empty until it finished, so the UI could
only show a bare elapsed timer.

This module pins the product-owned fix:

1. ``enrich_query_bundle`` calls an optional ``progress(stage, info)`` hook at
   every stage boundary, in a deterministic order;
2. the built-in server (``product/query_app.py``) forwards that trail into the
   pollable ``/api/query/status`` job detail;
3. a hook that raises can never change the bundle (observability only);
4. every stage the pipeline can emit has a UI label in ``query.html``.

No retrieval, legal-usefulness, frozen-bar or serve claim is made here.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
for _p in (str(PRODUCT), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import query_app  # noqa: E402
from query import enrich_query_bundle, run_query_first_page  # noqa: E402

QUERY = "Kündigung Mietvertrag Mietrecht"

#: Stages the fixture path must pass through, in order (live adds probing_models
#: and can emit answer_degraded instead of answer_ready).
EXPECTED_FIXTURE_STAGES = [
    "hydrating_evidence",
    "generating_answer",
    "answer_ready",
    "adversarial_retrieval",
    "classifying_counter_evidence",
    "counter_surface",
    "finalizing",
    "done",
]


def _fixture_page(top_n: int = 60) -> dict:
    return run_query_first_page(QUERY, top_n=top_n, retrieval_mode="fixture")


def test_progress_stages_are_emitted_in_order():
    stages: list[str] = []

    def record(stage: str, info: dict) -> None:
        assert isinstance(stage, str) and stage
        assert isinstance(info, dict)
        stages.append(stage)

    out = enrich_query_bundle(
        _fixture_page(),
        retrieval_mode="fixture",
        fixture_generation=True,
        progress=record,
    )
    assert stages == EXPECTED_FIXTURE_STAGES
    assert out["answer"]["status"] == "ready"


def test_progress_hook_is_observability_only():
    base = _fixture_page()
    plain = enrich_query_bundle(copy.deepcopy(base), retrieval_mode="fixture",
                                fixture_generation=True)

    def explode(stage: str, info: dict) -> None:
        raise RuntimeError("status channel is down")

    defended = enrich_query_bundle(copy.deepcopy(base), retrieval_mode="fixture",
                                   fixture_generation=True, progress=explode)
    # A dead progress callback must not change one byte of the product output.
    assert [d["decision_id"] for d in defended["decisions"]] == [
        d["decision_id"] for d in plain["decisions"]
    ]
    assert defended["answer"] == plain["answer"]
    assert [d.get("counter_status") for d in defended["decisions"]] == [
        d.get("counter_status") for d in plain["decisions"]
    ]


def test_server_enrich_job_surfaces_the_stage_trail():
    """The shipped server task forwards the trail into pollable job detail."""
    bundle = _fixture_page()
    run_id = query_app._remember(QUERY, 60, bundle, "fixture")
    try:
        query_app._enrich_task(run_id)
        record = query_app._get(run_id)
        assert record is not None
        job = record["jobs"]["enrich"]
        assert job["status"] != "error"
        detail = job["detail"]
        assert detail["stage"] == "done"
        assert detail["stages_seen"] == EXPECTED_FIXTURE_STAGES
        # The final answer/counter fields are still published alongside the trail.
        assert detail["answer_status"] in {"ready", "degraded"}
        assert "counter_authorities" in detail
        # /api/query/status reads this same detail dict.
        status = query_app.run_status(run_id)
        assert status["jobs"]["enrich"]["detail"]["stage"] == "done"
        assert status["jobs"]["enrich"]["detail"]["stages_seen"] == EXPECTED_FIXTURE_STAGES
    finally:
        with query_app.RUNS_LOCK:
            query_app.RUNS.pop(run_id, None)


def test_every_emitted_stage_has_a_ui_label():
    html = (PRODUCT / "static" / "query.html").read_text(encoding="utf-8")
    match = re.search(r"const ENRICH_STAGE_FR=\{([^}]*)\}", html)
    assert match, "query.html must define the ENRICH_STAGE_FR stage-label map"
    keys = set(re.findall(r"(\w+):", match.group(1)))
    # Cross-layer contract: no server stage may render as an unexplained token.
    assert set(EXPECTED_FIXTURE_STAGES) <= keys
    # Live-only stages must be labelled too.
    assert {"probing_models", "answer_degraded"} <= keys
    # The enrich progress UI must actually consult job.detail.stage.
    assert "j.detail&&j.detail.stage" in html
    assert 'génération "+enrichJobText(j)' in html
    assert 'Analyse en cours… "+enrichJobText(j)' in html
