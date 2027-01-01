"""Local decision-evidence leg of the inspect-decision path (run 52431781119).

MVP §§7-9 require the jurist to inspect a decision from the map.  The query
bundle already carries the local regeste and (for the evidence subset) the
local full_text, but before this delta the detail panel rendered only the
short search snippet, so a clicked decision whose local text was loaded could
not be read — and the upstream search snippets' ``<mark>`` highlight tags
leaked into the panel as literal markup.  The "search within current result
set" filter likewise indexed only id/court/docket/snippet/citation, so a term
in the regeste or body text was unfindable.

Shipped delta (``product/static/query.html``):

* the detail panel renders the local evidence the bundle carries — Regeste,
  the search excerpt, and a bounded local-text excerpt with the exact local
  character count (full_text is never dumped whole or misrepresented);
* ``<mark>`` highlight tags are stripped for DISPLAY only (panel + tooltip);
  the bundle rows stay byte-identical (no mutation);
* the filter indexes regeste/title/full_text/counter_evidence as well, built
  once per bundle, and ``#resultCount`` publishes the filtered/total count;
* a reference-only row still states "Référence seule" and invents no text.

These tests execute the REAL shipped page through
``product/detail_evidence_probe.js`` (dom_shim) and drive its own
showDetail()/filtered()/draw() wiring, with two discrimination controls that
prove the probe catches a removed implementation.  Display-only delta: no
retrieval, legal-usefulness, frozen-bar or serve claim.
"""
from __future__ import annotations

import json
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
PROBE = PRODUCT / "detail_evidence_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "detail_evidence" / "CYCLE_52431781119.json"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/detail_evidence_probe.js unavailable",
)

# Exact shipped-page tokens the discrimination controls mutate.
CLEAN_WIRING = 'function displayText(v){return String(v??"").replace(/<\\/?mark\\b[^>]*>/gi,"")}'
CLEAN_DETACHED = 'function displayText(v){return String(v??"")}'
REGESTE_READ = 'const reg=displayText(d.regeste).trim();'
FULLTEXT_READ = 'const full=displayText(d.full_text).trim();'
# Added in cycle 53075608384: the detail panel also shows the answer's own
# supporting excerpt(s) for a cited decision, and that excerpt can quote the
# same local regeste/full_text.  This control isolates the LOCAL-evidence
# rendering leg, so it neutralizes that independent display path too rather
# than letting the newer excerpt keep the text present after the local read is
# removed.
DETAIL_ANSWER_EVIDENCE = "detailAnswerEvidenceHtml(d.decision_id)+"


def _probe(bundle_path: Path, html_path: Path | None = None, *, expect_ok: bool = True) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    if expect_ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        assert proc.returncode in (0, 1), proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def _synthetic_bundle() -> dict:
    long_body = ("zzqxfulltoken "
                 + " ".join("motif%d" % i for i in range(1, 240))
                 + " Le tribunal examine le fondement du droit suisse.")
    return {
        "query": "question synthétique",
        "query_variants": [],
        "answer": {"status": "ready", "prose": "", "cited_decision_ids": []},
        "decisions": [
            {"decision_id": "syn-mark", "court": "BGER", "language": "fr",
             "docket_number": "4A_3/2026", "rank": 3, "score": 0.8,
             "regeste": "", "snippet": "Voici un <mark>terme</mark> surligné.",
             "full_text": "", "title": "",
             "cluster_id": 0, "x": 0.2, "y": 0.1, "counter_status": "none",
             "provenance": {}, "canonical_url": "https://example.com/syn-mark",
             "citation": ""},
            {"decision_id": "syn-regeste", "court": "BGER", "language": "fr",
             "docket_number": "4A_1/2026", "rank": 1, "score": 1.0,
             "regeste": "Art. 257d OR; <mark>résiliation</mark> pour retard de paiement.",
             "snippet": "", "full_text": "", "title": "",
             "cluster_id": 0, "x": -0.5, "y": 0.2, "counter_status": "none",
             "provenance": {}, "canonical_url": "https://example.com/syn-regeste",
             "citation": ""},
            {"decision_id": "syn-fulltext", "court": "BGER", "language": "de",
             "docket_number": "4A_2/2026", "rank": 2, "score": 0.9,
             "regeste": "", "snippet": "Kurzauszug aus dem Entscheid.",
             "full_text": long_body, "title": "",
             "cluster_id": 0, "x": -0.1, "y": 0.4, "counter_status": "none",
             "provenance": {}, "canonical_url": "https://example.com/syn-fulltext",
             "citation": ""},
            {"decision_id": "syn-pointer", "court": "BGER", "language": "it",
             "docket_number": "4A_4/2026", "rank": 4, "score": 0.7,
             "regeste": "", "snippet": "", "full_text": "", "title": "",
             "cluster_id": 0, "x": 0.6, "y": -0.3, "counter_status": "none",
             "provenance": {}, "canonical_url": "https://example.com/syn-pointer",
             "citation": ""},
        ],
        "clusters": [{"cluster_id": 0, "size": 4, "label": "synthétique"}],
        "relations": [],
        "provenance": {},
    }


def test_real_bundle_detail_exposes_local_regeste_fulltext_and_count():
    report = _probe(BUNDLE)
    inv = report["invariants"]
    assert inv["result_count_initial"] is True
    assert inv["detail_renders_regeste"] is True
    assert inv["detail_renders_full_text_excerpt"] is True
    assert inv["result_count_filtered"] is True
    assert inv["pointer_only_stays_honest"] is True
    assert inv["no_bundle_mutation"] is True
    # The measured real rows prove the feature is not vacuous on the shipped data.
    assert report["states"]["regeste"]["id"] == "bge_BGE_123_III_124"
    assert report["states"]["full_text"]["total_chars"] == 13761
    assert report["states"]["full_text"]["truncation_disclosed"] is True


def test_mark_highlight_is_cleaned_for_display_only():
    report = _probe(BUNDLE)
    mk = report["states"]["markup_cleanup"]
    assert report["invariants"]["markup_never_literal"] is True
    assert mk["id"] == "sz_gerichte_ZK1_2023_26"
    assert mk["panel_no_literal_tag"] is True and mk["tooltip_no_literal_tag"] is True
    assert mk["panel_has_word"] is True and mk["tooltip_has_word"] is True
    # Display-only: the raw bundle field still carries the upstream highlight.
    assert mk["raw_bundle_still_has_tag"] is True
    assert report["invariants"]["no_bundle_mutation"] is True


def test_filter_finds_terms_only_in_regeste_or_local_body_text():
    report = _probe(BUNDLE)
    reg = report["states"]["filter_regeste"]
    full = report["states"]["filter_full_text"]
    assert report["invariants"]["filter_matches_regeste"] is True
    assert report["invariants"]["filter_matches_full_text"] is True
    assert reg["row_visible"] is True and reg["visible"] < reg["total"]
    assert full["row_visible"] is True
    assert reg["count_text"].startswith(str(reg["visible"]) + " / ")


def test_synthetic_bundle_covers_regeste_body_markup_and_pointer(tmp_path):
    path = tmp_path / "synthetic.bundle.json"
    path.write_text(json.dumps(_synthetic_bundle(), ensure_ascii=False), encoding="utf-8")
    report = _probe(path)
    inv = report["invariants"]
    assert all(inv.values()), inv
    assert report["states"]["regeste"]["id"] == "syn-regeste"
    assert report["states"]["full_text"]["id"] == "syn-fulltext"
    assert report["states"]["filter_regeste"]["token"] == "résiliation"
    assert report["states"]["filter_full_text"]["token"] == "zzqxfulltoken"
    assert report["states"]["pointer_only"]["id"] == "syn-pointer"
    assert report["states"]["pointer_only"]["labelled"] is True
    assert report["states"]["markup_cleanup"]["word"] == "terme"


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert record["schema"] == "product-detail-evidence-probe/1"
    assert record["run_id"] == "52431781119"
    assert record["direction_version"] == 68
    fresh = _probe(BUNDLE)
    assert record["invariants"] == fresh["invariants"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["states"]["regeste"] == fresh["states"]["regeste"]
    assert record["states"]["full_text"] == fresh["states"]["full_text"]
    assert record["states"]["markup_cleanup"] == fresh["states"]["markup_cleanup"]
    assert record["states"]["filter_regeste"] == fresh["states"]["filter_regeste"]
    assert record["states"]["filter_full_text"] == fresh["states"]["filter_full_text"]


def test_discrimination_control_without_mark_cleaning_is_detected(tmp_path):
    """If displayText stops stripping <mark>, the literal tag reaches the panel."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(CLEAN_WIRING) == 1, "cleaner wiring is not the expected one"
    mutant = html.replace(CLEAN_WIRING, CLEAN_DETACHED, 1)
    assert mutant != html
    mutant_path = tmp_path / "no_clean_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["invariants"]["markup_never_literal"] is False
    # The rest of the detail leg still works: the control isolates the cleaner.
    assert broken["invariants"]["detail_renders_regeste"] is True


def test_discrimination_control_without_local_text_rendering_is_detected(tmp_path):
    """If the panel stops reading regeste/full_text, the probe must not stay green."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(REGESTE_READ) == 1, "regeste read is not the expected one"
    assert html.count(FULLTEXT_READ) == 1, "full_text read is not the expected one"
    assert html.count(DETAIL_ANSWER_EVIDENCE) == 1, "answer-evidence detail call is not the expected one"
    mutant = html.replace(REGESTE_READ, 'const reg="";', 1)
    mutant = mutant.replace(FULLTEXT_READ, 'const full="";', 1)
    mutant = mutant.replace(DETAIL_ANSWER_EVIDENCE, '""+', 1)
    assert mutant != html
    mutant_path = tmp_path / "no_local_text_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["invariants"]["detail_renders_regeste"] is False
    assert broken["invariants"]["detail_renders_full_text_excerpt"] is False
    # Markup cleaning and the filter are untouched by this control.
    assert broken["invariants"]["markup_never_literal"] is True
    assert broken["invariants"]["filter_matches_regeste"] is True


def test_shipped_page_contract_covers_the_local_evidence_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout, proc.stdout
    assert "detail panel shows the local regeste" in proc.stdout, proc.stdout
    assert "detail panel shows the bounded local text excerpt" in proc.stdout, proc.stdout
    assert "filtered map publishes its visible/total decision count" in proc.stdout, proc.stdout
