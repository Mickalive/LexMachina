"""Contract tests for the FAST-MVP map counter/stability benchmark.

These exercise pure helpers and (when the accepted mount is present) the
population pins; they never re-run a benchmark and never mutate the mount.
Runs under evaluation.no_pytest_runner when pytest is absent.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from evaluation import fast_mvp_map_counter_stability as G

REPO = Path(__file__).resolve().parents[2]


def _dec(core: str, cid) -> dict:
    return {"decision_id": core, "cluster_id": cid, "rank": 1,
            "language": "fr", "canonical_url": "https://mcp.opencaselaw.ch/x",
            "is_outlier": False}


def test_canonical_core_normalises_legacy_and_deployed_forms():
    assert G.canonical_core("bge_BGE_117_II_415") == "117ii415"
    assert G.canonical_core("bge_117 II 415") == "117ii415"
    assert G.canonical_core("bger_4A_332_2025") == "4a3322025"


def test_partition_identity_true_when_same_partition_different_ids():
    a = [_dec("x1", 0), _dec("x2", 0), _dec("x3", 1)]
    b = [_dec("x1", 7), _dec("x2", 7), _dec("x3", 9)]
    m = G.partition_metrics(a, b, min_common=3)
    assert m["exact_partition_identity"] is True
    assert m["pairwise_agreement"] == 1.0


def test_partition_identity_false_when_a_cluster_is_split():
    a = [_dec("x1", 0), _dec("x2", 0), _dec("x3", 1)]
    b = [_dec("x1", 0), _dec("x2", 1), _dec("x3", 1)]
    m = G.partition_metrics(a, b, min_common=3)
    assert m["exact_partition_identity"] is False
    assert m["pairwise_agreement"] < 1.0
    assert m["n_disagreeing_core_pairs"] == 2  # (x1,x2) and (x2,x3) disagree


def test_partition_metrics_ineligible_below_common_floor():
    a = [_dec("x1", 0), _dec("x2", 0)]
    b = [_dec("x1", 0), _dec("x2", 1)]
    m = G.partition_metrics(a, b, min_common=20)
    assert m["eligible"] is False
    assert m["exact_partition_identity"] is None


def test_retention_loss_is_superset_relation():
    assert G.retention_loss({"a", "b"}, {"a", "b", "c"}) == []
    assert G.retention_loss({"a", "b"}, {"a"}) == ["b"]
    assert G.retention_loss(set(), {"a"}) == []


def test_decide_precedence_is_frozen():
    assert G.decide(controls_ok=False, nonvacuous=True, r1_holds=True,
                    s1_holds=True) == ("NOT_MEASURED_VACUOUS", 2)
    assert G.decide(controls_ok=True, nonvacuous=False, r1_holds=True,
                    s1_holds=True) == ("NOT_MEASURED_VACUOUS", 2)
    assert G.decide(controls_ok=True, nonvacuous=True, r1_holds=False,
                    s1_holds=False) == ("COUNTER_AUTHORITY_RETENTION_LOSS", 1)
    assert G.decide(controls_ok=True, nonvacuous=True, r1_holds=True,
                    s1_holds=False) == ("MAP_PARTITION_NOT_REPRODUCIBLE", 1)
    assert G.decide(controls_ok=True, nonvacuous=True, r1_holds=True,
                    s1_holds=True) == ("SHIPPED_MAP_COUNTER_RETAINED_AND_STABLE", 0)


def test_slug_map_covers_four_baselines_and_server_short():
    spec = G.load_json(REPO / G.SPEC_REL)
    mapping = G.slug_by_query(spec)
    assert set(mapping.values()) == {
        "rent-default", "corporate-criminal-liability",
        "business-judgment-rule", "petty-theft-dismissal"}
    assert mapping[G.norm_query(G.SERVER_DE_SHORT_QUERY)] == "rent-default"


def test_known_id_total_is_28():
    spec = G.load_json(REPO / G.SPEC_REL)
    ids = G.known_ids(spec)
    assert sum(len(v) for v in ids.values()) == 28
    assert all(len(v) > 0 for v in ids.values())


def test_frozen_input_pins_resolve():
    spec_path = REPO / G.SPEC_REL
    if not spec_path.is_file():
        pytest.skip("frozen retrieval spec absent")
    assert G.sha256_file(spec_path) == G.SPEC_SHA
    assert G.sha256_file(REPO / G.GATES_REL) == G.GATES_SHA
    assert G.sha256_file(REPO / G.FROZEN_REL) == G.FROZEN_SHA


def test_instrument_is_pure_python_no_heavy_deps():
    src = (REPO / "evaluation/fast_mvp_map_counter_stability.py").read_text(
        encoding="utf-8")
    bad = re.findall(r"^\s*(?:import|from)\s+(numpy|sklearn|scipy|pytest)\b",
                     src, flags=re.MULTILINE)
    assert bad == [], f"heavy dependency imported: {bad}"
    assert "network_calls" in src and '"universal_174k": False' in src


def test_population_pins_on_mount_if_present():
    # V1's per-SLUG reference rule is the defect that made v1 vacuous: the
    # server DE and offline FR rent-default populations share a slug but have
    # distinct 40247189361 reference bundles. This test records that fact.
    if not (G.MOUNT / "state/product.json").is_file():
        pytest.skip("accepted product mount not present")
    spec = G.load_json(REPO / G.SPEC_REL)
    pop, _excluded = G.load_population(G.MOUNT, spec)
    assert len(pop) > 0
    counts = {
        slug: len([b for b in pop if b["slug"] == slug and G.REFERENCE_MARK in b["rel"]])
        for slug in G.known_ids(spec)
    }
    assert counts == {
        "rent-default": 2,  # offline FR + server DE -> v1 per-slug rule broke here
        "corporate-criminal-liability": 1,
        "business-judgment-rule": 1,
        "petty-theft-dismissal": 1,
    }, counts
    assert all(b["slug"] is not None for b in pop)
