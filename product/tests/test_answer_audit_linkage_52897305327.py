"""Answer ↔ counter-authority audit linkage + one-click reset (run 52897305327).

QUERY_MAP_MVP §8 requires the sourced answer to "mention material
counter-authorities / exceptions surfaced by the adversarial pass" and to
"provide links / identifiers", and §9 requires "reset / fit view".  Before
this delta the answer panel listed only the SUPPORTING sources — the counter
rows the independent pass found lived one sidebar scroll away from the answer
they audit — and the toolbar had fit but no reset, so a map narrowed to
"0 / 150 décisions visibles" had to be unwound control by control.

Shipped delta (``product/static/query.html``, display/controller only):

* ``renderAnswer()`` lists every qualified counter row in the answer panel
  (``id="answerCounters"``, capped at ``ANSWER_COUNTER_MAX=10`` with the
  remainder disclosed), one click from the decision panel via
  ``openCounterFromAnswer()``; each row carries the status/rank pills, the
  unevidenced state and the v68 downgrade reason, and a per-row marker stating
  whether THIS answer's prose mentions the authority
  (``mentionnée / non mentionnée dans la réponse``) — a fact about the
  answer, never a quality claim about the authority.  A bundle with no
  counter row renders no counter section at all.
* ``#resetView`` / ``resetView()`` returns every filter control to neutral,
  clears the cluster focus, the selection and the tooltip, refits the view and
  publishes the full visible/total count.  Bundle rows, geometry, ranks and
  cluster ids are never mutated and nothing is re-retrieved.

Tests execute the REAL shipped page through
``product/answer_audit_linkage_probe.js`` (dom_shim) on the synthetic bundle,
the fixture bundle and the committed four-question offline slice family, plus
a committed artifact and five discrimination controls against the page
contract.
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
PROBE = PRODUCT / "answer_audit_linkage_probe.js"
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
ARTIFACT = (ROOT / "results" / "product" / "answer_audit_linkage"
            / "CYCLE_52897305327.json")

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/answer_audit_linkage_probe.js unavailable",
)

# Exact shipped-page tokens the discrimination controls mutate (each verified
# unique in the shipped page before this test asserts on it).
ROW_ID = 'id="answerCounters"'
ROW_ID_MUTANT = 'id="answerCountersOff"'
UNMENTIONED = "non mentionnée dans la réponse"
UNMENTIONED_MUTANT = "mentionnée dans la réponse"
ANSWER_MAX = "const ANSWER_COUNTER_MAX=10;"
ANSWER_MAX_WIDE = "const ANSWER_COUNTER_MAX=99;"
RESET_WIRE = 'document.getElementById("resetView").onclick=resetView;'
RESET_WIRE_MUTANT = "/* reset wiring suppressed by discrimination control */"
COUNTER_GATE = "if(counters.length){"
COUNTER_GATE_MUTANT = "if(true){"


def _probe(bundle_path: Path | None = None, html_path: Path | None = None,
           *, expect_ok: bool = True) -> dict:
    cmd = [NODE, str(PROBE)]
    if bundle_path is not None:
        cmd.append(str(bundle_path))
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT),
                          timeout=180)
    if expect_ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        assert proc.returncode in (0, 1), proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_synthetic_bundle_all_linkage_and_reset_invariants_hold():
    report = _probe()
    assert report["probe"] == "answer_audit_linkage_probe/1"
    assert report["n_decisions"] == 14
    assert all(report["invariants"].values()), report["invariants"]
    s = report["states"]["synthetic"]
    assert s["failures"] == []
    assert s["n_counters"] == 12
    assert s["listed"] == 10
    assert s["hidden_disclosed"] is True
    assert s["mentioned_marked"] is True and s["unmentioned_marked"] is True
    assert s["unevidenced_published"] is True
    assert s["adv_only_counted"] is True
    assert s["no_counter_claims_nothing"] is True
    assert s["link_opens_detail"] is True and s["link_status_names_route"] is True
    assert s["reset"]["wired"] is True
    assert s["reset"]["narrowed_pts"] == 0
    assert s["reset"]["after"]["pts"] == 14
    assert s["reset"]["after"]["focus"] is None
    assert s["reset"]["after"]["sel"] is None
    assert s["bundle_rows_identical"] is True


def test_fixture_bundle_answer_panel_links_its_real_counter_row():
    report = _probe(BUNDLE)
    assert all(report["invariants"].values()), report["invariants"]
    real = report["states"]["real"]
    assert real["failures"] == []
    assert real["n_counters"] >= 1
    assert real["row_present"] is True
    assert real["listed"] == min(real["n_counters"], real["cap"])
    assert real["bundle_rows_identical"] is True


@pytest.mark.parametrize("rel", FAMILY)
def test_offline_slice_family_answer_panel_and_reset_hold(rel):
    path = SLICE_DIR / rel
    if not path.is_file():
        pytest.skip(f"offline slice fixture absent: {rel}")
    report = _probe(path)
    assert all(report["invariants"].values()), (
        rel, report["failed_invariants"], report["states"]["real"]["failures"])
    real = report["states"]["real"]
    assert real["failures"] == []
    assert real["bundle_rows_identical"] is True
    # A bundle with no counter row must claim no counter section (already
    # covered by the invariant); a bundle with counter rows must list them all
    # up to the cap and disclose any remainder.
    if real["n_counters"]:
        assert real["row_present"] is True
        assert real["listed"] == min(real["n_counters"], real["cap"])


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    fresh = _probe(BUNDLE)
    assert record["probe"] == fresh["probe"] == "answer_audit_linkage_probe/1"
    assert record["invariants"] == fresh["invariants"]
    assert record["states"] == fresh["states"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["n_clusters"] == fresh["n_clusters"]
    assert record["failed_invariants"] == fresh["failed_invariants"] == []


def _mutant(tmp_path: Path, old: str, new: str, name: str) -> Path:
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(old) == 1, f"expected one mutation anchor for {name}"
    path = tmp_path / name
    path.write_text(html.replace(old, new, 1), encoding="utf-8")
    return path


def test_discrimination_control_missing_answer_counter_row_is_detected(tmp_path):
    mutant = _mutant(tmp_path, ROW_ID, ROW_ID_MUTANT, "no_answer_row_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    inv = broken["invariants"]
    assert inv["answer_counter_row_present"] is False
    assert broken["states"]["synthetic"]["row_present"] is False


def test_discrimination_control_always_mentioned_marker_is_detected(tmp_path):
    mutant = _mutant(tmp_path, UNMENTIONED, UNMENTIONED_MUTANT,
                     "always_mentioned_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["mention_markers_honest"] is False
    s = broken["states"]["synthetic"]
    assert s["unmentioned_marked"] is False


def test_discrimination_control_silent_answer_truncation_is_detected(tmp_path):
    mutant = _mutant(tmp_path, ANSWER_MAX, ANSWER_MAX_WIDE,
                     "wide_answer_counter_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["answer_counter_truncation_disclosed"] is False
    assert broken["states"]["synthetic"]["listed"] == 12
    assert broken["states"]["synthetic"]["hidden_disclosed"] is False


def test_discrimination_control_unwired_reset_is_detected(tmp_path):
    mutant = _mutant(tmp_path, RESET_WIRE, RESET_WIRE_MUTANT,
                     "unwired_reset_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    inv = broken["invariants"]
    assert inv["reset_returns_full_unfiltered_bundle"] is False
    assert broken["states"]["synthetic"]["reset"]["wired"] is False


def test_discrimination_control_empty_counter_claim_is_detected(tmp_path):
    mutant = _mutant(tmp_path, COUNTER_GATE, COUNTER_GATE_MUTANT,
                     "empty_counter_claim_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["no_counter_bundle_claims_no_section"] is False
    assert broken["states"]["synthetic"]["no_counter_claims_nothing"] is False


def test_shipped_page_contract_covers_the_linkage_and_reset_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    match = re.search(r"PASS (\d+) assertions", proc.stdout)
    assert match and int(match.group(1)) >= 117, proc.stdout
    assert "answer panel lists the counter-authorities the independent pass found" in proc.stdout
    assert "a counter the prose never names is marked NOT mentioned, never silently implied" in proc.stdout
    assert "an answer whose bundle has no counter row claims no counter section" in proc.stdout
    assert "reset never mutates bundle rows, geometry or relations" in proc.stdout


def test_shipped_page_declares_the_reset_control_and_wiring():
    html = PAGE.read_text(encoding="utf-8")
    assert html.count('id="resetView"') == 1
    assert html.count(RESET_WIRE) == 1
    assert "Réinitialiser" in html
