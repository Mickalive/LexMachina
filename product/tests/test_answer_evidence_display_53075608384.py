"""Sourced-answer evidence leg (run 53075608384, FAST-MVP).

QUERY_MAP_MVP §8 requires the sourced answer to cite decisions actually
retrieved and to let the user inspect what the answer rests on.  Every enriched
``query_result_bundle`` already carries ``answer.statements`` — verbatim
excerpts supporting the answer, each bound to a retrieved ``decision_id`` (the
extractive fallback, the concept-coverage repair and the generative-audit path
all emit them).  Before this delta the shipped page rendered ONLY the prose and
the cited-id chips: the per-claim supporting excerpt was invisible in the very
interface offered to audit the answer, and clicking a cited decision showed the
decision text but not the excerpt the answer relied on.

Shipped delta (``product/static/query.html``):
* ``renderAnswerEvidence()`` renders ``answer.statements`` under the answer
  (``#answerEvidence``), stripping ONLY upstream ``<mark>`` tags for display;
* each statement's decision id is a clickable link into the decision panel when
  the decision is on the map; an id absent from the map is shown with an
  explicit "décision absente de la carte" pill and never linked;
* long excerpts are bounded at ``ANSWER_STATEMENT_CHARS`` (420) and the list at
  ``ANSWER_STATEMENT_MAX`` (12), each with explicit disclosure; cited decisions
  that carry no excerpt in the bundle are named;
* ``detailAnswerEvidenceHtml()`` shows the same excerpt(s) inside the decision
  detail panel, closing the answer -> evidence -> map audit loop.

Raw bundle rows, answer bytes and geometry are never mutated.  Tests execute
the REAL shipped page through ``product/answer_evidence_probe.js`` (dom_shim)
on a synthetic bundle, the fixture bundle, the committed four-question offline
slice family and a committed artifact, plus five discrimination controls.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

NODE = shutil.which("node")
PROBE = PRODUCT / "answer_evidence_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
SLICE_DIR = ROOT / "results" / "product" / "offline_slice"
FAMILY = [
    "40247189361-rent-default/rent-default.bundle.json",
    "40247189361-petty-theft-dismissal/petty-theft-dismissal.bundle.json",
    "40247189361-corporate-criminal-liability/corporate-criminal-liability.bundle.json",
    "40247189361-business-judgment-rule/business-judgment-rule.bundle.json",
]
ARTIFACT = ROOT / "results" / "product" / "answer_evidence" / "CYCLE_53075608384.json"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/answer_evidence_probe.js unavailable",
)

# Exact shipped-page tokens the discrimination controls mutate.
CLEAN_TEXT = "const t=displayText(text).trim();"
RAW_TEXT = 'const t=String(text).trim();'
CAP = "const ANSWER_STATEMENT_MAX=12;"
CAP_WIDE = "const ANSWER_STATEMENT_MAX=99;"
LINK_KNOWN = 'if(statementDecisionOnMap(id))return citedLink(id);'
LINK_ALL = 'if(id)return citedLink(id);'
MISSING_FN = 'return cited.filter(id=>typeof id==="string"&&id&&!covered.has(id));'
MISSING_EMPTY = "return [];"
DETAIL_CALL = "detailAnswerEvidenceHtml(d.decision_id)+"
DETAIL_REMOVED = '""+'


def _probe(bundle_path: Path | None = None, html_path: Path | None = None,
           *, expect_ok: bool = True) -> dict:
    cmd = [NODE, str(PROBE)]
    if bundle_path is not None:
        cmd.append(str(bundle_path))
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    if expect_ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        assert proc.returncode in (0, 1), proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_synthetic_bundle_all_answer_evidence_invariants_hold():
    report = _probe()
    assert report["probe"] == "answer_evidence_probe/1"
    assert report["n_decisions"] == 4
    assert all(report["invariants"].values()), report["invariants"]
    s = report["states"]["synthetic"]
    assert s["n_statements"] == 15
    assert s["rows_rendered"] == 12
    assert s["list_truncation_disclosed"] is True
    assert s["unknown_id_shown_unlinked"] is True
    assert s["missing_citation_disclosed"] is True
    assert s["bundle_rows_identical"] is True
    assert s["bundle_answer_identical"] is True
    assert s["geometry_identical"] is True


def test_fixture_bundle_answer_statements_are_shown_and_clean():
    report = _probe(BUNDLE)
    assert all(report["invariants"].values()), report["invariants"]
    real = report["states"]["real"]
    assert real["n_statements"] == 2
    assert real["failures"] == []
    assert real["markup_free"] is True
    assert real["detail_evidence_present"] is True
    assert real["section_rendered"] is True


@pytest.mark.parametrize("rel", FAMILY)
def test_offline_slice_family_answer_statements_are_auditable(rel):
    path = SLICE_DIR / rel
    if not path.is_file():
        pytest.skip(f"offline slice fixture absent: {rel}")
    report = _probe(path)
    assert all(report["invariants"].values()), (
        rel, report["failed_invariants"], report["states"]["real"]["failures"])
    real = report["states"]["real"]
    assert real["n_statements"] >= 1
    assert real["failures"] == []
    assert real["markup_free"] is True
    assert real["detail_evidence_present"] is True
    # The four-question family cites more decisions than it quotes: the honest
    # missing-excerpt disclosure must fire when that is the case.
    assert real["n_cited_missing_evidence"] >= 0
    if real["n_cited_missing_evidence"]:
        assert real["missing_disclosed"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    fresh = _probe(BUNDLE)
    assert record["probe"] == fresh["probe"] == "answer_evidence_probe/1"
    assert record["invariants"] == fresh["invariants"]
    assert record["states"] == fresh["states"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["n_clusters"] == fresh["n_clusters"]
    assert record["failed_invariants"] == fresh["failed_invariants"] == []


def test_page_contract_carries_the_answer_evidence_assertions():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)], capture_output=True, text=True,
        cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "answer panel renders the supporting excerpts from answer.statements" in proc.stdout
    assert "cited decision detail shows its cleaned supporting excerpt(s)" in proc.stdout
    match = re.search(r"PASS (\d+) assertions", proc.stdout)
    assert match and int(match.group(1)) >= 109, proc.stdout


def _mutant(tmp_path: Path, old: str, new: str, name: str) -> Path:
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(old) == 1, f"expected one mutation anchor for {name}"
    path = tmp_path / name
    path.write_text(html.replace(old, new, 1), encoding="utf-8")
    return path


def test_discrimination_control_uncleaned_markup_is_detected(tmp_path):
    mutant = _mutant(tmp_path, CLEAN_TEXT, RAW_TEXT, "raw_answer_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["answer_evidence_markup_cleaned"] is False
    assert broken["states"]["synthetic"]["evidence_markup_free"] is False


def test_discrimination_control_silent_list_truncation_is_detected(tmp_path):
    mutant = _mutant(tmp_path, CAP, CAP_WIDE, "wide_answer_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["answer_evidence_list_truncation_disclosed"] is False
    assert broken["states"]["synthetic"]["rows_rendered"] == 15
    assert broken["states"]["synthetic"]["list_truncation_disclosed"] is False


def test_discrimination_control_unknown_id_linked_is_detected(tmp_path):
    mutant = _mutant(tmp_path, LINK_KNOWN, LINK_ALL, "linkall_answer_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["answer_evidence_unknown_id_not_linked"] is False
    assert broken["states"]["synthetic"]["unknown_id_shown_unlinked"] is False


def test_discrimination_control_missing_citation_disclosure_removed_is_detected(tmp_path):
    mutant = _mutant(tmp_path, MISSING_FN, MISSING_EMPTY, "nomissing_answer_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["answer_evidence_missing_citation_disclosed"] is False
    assert broken["states"]["synthetic"]["missing_citation_disclosed"] is False


def test_discrimination_control_detail_evidence_removed_is_detected(tmp_path):
    mutant = _mutant(tmp_path, DETAIL_CALL, DETAIL_REMOVED, "nodetail_answer_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["detail_shows_answer_evidence"] is False
    assert broken["states"]["synthetic"]["detail_evidence_present"] is False
