"""Answer-panel counter-authority mention (run 52877274058).

QUERY_MAP_MVP §8 requires the sourced AI answer to "mention material
counter-authorities / exceptions surfaced by the adversarial pass".  The
sidebar carries the counter and discovery panels in their own sections, but
the ANSWER panel itself never mentioned them: a jurist reading the answer
could not tell whether the independent pass had found anything against it
without leaving the answer.

Shipped delta (``product/static/query.html``): ``answerCounterNote()`` appends
a note to ``#answerMeta`` derived ONLY from rows the bundle already carries,
reusing the sidebar's own predicates (``isCounter`` / ``counterEvidenced`` /
``isAdversarial`` / ``surfaceOnly``):

* an evidenced counter is stated "qualifiée et étayée";
* a downgraded/unevidenced counter is stated "non étayée · conservée pour
  visibilité" (never as a confident counter);
* an independent-pass discovery is stated "aucune qualification établie ·
  découverte seule" (never as a counter-authority);
* the heuristic counter-surface is reported as a COUNT ONLY;
* a bundle with none of the three says so explicitly instead of staying
  silent;
* every listed row is one click (``openAnswerNote``) into the same decision
  panel a map click opens.

Display-only: bundle rows, coordinates, ranks and cluster ids are never
mutated.

Tests execute the REAL shipped page through
``product/answer_counter_note_probe.js`` (dom_shim), on the synthetic bundle,
the zero-state bundle, the fixture bundle, the committed four-question offline
slice family and a committed artifact, with four discrimination controls.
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
PROBE = PRODUCT / "answer_counter_note_probe.js"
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
ARTIFACT = ROOT / "results" / "product" / "answer_counter_note" / "CYCLE_52877274058.json"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/answer_counter_note_probe.js unavailable",
)

# Exact shipped-page tokens the discrimination controls mutate.
NOTE_APPEND = "  const note=answerCounterNote();"
NOTE_SUPPRESSED = '  const note="";'
DISCOVERY_STATE = 'if(isAdversarial(d))return{cls:"disc",txt:"aucune qualification établie · découverte seule"};'
DISCOVERY_MISLABEL = 'if(isAdversarial(d))return{cls:"disc",txt:"qualifiée et étayée"};'
ZERO_STATE = "aucune contre-autorité, exception ni découverte dans ce bundle"
ZERO_NEUTERED = "aucun élément à signaler dans ce bundle"
EVIDENCED_COUNT = '+" ("+evidenced.length+" étayée"'
EVIDENCED_COUNT_WRONG = '+" ("+counters.length+" étayée"'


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


def test_synthetic_bundle_all_note_invariants_hold():
    report = _probe()
    assert report["probe"] == "answer_counter_note_probe/1"
    assert report["n_decisions"] == 9
    assert all(report["invariants"].values()), report["invariants"]
    s = report["states"]["synthetic"]
    assert s["n_counters"] == 2
    assert s["n_evidenced"] == 1
    assert s["n_unevidenced"] == 1
    assert s["n_discoveries"] == 2
    assert s["n_surfaces"] == 1
    assert s["note_present"] is True
    assert s["header_has_counter_count"] is True
    assert s["discovery_never_qualified"] is True
    assert s["surface_never_qualified"] is True
    assert s["handler_opens_detail"] is True
    assert s["bundle_rows_identical"] is True
    assert s["geometry_identical"] is True


def test_zero_state_bundle_says_so_and_no_bundle_has_no_note():
    report = _probe()
    z = report["states"]["zero"]
    assert z["note_present"] is True
    assert z["zero_state_wording"] is True
    assert z["no_zero_state_without_bundle"] is True
    assert z["no_material_rows_listed"] is True
    assert report["invariants"]["answer_note_zero_state_honest"] is True
    assert report["invariants"]["answer_note_absent_without_bundle"] is True


def test_fixture_bundle_note_counts_match_its_own_rows():
    report = _probe(BUNDLE)
    assert all(report["invariants"].values()), (
        report["failed_invariants"], report["states"]["real"]["failures"])
    real = report["states"]["real"]
    # Measured on this fixture: 1 evidenced counter, 0 discoveries, 2
    # surface-only rows; the note must report exactly those numbers.
    assert real["n_counters"] == 1
    assert real["n_evidenced"] == 1
    assert real["n_discoveries"] == 0
    assert real["n_surfaces"] == 2
    assert real["counts_disclosed"] is True
    assert real["failures"] == []
    assert "bge_BGE_121_III_260" in real["listed_ids"]
    assert real["bundle_rows_identical"] is True
    assert real["geometry_identical"] is True


@pytest.mark.parametrize("rel", FAMILY)
def test_offline_slice_family_note_states_are_honest(rel):
    path = SLICE_DIR / rel
    if not path.is_file():
        pytest.skip(f"offline slice fixture absent: {rel}")
    report = _probe(path)
    assert all(report["invariants"].values()), (
        rel, report["failed_invariants"], report["states"]["real"]["failures"])
    real = report["states"]["real"]
    assert real["failures"] == []
    assert real["counts_disclosed"] is True
    # An unevidenced counter row must never read as qualified.
    if real["n_unevidenced"]:
        assert real["n_evidenced"] < real["n_counters"]


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    fresh = _probe(BUNDLE)
    assert record["probe"] == fresh["probe"] == "answer_counter_note_probe/1"
    assert record["invariants"] == fresh["invariants"]
    assert record["states"] == fresh["states"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["n_clusters"] == fresh["n_clusters"]
    assert record["failed_invariants"] == fresh["failed_invariants"] == []


def _mutant(tmp_path: Path, old: str, new: str, name: str) -> Path:
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(old) == 1, f"expected one mutation anchor for {name}: {html.count(old)}"
    path = tmp_path / name
    path.write_text(html.replace(old, new, 1), encoding="utf-8")
    return path


def test_discrimination_control_suppressed_note_is_detected(tmp_path):
    mutant = _mutant(tmp_path, NOTE_APPEND, NOTE_SUPPRESSED, "no_note_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    inv = broken["invariants"]
    assert inv["answer_note_present"] is False
    assert inv["answer_note_zero_state_honest"] is False
    assert broken["states"]["synthetic"]["note_present"] is False


def test_discrimination_control_discovery_mislabelled_qualified_is_detected(tmp_path):
    mutant = _mutant(tmp_path, DISCOVERY_STATE, DISCOVERY_MISLABEL,
                     "discovery_qualified_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["answer_note_states_honest"] is False
    s = broken["states"]["synthetic"]
    assert s["discovery_never_qualified"] is False


def test_discrimination_control_silent_zero_state_is_detected(tmp_path):
    mutant = _mutant(tmp_path, ZERO_STATE, ZERO_NEUTERED, "quiet_zero_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["answer_note_zero_state_honest"] is False
    assert broken["states"]["zero"]["zero_state_wording"] is False


def test_discrimination_control_misreported_evidence_count_is_detected(tmp_path):
    mutant = _mutant(tmp_path, EVIDENCED_COUNT, EVIDENCED_COUNT_WRONG,
                     "wrong_count_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["answer_note_counts_match_bundle"] is False
    assert broken["states"]["synthetic"]["header_has_counter_count"] is False


def test_shipped_page_contract_covers_the_answer_note_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    match = re.search(r"PASS (\d+) assertions", proc.stdout)
    # 99 baseline on this fixture + the 9 section-14 checks = 108 measured.
    assert match and int(match.group(1)) >= 108, proc.stdout
    assert "the answer panel carries the counter-authority note" in proc.stdout
    assert "the note reports the bundle's own counter count" in proc.stdout
    assert "a discovery in the note is stated as an unqualified discovery, never as a counter" in proc.stdout
    assert "an evidenced counter in the note is stated as qualified and evidenced" in proc.stdout
    assert "each note row is one click into the decision panel" in proc.stdout
    assert "the answer note never mutates bundle rows or geometry" in proc.stdout
