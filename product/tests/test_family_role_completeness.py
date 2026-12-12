"""Direction v68 ordered work item (2): is the flagship family REGENERATED?

Ordered work (2) names two separate requirements that a single defect histogram
cannot answer:

1. every post-repair bundle must be free of surviving frozen D2/D3/D4 content
   defects (the histogram half, already covered by the probe's success rules);
2. the SAME 15-member flagship offline/server slice family the frozen probe
   baselines on must have been regenerated — i.e. every role of that frozen
   family carries at least its frozen count of fixed-path bundles (the
   completeness half measured here).

The frozen family membership is consumed read-only from the accepted frozen
probe instrument ``evaluation/counter_evidence_quality_benchmark.py`` (sha256
re-verified in the artifact); this test never re-derives it.  Reported-only
family completeness: no frozen scorer population, no bar, no serve verdict.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import content_family_probe as cfp  # noqa: E402

RUN_ID = "48947297884"
DIRV = 68
ART = (REPO_ROOT / "results" / "product" / "counter_content_family"
       / f"CYCLE_{RUN_ID}.json")
NEW_SERVED_DIR = REPO_ROOT / "results" / "product" / "server_slice" / RUN_ID
NEW_SERVED = NEW_SERVED_DIR / "served.bundle.json"

FROZEN_ROLE_COUNTS = {"offline/rent-default": 11, "server/served": 4}


@pytest.fixture(scope="module")
def record() -> dict:
    assert ART.is_file(), f"missing committed probe artifact: {ART}"
    return json.loads(ART.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def fresh() -> dict:
    return cfp.run(run_id=RUN_ID, direction_version=DIRV)


def _roles(record: dict) -> dict:
    return record["family_role_completeness"]["roles"]


def test_committed_artifact_reproduces_its_role_block(record: dict,
                                                       fresh: dict) -> None:
    # The committed artifact and a fresh run of the instrument must agree on
    # the new block byte-for-byte (the block carries no timestamp).
    assert fresh["family_role_completeness"] == record["family_role_completeness"]
    # Existing ordered-work claims must be untouched by the new block.
    assert fresh["ordered_work_2_success_rule"] == record["ordered_work_2_success_rule"]
    assert fresh["ordered_work_2_full_success_rule"] == (
        record["ordered_work_2_full_success_rule"])


def test_frozen_family_membership_is_present_and_rehashed(record: dict) -> None:
    fam = record["family_role_completeness"]["frozen_family"]
    assert fam["source_instrument_sha256"] == cfp.FROZEN_FAMILY_INSTRUMENT_SHA256
    assert fam["n_members"] == 15
    assert fam["n_members_present"] == 15, fam["missing_members"]
    assert fam["missing_members"] == []
    for member in fam["members"]:
        assert member["exists"] is True, member["path"]
        assert member["role"] in FROZEN_ROLE_COUNTS, member
        assert isinstance(member["sha256"], str) and len(member["sha256"]) == 64
    # The frozen role partition itself: 11 offline + 4 served.
    counts: dict[str, int] = {}
    for member in fam["members"]:
        counts[member["role"]] = counts.get(member["role"], 0) + 1
    assert counts == FROZEN_ROLE_COUNTS, counts


def test_server_served_role_reaches_the_frozen_count(record: dict) -> None:
    # This is the deficit the cycle closed: the shipped family had 3 post-repair
    # served bundles against the frozen family's 4 served members.
    served = _roles(record)["server/served"]
    assert served["frozen_family_count"] == 4
    assert served["post_repair_count"] >= 4, served
    assert served["superset"] is True
    assert served["deficit"] == 0
    assert any(RUN_ID in p for p in served["post_repair_bundle_paths"]), (
        served["post_repair_bundle_paths"])


def test_offline_role_reaches_the_frozen_count(record: dict) -> None:
    offline = _roles(record)["offline/rent-default"]
    assert offline["frozen_family_count"] == 11
    assert offline["post_repair_count"] >= 11, offline
    assert offline["superset"] is True
    assert offline["deficit"] == 0


def test_regenerated_roles_are_defect_free(record: dict) -> None:
    for role, info in _roles(record).items():
        assert info["n_verified_defective"] == 0, (role, info)
        hist = info["defect_histogram"]
        for cls in cfp.DEFECT_CLASSES:
            assert hist.get(cls, 0) == 0, (role, cls, hist)


def test_the_new_served_bundle_is_on_the_fixed_path_and_passes(record: dict) -> None:
    assert NEW_SERVED.is_file(), NEW_SERVED
    doc = json.loads(NEW_SERVED.read_text(encoding="utf-8"))
    marker = ((doc.get("provenance") or {}).get("counter_evidence_span") or {}).get(
        "content_filter")
    assert isinstance(marker, dict) and marker, "served bundle lacks fixed-path marker"
    summary = json.loads((NEW_SERVED_DIR / "summary.json").read_text(encoding="utf-8"))
    assert summary["verdict"] == "PASS", summary.get("failures")
    # The served bundle is part of the measured population of the artifact.
    paths = _roles(record)["server/served"]["post_repair_bundle_paths"]
    assert any(RUN_ID in p for p in paths)


def test_family_regenerated_verdict(record: dict) -> None:
    frc = record["family_role_completeness"]
    assert frc["roles_superset"] is True
    assert frc["roles_defect_free"] is True
    assert frc["met"] is True
    assert frc["verdict"] == "FAMILY_REGENERATED"
