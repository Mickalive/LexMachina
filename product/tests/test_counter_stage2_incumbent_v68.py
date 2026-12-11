"""Direction v68 P0 — stage-2 (surface span) rejection/incumbent leg.

Why this module exists
----------------------
Stage 1 (``apply_verified_span_selection``) already carried the v68
rejection/incumbent leg: on its abstention path and in its final sweep, a
verified incumbent failing the frozen D1-D4 content predicates is downgraded
to explicitly-unevidenced.  Stage 2 (``apply_surface_span_confirmation``) —
which runs AFTER stage 1 in the shipped pipeline and is the ONLY span stage
when ``adversarial_retrieval=False`` — had no such leg: its abstention records
even said "no verified flag" was written, so a verified defective incumbent
on a surface-candidate row (planted D3 markup in the reproduction of cycle
48864821867) or on any non-candidate row (planted D2 letterhead at offset 0)
survived the shipped emission path still claiming
``counter_evidence_verified=True``.

These tests pin the fix:

1. an abstained surface candidate whose verified incumbent fails D1-D4 is
   downgraded on the abstention path (leg ``surface_seam_abstention``), with
   status and evidence string preserved and the gate reason code published;
2. a non-candidate verified defective row is downgraded by the final sweep
   (leg ``incumbent_sweep``);
3. a content-clean verified row is NEVER downgraded (discrimination control:
   the leg narrows, it does not blanket-clear — the known sound row
   bstger_SK.2023.49 property at stage-2 level);
4. the no-frozen-anchor-profile path still runs the content-only leg and
   writes no stage-2 span record (mirrors stage 1's no-profile leg);
5. geometry / rank / cluster fields are untouched, and the stage stays
   idempotent on scored fields;
6. the kill-switch remains inert (accepted stage-2 contract): with
   ``LEXMACHINA_COUNTER_SPAN_SURFACE=off`` stage 2 writes nothing at all.

No frozen gate, rubric, threshold or bar is imported, edited or re-tuned here.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product.query import counter_evidence_span as ces  # noqa: E402

RENT = ROOT / "results/product/offline_slice/20261025T204600Z/rent-default.bundle.json"
PETTY = ROOT / "results/product/offline_slice/20261024T185257Z/petty-theft-dismissal.bundle.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _prov(bundle: dict) -> dict:
    return (bundle.get("provenance") or {}).get("counter_evidence_span_surface") or {}


def _planted_bundle() -> tuple[dict, str, str, str]:
    """Shipped bundle + planted verified-defective incumbents.

    Returns (bundle, candidate_id, noncandidate_id, control_id).
    """
    doc = _load(RENT)
    p2 = (doc.get("provenance") or {}).get("counter_evidence_span_surface") or {}
    assert p2.get("applied") is True

    bundle = copy.deepcopy(doc)
    rows = {d["decision_id"]: d for d in bundle["decisions"]}

    # (a) an abstained surface candidate, no stage-2 record after planting
    cand_id = (p2.get("abstained") or [{}])[0]["decision_id"]
    cand = rows[cand_id]
    cand.pop("counter_evidence_span", None)
    cand["counter_evidence"] = "<mark>" + str(cand.get("counter_evidence") or "planted") + "</mark>"
    cand["counter_evidence_verified"] = True
    assert ces.frozen_content_defects(cand["counter_evidence"], cand) == ["D3_markup_residue"]

    # (b) a non-candidate row with a D2 letterhead-zone incumbent (offset 0)
    other = next(
        d for d in bundle["decisions"]
        if d["decision_id"] != cand_id and d.get("full_text") and not d.get("counter_evidence_span")
    )
    other["counter_evidence"] = str(other["full_text"])[:120]
    other["counter_evidence_verified"] = True
    assert ces.frozen_content_defects(other["counter_evidence"], other) == ["D2_letterhead_zone"]

    # (c) discrimination control: a shipped content-clean verified row
    control = next(
        d for d in bundle["decisions"]
        if d.get("counter_evidence_verified") is True
        and not ces.frozen_content_defects(str(d.get("counter_evidence") or ""), d)
    )
    return bundle, cand_id, str(other["decision_id"]), str(control["decision_id"])


@pytest.fixture(scope="module")
def planted():
    bundle, cand_id, other_id, control_id = _planted_bundle()
    out = ces.apply_surface_span_confirmation(
        bundle, qid=(bundle.get("provenance") or {}).get("qid"))
    return {"before": bundle, "after": out, "cand": cand_id,
            "other": other_id, "control": control_id}


def _row(bundle: dict, did: str) -> dict:
    return next(d for d in bundle["decisions"] if d["decision_id"] == did)


# --------------------------------------------------------------------------- #
# 1/2. abstention-path and sweep downgrades
# --------------------------------------------------------------------------- #

def test_abstained_surface_candidate_defective_incumbent_is_downgraded(planted):
    row = _row(planted["after"], planted["cand"])
    before = _row(planted["before"], planted["cand"])
    assert row["counter_evidence_verified"] is False
    assert row["counter_evidence_unevidenced"] is True
    assert row["counter_evidence_unevidenced_reason"]  # gate reason published
    # evidence string and status preserved for audit; no label written
    assert row["counter_evidence"] == before["counter_evidence"]
    assert row["counter_status"] == before["counter_status"]

    prov = _prov(planted["after"])
    recs = [d for d in prov["downgrades"] if d["decision_id"] == planted["cand"]]
    assert len(recs) == 1
    assert recs[0]["leg"] == "surface_seam_abstention"
    assert recs[0]["defects"] == ["D3_markup_residue"]
    assert recs[0]["before"]["counter_evidence_verified"] is True
    assert recs[0]["after"]["counter_evidence_verified"] is False


def test_non_candidate_defective_incumbent_is_swept(planted):
    row = _row(planted["after"], planted["other"])
    assert row["counter_evidence_verified"] is False
    assert row["counter_evidence_unevidenced_reason"] == "d2_letterhead_zone"
    prov = _prov(planted["after"])
    recs = [d for d in prov["downgrades"] if d["decision_id"] == planted["other"]]
    assert len(recs) == 1
    assert recs[0]["leg"] == "incumbent_sweep"
    assert recs[0]["defects"] == ["D2_letterhead_zone"]
    assert prov["n_incumbent_downgraded"] >= 1
    assert prov["n_downgraded"] == len(prov["downgrades"])


def test_no_verified_defective_row_survives_stage2(planted):
    for d in planted["after"]["decisions"]:
        if d.get("counter_evidence_verified") is True:
            assert not ces.frozen_content_defects(str(d.get("counter_evidence") or ""), d), d["decision_id"]


# --------------------------------------------------------------------------- #
# 3. discrimination control: clean verified rows are never downgraded
# --------------------------------------------------------------------------- #

def test_clean_verified_control_stays_verified(planted):
    row = _row(planted["after"], planted["control"])
    assert row["counter_evidence_verified"] is True
    assert not row.get("counter_evidence_unevidenced")
    assert planted["control"] not in _prov(planted["after"])["downgraded_ids"]


# --------------------------------------------------------------------------- #
# 4. no-profile path: content-only leg, no stage-2 record, no selection
# --------------------------------------------------------------------------- #

def test_no_profile_path_downgrades_without_writing_stage2_record():
    doc = _load(PETTY)
    bundle = copy.deepcopy(doc)
    target = next(
        d for d in bundle["decisions"]
        if d.get("full_text") and not d.get("counter_evidence_span"))
    target["counter_evidence"] = str(target["full_text"])[:120]
    target["counter_evidence_verified"] = True
    assert ces.frozen_content_defects(target["counter_evidence"], target) == ["D2_letterhead_zone"]

    out = ces.apply_surface_span_confirmation(
        bundle, qid=(bundle.get("provenance") or {}).get("qid"))
    prov = _prov(out)
    assert prov["applied"] is False
    assert prov["n_selected"] == 0
    row = _row(out, str(target["decision_id"]))
    assert row["counter_evidence_verified"] is False
    assert row["counter_evidence_unevidenced_reason"] == "d2_letterhead_zone"
    assert not (row.get("counter_evidence_span") or {}).get("stage") == 2
    assert prov["n_incumbent_downgraded"] == 1


# --------------------------------------------------------------------------- #
# 5/6. geometry untouched, idempotent scored fields, kill-switch inert
# --------------------------------------------------------------------------- #

def test_geometry_ranks_clusters_untouched_by_downgrades(planted):
    before = {d["decision_id"]: d for d in planted["before"]["decisions"]}
    for d in planted["after"]["decisions"]:
        b = before[d["decision_id"]]
        for key in ("x", "y", "cluster_id", "rank", "retrieval_rank"):
            if key in b or key in d:
                assert d.get(key) == b.get(key), (d["decision_id"], key)


def test_stage2_incumbent_leg_is_idempotent_on_scored_fields(planted):
    twice = ces.apply_surface_span_confirmation(
        planted["after"], qid=(planted["before"].get("provenance") or {}).get("qid"))
    scored = lambda b: {  # noqa: E731
        d["decision_id"]: (d.get("counter_status"), d.get("counter_evidence"),
                           d.get("counter_evidence_verified"))
        for d in b["decisions"]
    }
    assert scored(planted["after"]) == scored(twice)
    assert _prov(twice)["n_downgraded"] == 0


def test_kill_switch_leaves_everything_inert(planted):
    out = ces.apply_surface_span_confirmation(
        planted["before"], env={ces.SURFACE_SPAN_ENV: "off"})
    prov = _prov(out)
    assert prov["applied"] is False
    assert prov["reason"] == f"{ces.SURFACE_SPAN_ENV}=off"
    scored = lambda b: {  # noqa: E731
        d["decision_id"]: (d.get("counter_status"), d.get("counter_evidence_verified"))
        for d in b["decisions"]
    }
    assert scored(out) == scored(planted["before"])
