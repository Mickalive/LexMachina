"""Cycle 50444484969 — the sourced answer discloses material counter-authorities.

QUERY_MAP_MVP §8 requires the sourced answer to "mention material counter-
authorities / exceptions surfaced by the adversarial pass" and to "separate
strong propositions from uncertainty"; §6 requires uncertain classifications to
stay uncertain.  Before this delta the shipped answer prose never mentioned a
counter row: the adversarial pass wrote ``counter_status``/``counter_evidence``
on map rows and the counter panel listed them, but a jurist reading only the
answer saw a confident prose block with no reference to a limitation.

The delta (product/query/answer_counter_disclosure.py, called at the end of
``enrich_query_bundle``; plus the answer panel linking disclosed ids) is
verified here from the committed code:

* a verified counter row is named with its id, status, uncertainty and a
  verbatim slice of its own evidence — never an invented quote;
* an unverified counter row is named as kept-for-visibility with its product
  reason code, never quoted as a counter-authority;
* an absent counter set is stated only when the pass was measured; a degraded
  or writer-aborted pass reads "not measured", never "no contrary authority
  exists";
* cited_decision_ids, geometry, ranks, relations and every frozen input are
  untouched, and a re-run replaces its own section instead of duplicating it;
* the served page makes a disclosed id clickable and opens the detail panel.

Display/composition only: no retrieval, legal-usefulness, frozen-bar or serve
claim.
"""
from __future__ import annotations

import copy
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
if str(ROOT) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(ROOT))

from product.query import answer_counter_disclosure as acd  # noqa: E402
from product.query.answer_counter_disclosure import (  # noqa: E402
    MAX_QUOTE_CHARS,
    apply_answer_counter_disclosure,
    build_disclosure,
)
from product.query.bundle import validate_bundle  # noqa: E402

NODE = shutil.which("node")
PROBE = PRODUCT / "counter_disclosure_probe.js"
PAGE = PRODUCT / "static" / "query.html"


def _row(did, rank, *, status="candidate-limiting", evidence="", verified=None,
         uncertainty=None, reason=None):
    row = {
        "decision_id": did,
        "citation": did,
        "rank": rank,
        "counter_status": status,
        "counter_evidence": evidence,
    }
    if verified is not None:
        row["counter_evidence_verified"] = verified
    if uncertainty is not None:
        row["counter_uncertainty"] = uncertainty
    if reason is not None:
        row["counter_evidence_unevidenced_reason"] = reason
    return row


def _bundle(query, rows, *, adversarial=None):
    decisions = []
    for i, row in enumerate(rows):
        d = {"x": 0.1 * i, "y": -0.1 * i, "cluster_id": 0, "is_outlier": False,
             "language": "de"}
        d.update(row)
        decisions.append(d)
    bundle = {
        "query": query,
        "answer": {
            "status": "ready",
            "prose": "Provisional sourced answer.",
            "cited_decision_ids": [],
        },
        "decisions": decisions,
        "clusters": [{"cluster_id": 0, "label": "cluster"}],
        "relations": [],
        "provenance": {}
        if adversarial is None
        else {"adversarial_retrieval": dict(adversarial)},
    }
    return bundle


QUOTE_DE = (
    "Eine ausserordentliche Kündigung ist nur bei schwerwiegender Pflichtverletzung "
    "zulässig; die ordentliche Kündigung bleibt davon unberührt."
)


# ---------------------------------------------------------------------------
# 1. verbatim evidenced quote, named with status/uncertainty
# ---------------------------------------------------------------------------

def test_evidenced_counter_row_is_quoted_verbatim_with_status_and_uncertainty():
    bundle = _bundle("Kündigung Mietvertrag", [
        _row("bge_1", 2, evidence=QUOTE_DE, verified=True, uncertainty=0.25),
        _row("bge_2", 1, status="none"),
    ])
    out = apply_answer_counter_disclosure(bundle)
    d = out["answer"]["counter_authority_disclosure"]
    assert d["schema"] == acd.SCHEMA
    assert d["applied"] is True and d["attached_to_prose"] is True
    assert d["n_counter_rows"] == 1
    assert d["n_evidenced"] == 1 and d["n_unevidenced"] == 0
    entry = d["evidenced"][0]
    assert entry["decision_id"] == "bge_1"
    assert entry["counter_status"] == "candidate-limiting"
    assert entry["quote"] == QUOTE_DE
    assert entry["quote_truncated"] is False
    # the section is appended after the untouched provisional prose
    prose = out["answer"]["prose"]
    assert prose.startswith("Provisional sourced answer.")
    assert QUOTE_DE in prose
    assert "bge_1" in prose
    assert "0.25" in prose
    # German query → German header
    assert "Gegenautoritäten und Ausnahmen" in d["section"]
    assert d["language"] == "de"
    # decision_ids lists the disclosed row; no citation was invented
    assert d["decision_ids"] == ["bge_1"]
    assert out["answer"]["cited_decision_ids"] == []
    assert d["verbatim_only"] is True


def test_unevidenced_counter_row_is_named_but_never_quoted_as_authority():
    bundle = _bundle("Kündigung Mietvertrag", [
        _row("bge_9", 3, status="candidate-limiting", evidence="unverified text",
             verified=False, reason="no_intent_marker"),
    ])
    out = apply_answer_counter_disclosure(bundle)
    d = out["answer"]["counter_authority_disclosure"]
    assert d["n_evidenced"] == 0 and d["n_unevidenced"] == 1
    assert d["evidenced"] == []
    assert d["unevidenced"][0]["reason_code"] == "no_intent_marker"
    assert "unverified text" not in out["answer"]["prose"]
    assert "bge_9" in out["answer"]["prose"]
    assert "no_intent_marker" in out["answer"]["prose"]
    assert "keine Qualifikation" in out["answer"]["prose"]


def test_quote_is_clipped_at_a_whitespace_boundary_and_marked_truncated():
    long_quote = " ".join(["Wort"] * 200)
    bundle = _bundle("Kündigung Mietvertrag", [
        _row("bge_1", 1, evidence=long_quote, verified=True),
    ])
    d = build_disclosure(bundle)
    entry = d["evidenced"][0]
    assert entry["quote_truncated"] is True
    assert len(entry["quote"]) <= MAX_QUOTE_CHARS
    assert long_quote.startswith(entry["quote"])
    assert entry["quote_chars_full"] > MAX_QUOTE_CHARS
    assert " […]" in d["section"]


# ---------------------------------------------------------------------------
# 2. absence is asserted only when the pass was measured
# ---------------------------------------------------------------------------

def test_measured_pass_with_no_counter_rows_says_so_explicitly():
    bundle = _bundle("Kündigung Mietvertrag", [_row("bge_1", 1, status="none")],
                     adversarial={"attempted": True, "adversarial_status": "MEASURED"})
    d = build_disclosure(bundle)
    assert d["counter_pass_measured"] is True
    assert d["applied"] is True
    assert "keine belegte Gegenautorität" in d["section"]


def test_degraded_or_writer_aborted_pass_is_not_measured_not_absent():
    bundle = _bundle("Kündigung Mietvertrag", [_row("bge_1", 1, status="none")],
                     adversarial={"attempted": True, "adversarial_status":
                                  "DEGRADED_WRITER_ABORT", "degraded": True,
                                  "degradation_code": "e_EMISSION_WRITER_ABORT"})
    d = build_disclosure(bundle)
    assert d["counter_pass_measured"] is False
    assert "nicht gemessen" in d["section"]
    assert "e_EMISSION_WRITER_ABORT" in d["section"]
    assert "keine belegte Gegenautorität" not in d["section"]


def test_unrun_pass_does_not_add_a_claim_to_the_answer():
    bundle = _bundle("Kündigung Mietvertrag", [_row("bge_1", 1, status="none")])
    out = apply_answer_counter_disclosure(bundle)
    assert out["answer"]["prose"] == "Provisional sourced answer."
    assert out["answer"]["counter_authority_disclosure"]["applied"] is False
    assert out["provenance"]["answer_counter_disclosure"]["applied"] is False


# ---------------------------------------------------------------------------
# 3. idempotent, deterministic, side-effect free
# ---------------------------------------------------------------------------

def test_apply_is_idempotent_and_deterministic():
    rows = [
        _row("bge_1", 2, evidence=QUOTE_DE, verified=True, uncertainty=0.4),
        _row("bge_2", 1, evidence="", verified=False, reason="pivot_absent"),
    ]
    first = apply_answer_counter_disclosure(_bundle("Kündigung Mietvertrag", rows))
    once = first["answer"]["prose"]
    twice = apply_answer_counter_disclosure(copy.deepcopy(first))
    assert twice["answer"]["prose"] == once
    assert twice["answer"]["prose"].count("Gegenautoritäten und Ausnahmen") == 1
    # a fresh bundle produces the identical section (deterministic)
    again = apply_answer_counter_disclosure(_bundle("Kündigung Mietvertrag", rows))
    assert again["answer"]["counter_authority_disclosure"]["section"] == \
        first["answer"]["counter_authority_disclosure"]["section"]


def test_disclosure_never_moves_a_point_or_edits_rows_or_clusters():
    bundle = _bundle("Kündigung Mietvertrag", [
        _row("bge_1", 1, evidence=QUOTE_DE, verified=True, uncertainty=0.2),
        _row("bge_2", 2, evidence="", verified=False, reason="pivot_absent"),
    ], adversarial={"attempted": True, "adversarial_status": "MEASURED"})
    bundle["answer"]["cited_decision_ids"] = ["bge_1"]
    before_rows = copy.deepcopy(bundle["decisions"])
    before_clusters = copy.deepcopy(bundle["clusters"])
    out = apply_answer_counter_disclosure(copy.deepcopy(bundle))
    assert out["decisions"] == before_rows
    assert out["clusters"] == before_clusters
    assert out["answer"]["cited_decision_ids"] == ["bge_1"]


def test_language_follows_the_query():
    rows = [_row("bge_1", 1, evidence=QUOTE_DE, verified=True)]
    fr = build_disclosure(_bundle("Le bailleur doit respecter le congé pour le bail", rows))
    it = build_disclosure(_bundle("Il locatore può disdetta il contratto di locazione", rows))
    assert fr["language"] == "fr"
    assert fr["section"].startswith("Contre-autorités et exceptions")
    assert it["language"] == "it"
    assert it["section"].startswith("Contro-autorità ed eccezioni")


# ---------------------------------------------------------------------------
# 4. pipeline integration on the shipped fixture path
# ---------------------------------------------------------------------------

def _fixture_enriched():
    from product.query.pipeline import enrich_query_bundle, run_query_initial

    initial = run_query_initial("Kündigung Mietvertrag Mietrecht", top_n=100,
                                retrieval_mode="fixture")
    geo = {d["decision_id"]: (d["x"], d["y"], d["cluster_id"], d.get("is_outlier"))
           for d in initial["decisions"]}
    enriched = enrich_query_bundle(initial, retrieval_mode="fixture",
                                   fixture_generation=True, evidence_count=12)
    return initial, enriched, geo


def test_fixture_enrichment_attaches_the_section_without_moving_the_map():
    initial, enriched, geo = _fixture_enriched()
    assert validate_bundle(enriched) == []
    d = enriched["answer"]["counter_authority_disclosure"]
    assert d["schema"] == acd.SCHEMA
    assert d["applied"] is True
    prose = enriched["answer"]["prose"]
    assert "Gegenautoritäten und Ausnahmen" in prose
    assert prose.startswith("Fixture grounded answer")
    ids = {row["decision_id"] for row in enriched["decisions"]}
    assert set(d["decision_ids"]) <= ids
    after = {row["decision_id"]: (row["x"], row["y"], row["cluster_id"],
                                  row.get("is_outlier"))
             for row in enriched["decisions"]}
    assert after == geo
    # every quote in the structured record is a verbatim slice of that row's text
    by_id = {row["decision_id"]: row for row in enriched["decisions"]}
    for entry in d["evidenced"]:
        own = " ".join(str(by_id[entry["decision_id"]].get("counter_evidence") or "").split())
        assert own.startswith(entry["quote"])
        assert by_id[entry["decision_id"]].get("counter_evidence_verified") is True
    # provenance carries the same counts, so an auditor can hash the section
    prov = enriched["provenance"]["answer_counter_disclosure"]
    assert prov["applied"] is True
    assert prov["n_counter_rows"] == d["n_counter_rows"]
    assert len(prov["section_sha256"]) == 64


# ---------------------------------------------------------------------------
# 5. rendered page links a disclosed id into the same detail panel
# ---------------------------------------------------------------------------

pytestmark_node = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/counter_disclosure_probe.js unavailable",
)


def _run_probe(bundle_path: Path, html_path: Path | None = None):
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)


@pytestmark_node
def test_rendered_answer_links_disclosed_ids_and_opens_detail(tmp_path):
    initial, enriched, _ = _fixture_enriched()
    # ensure the bundle under test carries an evidenced row too
    for row in enriched["decisions"]:
        if row.get("counter_status") not in (None, "none", "cited"):
            row["counter_evidence"] = QUOTE_DE
            row["counter_evidence_verified"] = True
            break
    apply_answer_counter_disclosure(enriched)
    d = enriched["answer"]["counter_authority_disclosure"]
    assert d["n_evidenced"] >= 1
    path = tmp_path / "bundle.json"
    path.write_text(json.dumps(enriched, ensure_ascii=False), encoding="utf-8")

    proc = _run_probe(path)
    report = json.loads(proc.stdout)
    assert proc.returncode == 0, report
    assert report["all_invariants"] is True
    assert report["invariants"]["every_disclosed_id_is_linked"] is True
    assert report["invariants"]["open_cited_opens_the_decision"] is True
    assert report["invariants"]["geometry_identical"] is True
    assert set(report["expected"]["disclosed"]) <= set(report["observed"]["anchor_ids"])


@pytestmark_node
def test_probe_discriminates_when_disclosed_ids_are_not_linked(tmp_path):
    """Control: remove the disclosure-link branch from a copy of the page."""
    initial, enriched, _ = _fixture_enriched()
    for row in enriched["decisions"]:
        if row.get("counter_status") not in (None, "none", "cited"):
            row["counter_evidence"] = QUOTE_DE
            row["counter_evidence_verified"] = True
            break
    apply_answer_counter_disclosure(enriched)
    path = tmp_path / "bundle.json"
    path.write_text(json.dumps(enriched, ensure_ascii=False), encoding="utf-8")
    html = PAGE.read_text(encoding="utf-8")
    needle = "const disclosed=((a.counter_authority_disclosure||{}).decision_ids||[]).filter(inBundle);"
    assert needle in html
    broken = tmp_path / "query_broken.html"
    broken.write_text(html.replace(needle, "const disclosed=[];"), encoding="utf-8")
    proc = _run_probe(path, broken)
    report = json.loads(proc.stdout)
    assert proc.returncode == 1
    assert report["invariants"]["every_disclosed_id_is_linked"] is False
