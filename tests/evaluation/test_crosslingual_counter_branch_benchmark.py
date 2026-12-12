#!/usr/bin/env python3
"""Contract tests for evaluation/crosslingual_counter_branch_benchmark.py.

Pins the freeze-first and reuse-first properties of run 48938731826 and the
pure measurement logic. These tests do NOT write any claim-bearing record and
do NOT edit any frozen bar/rubric.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from evaluation import crosslingual_counter_branch_benchmark as B  # noqa: E402
from evaluation.retrieval_gate import frozen as F  # noqa: E402

HYP = REPO / B.HYPOTHESIS_RELPATH
FREEZE = REPO / B.FREEZE_RELPATH


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _row(decision_id: str, language: str, court: str = "test_court") -> dict:
    return {
        "decision_id": decision_id,
        "canonical_decision_id": decision_id,
        "docket_number": "1",
        "citation_string_de": "",
        "citation_string_fr": "",
        "citation_string_it": "",
        "language": language,
        "canonical_url": f"https://mcp.opencaselaw.ch/entscheid/{decision_id}",
        "court": court,
    }


def _cell(slug: str, language: str, rows: list[dict]) -> dict:
    return {
        "query_key": f"counter:{slug}:{language}",
        "channel": "counter",
        "slug": slug,
        "language": language,
        "status": 200,
        "n_rows": len(rows),
        "raw_sha256": "0" * 64,
        "cache_body_rehash": "0" * 64,
        "rows": rows,
    }


def test_freeze_pins_hypothesis_digest():
    hyp = json.loads(HYP.read_text(encoding="utf-8"))
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    assert freeze["hypothesis_sha256_at_freeze"] == sha(HYP)
    assert freeze["hypothesis_file"] == B.HYPOTHESIS_RELPATH
    assert hyp["github_run"] == 48938731826
    assert hyp["direction_version"] == 68


def test_freeze_pins_are_the_accepted_predicates():
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    pins = freeze["pins"]
    assert pins["evaluation/retrieval_gate/frozen_retrieval_benchmark.json"] == (
        "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72")
    assert pins["evaluation/frozen_bars/RULES_LABEL.json"] == (
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608")
    got = B.pins_match(pins)
    assert got["all_match"], [r for r in got["checks"] if not r["match"]]


def test_branch_present_when_record_language_is_a_strict_subset():
    rows = {
        "fr": [_row("hit_A_2020_1", "fr")],
        "de": [_row("hit_B_2020_2", "de")],
        "it": [_row("unrelated_2021_9", "it")],
    }
    question = {
        "slug": "q",
        "record_language": "fr",
        "known_counter_ids": [
            {"id": "hit_A_2020_1"}, {"id": "hit_B_2020_2"},
        ],
    }
    cells = {f"counter:q:{l}": _cell("q", l, rows[l]) for l in F.LANGUAGES}
    slug = B.measure_slug(question, cells)
    assert slug["measurable"] is True
    assert slug["record_language_hits"] == ["hit_A_2020_1"]
    assert slug["union_hits"] == ["hit_A_2020_1", "hit_B_2020_2"]
    assert slug["crosslingual_only_ids"] == ["hit_B_2020_2"]
    assert slug["branch_present"] is True
    assert slug["cross_lingual_matches"] == []
    decision = B.decide([slug])
    assert decision["verdict"] == B.VERDICT_BRANCH
    assert decision["exit_code"] == B.EXIT_BRANCH


def test_no_branch_when_all_languages_reach_the_same_set():
    rows = {
        "fr": [_row("hit_A_2020_1", "fr")],
        "de": [_row("hit_A_2020_1", "de")],
        "it": [_row("hit_A_2020_1", "it")],
    }
    question = {"slug": "q", "record_language": "fr",
                "known_counter_ids": [{"id": "hit_A_2020_1"}]}
    cells = {f"counter:q:{l}": _cell("q", l, rows[l]) for l in F.LANGUAGES}
    slug = B.measure_slug(question, cells)
    assert slug["branch_present"] is False
    assert B.decide([slug])["verdict"] == B.VERDICT_NO_BRANCH


def test_not_measured_when_a_cell_is_absent():
    question = {"slug": "q", "record_language": "fr",
                "known_counter_ids": [{"id": "hit_A_2020_1"}]}
    cells = {"counter:q:fr": _cell("q", "fr", [_row("hit_A_2020_1", "fr")])}
    slug = B.measure_slug(question, cells)
    assert slug["measurable"] is False
    assert B.decide([slug])["verdict"] == B.VERDICT_NOT_MEASURED


def test_cross_lingual_match_is_detected():
    rows = {
        "fr": [_row("hit_A_2020_1", "de")],  # German decision hit by FR query
        "de": [],
        "it": [],
    }
    question = {"slug": "q", "record_language": "fr",
                "known_counter_ids": [{"id": "hit_A_2020_1"}]}
    cells = {f"counter:q:{l}": _cell("q", l, rows[l]) for l in F.LANGUAGES}
    slug = B.measure_slug(question, cells)
    assert slug["cross_lingual_matches"] == ["hit_A_2020_1"]
    assert slug["decision_language_counts"] == {"de": 1}


@pytest.mark.skipif(not (REPO / B.CACHE_RELDIR).is_dir(),
                    reason="frozen retrieval cache not present")
def test_real_frozen_cache_measurement_is_non_vacuous():
    spec = F.load_frozen()
    cells, meta = B.replay_cells(spec, REPO / B.CACHE_RELDIR)
    assert len(cells) == 24
    cells_by_key = {c["query_key"]: c for c in cells}
    slugs = [B.measure_slug(q, cells_by_key) for q in spec["questions"]]
    decision = B.decide(slugs)
    assert decision["verdict"] in {B.VERDICT_BRANCH, B.VERDICT_NO_BRANCH}
    # non-vacuity: the frozen population carries known ids and reaches some.
    assert sum(s["n_known"] for s in slugs) == 28
    assert sum(s["n_union_hits"] for s in slugs) > 0
    # every branch id is algebraically union - record-language reach.
    for s in slugs:
        assert set(s["crosslingual_only_ids"]) == (
            set(s["union_hits"]) - set(s["record_language_hits"]))
