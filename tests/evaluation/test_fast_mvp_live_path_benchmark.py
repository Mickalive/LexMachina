"""Unit tests for evaluation/fast_mvp_live_path_benchmark.py (run 46218910649).

Pure-function tests on SYNTHETIC fixtures only.  No product byte, no frozen bar
and no claim-bearing verdict is produced here; the claim-bearing execution is
``python3 -m evaluation.fast_mvp_live_path_benchmark`` after the freeze commit.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation import fast_mvp_live_path_benchmark as M  # noqa: E402

DECLARED = [
    r"^/provenance/timing/",
    r"^/provenance/(retrieval/remote/)?latency_seconds(_total)?$",
    r"^/provenance/enrichment_latency_seconds$",
    r"^/provenance/adversarial_retrieval/pass_seconds$",
    r"^/provenance/(retrieval/remote/)?coverage_expansion/per_text\[\d+\]/seconds$",
]


def pats():
    return [re.compile(p) for p in DECLARED]


# --------------------------------------------------------------------------- #
def test_diff_paths_is_empty_on_identical_documents():
    d = {"a": 1, "b": {"c": [1, 2, {"decision_id": "x"}]}}
    assert M.diff_paths(d, json.loads(json.dumps(d))) == []


def test_diff_paths_reports_nested_scalar_difference():
    a = {"provenance": {"timing": {"x_s": 1.0}}, "decisions": []}
    b = {"provenance": {"timing": {"x_s": 2.0}}, "decisions": []}
    assert M.diff_paths(a, b) == ["/provenance/timing/x_s"]


def test_diff_paths_matches_lists_by_decision_id_not_position():
    a = {"decisions": [{"decision_id": "A", "rank": 1},
                       {"decision_id": "B", "rank": 2}]}
    b = {"decisions": [{"decision_id": "B", "rank": 2},
                       {"decision_id": "A", "rank": 1}]}
    # positional comparison would report 2 differences; id-keyed reports none
    assert M.diff_paths(a, b) == []


def test_diff_paths_catches_a_swapped_rank_by_decision_id():
    a = {"decisions": [{"decision_id": "A", "rank": 1},
                       {"decision_id": "B", "rank": 2}]}
    b = {"decisions": [{"decision_id": "B", "rank": 2},
                       {"decision_id": "A", "rank": 9}]}
    assert M.diff_paths(a, b) == ["/decisions[A]/rank"]


def test_diff_paths_reports_list_length_change():
    assert M.diff_paths({"x": [1, 2]}, {"x": [1]}) == ["/x#len"]


# --------------------------------------------------------------------------- #
def test_is_wall_clock_accepts_every_declared_path_class():
    ok = [
        "/provenance/timing/enrich_model_s",
        "/provenance/timing/upstream_retrieval_s",
        "/provenance/latency_seconds",
        "/provenance/latency_seconds_total",
        "/provenance/retrieval/remote/latency_seconds",
        "/provenance/enrichment_latency_seconds",
        "/provenance/adversarial_retrieval/pass_seconds",
        "/provenance/coverage_expansion/per_text[0]/seconds",
        "/provenance/retrieval/remote/coverage_expansion/per_text[2]/seconds",
    ]
    for p in ok:
        assert M.is_wall_clock(pats(), p), p


def test_is_wall_clock_rejects_every_product_output_path():
    bad = [
        "/decisions[A]/cluster_id", "/decisions[A]/x", "/decisions[A]/y",
        "/decisions[A]/rank", "/decisions[A]/score",
        "/decisions[A]/counter_evidence", "/decisions[A]/counter_evidence_verified",
        "/decisions[A]/counter_status", "/decisions[A]/language",
        "/decisions[A]/decision_id", "/decisions[A]/canonical_url",
        "/decisions[A]/full_text", "/clusters[0]/size", "/answer/text",
        "/relations[0]/src", "/query", "/provenance/counter_evidence_span/applied",
        "/provenance/counter_evidence_span/n_downgraded",
        "/provenance/product_rerank", "/provenance/retrieval/remote/rows",
    ]
    for p in bad:
        assert not M.is_wall_clock(pats(), p), p


# --------------------------------------------------------------------------- #
def test_determinism_canary_control_holds():
    c = M.determinism_canary_control(pats())
    assert c["holds"], c["measured"]
    assert c["measured"]["n_caught"] == c["measured"]["n_cases"]
    assert c["measured"]["missed"] == []
    assert c["measured"]["product_output_paths_wrongly_excluded"] == []


def test_determinism_canary_control_fires_when_exclusions_are_too_wide():
    # a pathological exclusion list that swallows product output must be caught
    wide = [re.compile(r"^/")]  # everything is "wall clock"
    c = M.determinism_canary_control(wide)
    assert c["holds"] is False
    assert c["measured"]["missed"] or c["measured"]["product_output_paths_wrongly_excluded"]


def test_exclusion_scope_control_flags_product_output_difference():
    hyp = {"declared_wall_clock_paths_FROZEN": {"regex": DECLARED}}
    clean = M.exclusion_scope_control(hyp, ["/provenance/timing/x_s"])
    assert clean["holds"] is True
    dirty = M.exclusion_scope_control(hyp, ["/decisions[A]/counter_evidence"])
    assert dirty["holds"] is False
    assert dirty["measured"]["differing_paths_under_product_output_prefixes"] == [
        "/decisions[A]/counter_evidence"]


# --------------------------------------------------------------------------- #
def test_instrument_reuses_accepted_functions_and_defines_none_of_its_own():
    src = (REPO_ROOT / "evaluation/fast_mvp_live_path_benchmark.py").read_text(
        encoding="utf-8")
    # reuse-by-import, never re-implementation (REUSE-FIRST)
    assert "PR.precondition_gate" in src
    assert "CQ.classify_verified_row" in src
    assert "MF.counter_authority_surface" in src
    assert "FAS.controls" in src
    assert "RG_GATES.match_authorities" in src
    # the frozen predicates, the role matcher and the id-match rules are NOT
    # redefined here
    for forbidden in ("def classify_verified_row", "def precondition_gate",
                      "def counter_authority_surface", "def alnum_core",
                      "def match_authorities", "def letterhead",
                      "LETTERHEAD_ZONE_OFFSET_MAX ="):
        assert forbidden not in src, forbidden


def test_instrument_never_writes_into_the_auditor_namespace_or_frozen_bars():
    src = (REPO_ROOT / "evaluation/fast_mvp_live_path_benchmark.py").read_text(
        encoding="utf-8")
    for forbidden in ("reports/audit", "results/audit"):
        assert forbidden not in src, forbidden
    # frozen bars are READ (re-hash) only; no write target ever names them
    assert "evaluation/frozen_bars/RULES_LABEL.json" in src          # read path
    assert ".write_text" in src
    for line in src.splitlines():
        if ".write_text" in line or ".mkdir" in line:
            assert "frozen_bars" not in line, line
            assert "audit" not in line, line
    # only one result writer, and it is under results/evaluation/
    assert "args.out.parent.mkdir" in src


def test_default_output_lands_inside_the_lane_namespace():
    assert str(M.DEFAULT_OUT).startswith(str(REPO_ROOT / "results/evaluation/"))
    assert str(M.DEFAULT_REPORT_DIR).startswith(str(REPO_ROOT / "reports/evaluation/"))
    assert "audit" not in str(M.DEFAULT_OUT)
    assert "audit" not in str(M.DEFAULT_REPORT_DIR)


def test_exit_code_vocabulary_is_the_accepted_fast_mvp_one():
    assert M.EXIT_OK == 0
    assert M.EXIT_FALSIFIED == 1
    assert M.EXIT_VACUOUS == 2


def test_product_output_prefixes_cover_every_claim_bearing_surface():
    for pref in ("/decisions", "/clusters", "/answer", "/relations", "/query"):
        assert pref in M.PRODUCT_OUTPUT_PREFIXES
