"""Remote-safeguard channel eligibility (run 52590052521).

Measured defect on the recorded business-judgment-rule slice (40247189361):
the OpenCaseLaw ``/leading-cases`` channel returns the ten globally most-cited
decisions regardless of the query (BGE 121 V 362 AVIG 6984 citations, BGE 134
V 53 ATSG 5710, BGE 137 II 353 4138).  The product reranker's remote safeguard
min-max normalised those citation counts to raw_norm 0.68-1.0 and, seeing
silent local similarity, lifted all three to ranks 1/2/5 (score 0.22) — so the
sourced answer cited two off-domain social-insurance BGEs for a corporate-law
question.

The safeguard's premise is "the source index ranked this row highly *for this
query*".  Citation counts and citation-graph confidence are not query-relevance
scales, so the shipped fix makes rows with channel attribution eligible only
when at least one channel is query-relevance scored (the same
``RECALL_RELEVANCE_CHANNELS`` separation the score-kind head-recall tiers use).
Rows without channel metadata (legacy/synthetic bundles) keep the historical
behaviour; thresholds and the lift ceiling are unchanged.

Tests pin: (1) the defect in the untouched historical artifact, (2) the fixed
new slice artifact, (3) a synthetic controlled pool with discrimination
controls so the channel gate is provably causal, and (4) that relevance-backed
and legacy rows still lift.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
if str(PRODUCT) not in sys.path:
    sys.path.insert(0, str(PRODUCT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from query import relevance as relevance_mod  # noqa: E402
from query.relevance import rerank_product_bundle  # noqa: E402

OLD_BUNDLE = (
    ROOT / "results" / "product" / "offline_slice"
    / "40247189361-business-judgment-rule"
    / "business-judgment-rule.bundle.json"
)
NEW_BUNDLE = (
    ROOT / "results" / "product" / "offline_slice"
    / "52590052521-business-judgment-rule"
    / "business-judgment-rule.bundle.json"
)
NEW_SUMMARY = NEW_BUNDLE.parent / "summary.json"
ARTIFACT = (
    ROOT / "results" / "product" / "safeguard_channel"
    / "CYCLE_52590052521.json"
)

LEADING_GIANTS = [
    "bge_BGE_121_V_362",
    "bge_BGE_134_V_53",
    "bge_BGE_137_II_353",
]
LATIN_SILENT = "curia deliberanda est sine mora et iudex deliberat " * 5


def _synthetic_bundle() -> dict:
    """Silent-similarity federal pool mixing channel attribution.

    raw scores 0..100, long silent Latin text (>=120 chars), all federal:
    - SEARCH-FED  score 70, channels ["search"]
    - LEGACY-FED  score 90, NO channels key (legacy/synthetic shape)
    - MIXED-FED   score 80, channels ["leading_case", "search"]
    - LEADING-GIANT score 100, channels ["leading_case"] (global citation scale)
    - FILL        score 0, non-federal filler setting the min-max scale
    """
    def dec(did, court, score, channels=None):
        row = {
            "decision_id": did,
            "court": court,
            "score": score,
            "title": "",
            "citation": "",
            "regeste": "",
            "snippet": LATIN_SILENT,
        }
        if channels is not None:
            row["channels"] = channels
        return row

    return {
        "query": "conditions commerciales conseil administration",
        "query_variants": [],
        "decisions": [
            dec("SEARCH-FED", "bger", 70.0, ["search"]),
            dec("LEGACY-FED", "bger", 90.0),
            dec("MIXED-FED", "bger", 80.0, ["leading_case", "search"]),
            dec("LEADING-GIANT", "bger", 100.0, ["leading_case"]),
            dec("FILL", "ge_gerichte", 0.0, ["search"]),
        ],
        "provenance": {},
    }


def _by_id(bundle: dict) -> dict:
    return {d["decision_id"]: d for d in bundle["decisions"]}


def test_historical_bjr_artifact_records_the_lifted_leading_case_defect():
    """The untouched historical slice is the measured-before state: all three
    leading-case giants carry remote_safeguard=True in the top 5 and the answer
    cites two of them.  We never overwrite it."""
    bundle = json.loads(OLD_BUNDLE.read_text(encoding="utf-8"))
    rows = _by_id(bundle)
    ranks = {did: rows[did]["rank"] for did in LEADING_GIANTS}
    assert ranks == {
        "bge_BGE_121_V_362": 1,
        "bge_BGE_134_V_53": 2,
        "bge_BGE_137_II_353": 5,
    }
    raws = [float(d["retrieval_score_raw"]) for d in bundle["decisions"]]
    lo, hi = min(raws), max(raws)
    for did in LEADING_GIANTS:
        row = rows[did]
        assert row["channels"] == ["leading_case"]
        assert row["remote_safeguard"] is True
        raw_norm = (float(row["retrieval_score_raw"]) - lo) / (hi - lo)
        assert row["score"] == pytest.approx(0.22 * raw_norm, abs=2e-5)
    cited = set(bundle["answer"]["cited_decision_ids"])
    assert {"bge_BGE_121_V_362", "bge_BGE_134_V_53"} <= cited


def test_fixed_bjr_slice_stops_lifting_leading_case_giants_and_audits_skips():
    bundle = json.loads(NEW_BUNDLE.read_text(encoding="utf-8"))
    rows = _by_id(bundle)
    prov = bundle["provenance"]["product_rerank"]["remote_safeguard"]

    assert prov["eligible_channels"] == ["search", "search.language_filter"]
    assert prov["legacy_rows_without_channels_eligible"] is True
    assert prov["n_lifted"] == 0
    assert prov["lifted_ids"] == []
    assert prov["n_skipped_non_relevance_channel"] == 3
    assert prov["skipped_non_relevance_channel_ids"] == sorted(LEADING_GIANTS)

    for did in LEADING_GIANTS:
        row = rows[did]
        assert row["channels"] == ["leading_case"]
        assert row["remote_safeguard"] is False
        assert row["rank"] > 3  # never in the top-3 evidence head
    assert rows["bge_BGE_121_V_362"]["rank"] == 4
    assert rows["bge_BGE_134_V_53"]["rank"] == 5
    assert rows["bge_BGE_137_II_353"]["rank"] == 11

    # The sourced answer cites on-domain relevance-backed rows now, not the
    # off-domain AVIG/ATSG citation giants.
    cited = list(bundle["answer"]["cited_decision_ids"])
    assert cited == ["bge_BGE_110_II_391", "bge_BGE_139_III_24"]
    for did in cited:
        assert "search" in rows[did]["channels"]
        assert did not in LEADING_GIANTS
    # Top-2 rows are exactly the cited rows (fixture grounded answer cites top 2).
    assert {d["decision_id"] for d in bundle["decisions"][:2]} == set(cited)

    # Head recall is untouched: the recorded BJR direct-TF authorities still
    # reach the evidence head.
    moved = bundle["provenance"]["product_rerank"]["remote_head_recall"]["moved"]
    moved_ids = [m["decision_id"] for m in moved]
    assert moved_ids == [
        "bger_4A_219_2015",
        "bger_4A_259_2016",
        "bger_4A_626_2013",
    ]
    assert all(rows[did]["rank"] <= 10 for did in moved_ids)
    assert rows["bger_4A_219_2015"]["remote_head_recall"] is True

    summary = json.loads(NEW_SUMMARY.read_text(encoding="utf-8"))
    assert summary["verified"] is True
    assert summary["page_contract"] is True
    assert summary["mode"] == "full_loop"
    assert summary["stats"]["answer_status"] == "ready"


def test_safeguard_channels_controlled_pool():
    """Same score/text/silence conditions, only channel attribution differs:
    search, mixed and legacy rows lift; leading_case-only does not and is
    disclosed as skipped.  The row is not dropped."""
    result = rerank_product_bundle(_synthetic_bundle())
    rows = _by_id(result)
    prov = result["provenance"]["product_rerank"]["remote_safeguard"]

    assert len(result["decisions"]) == 5
    assert rows["SEARCH-FED"]["remote_safeguard"] is True
    assert rows["LEGACY-FED"]["remote_safeguard"] is True
    assert rows["MIXED-FED"]["remote_safeguard"] is True
    assert rows["LEADING-GIANT"]["remote_safeguard"] is False
    assert prov["lifted_ids"] and set(prov["lifted_ids"]) == {
        "SEARCH-FED", "LEGACY-FED", "MIXED-FED",
    }
    assert prov["n_lifted"] == 3
    assert prov["n_skipped_non_relevance_channel"] == 1
    assert prov["skipped_non_relevance_channel_ids"] == ["LEADING-GIANT"]

    # Scores match the unchanged bound: floor = 0.22 * raw_norm, and the
    # skipped giant keeps its un-lifted value (0.04 * raw_norm + 0.02 federal).
    assert rows["LEGACY-FED"]["score"] == pytest.approx(0.22 * 0.9, abs=1e-6)
    assert rows["MIXED-FED"]["score"] == pytest.approx(0.22 * 0.8, abs=1e-6)
    assert rows["SEARCH-FED"]["score"] == pytest.approx(0.22 * 0.7, abs=1e-6)
    assert rows["LEADING-GIANT"]["score"] == pytest.approx(0.04 + 0.02, abs=1e-6)
    assert rows["LEADING-GIANT"]["rank"] == 4
    assert all(rows[k]["rank"] < 4 for k in ("LEGACY-FED", "MIXED-FED", "SEARCH-FED"))


def test_discrimination_control_unconditional_safeguard_lifts_giant_to_top(monkeypatch):
    """Mutating only the channel gate (to the pre-fix unconditional rule)
    restores the measured bug: the leading-case giant is lifted to 0.22 and
    rank 1, and no row is recorded as skipped."""
    monkeypatch.setattr(
        relevance_mod, "_safeguard_channel_eligible", lambda _dec: True)
    result = rerank_product_bundle(_synthetic_bundle())
    rows = _by_id(result)
    prov = result["provenance"]["product_rerank"]["remote_safeguard"]
    assert rows["LEADING-GIANT"]["remote_safeguard"] is True
    assert rows["LEADING-GIANT"]["score"] == pytest.approx(0.22, abs=1e-6)
    assert rows["LEADING-GIANT"]["rank"] == 1
    assert prov["skipped_non_relevance_channel_ids"] == []
    assert prov["n_skipped_non_relevance_channel"] == 0
    assert prov["n_lifted"] == 4


def test_committed_safeguard_channel_artifact_matches_measurements():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-safeguard-channel-audit/1"
    assert record["run_id"] == "52590052521"
    assert record["before"]["lifted_leading_case_ids"] == LEADING_GIANTS
    assert record["before"]["answer_cited_leading_case_ids"] == [
        "bge_BGE_121_V_362", "bge_BGE_134_V_53",
    ]
    assert record["after"]["lifted_leading_case_ids"] == []
    assert record["after"]["skipped_non_relevance_channel_ids"] == sorted(LEADING_GIANTS)
    assert record["after"]["answer_cited_decision_ids"] == [
        "bge_BGE_110_II_391", "bge_BGE_139_III_24",
    ]
    assert record["after"]["head_recall_moved_ids"] == [
        "bger_4A_219_2015", "bger_4A_259_2016", "bger_4A_626_2013",
    ]
