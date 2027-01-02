"""Adversarial-pass state disclosure leg (run 53226868951, FAST-MVP).

The overview requires the independent counter-authority pass to be honest about
whether it actually ran.  Every enriched ``query_result_bundle`` already
publishes ``provenance.adversarial_retrieval`` (``adversarial_status``,
``attempted``, ``degraded``, ``degradation_code``, ``mode``, ``probes``,
``failures``, ``request_summary.network_calls``, ``n_candidates``,
``n_new_rows``, ``n_counter_rows``, ``pool_never_seen_rate``).  Before this delta
the shipped sidebar rendered one static sentence for an empty panel ("La passe
contradictoire n'a trouvé aucune autorité nouvelle à ce stade.") no matter
whether the pass had been skipped (vacuous answer vocabulary), degraded (the
generative writer aborted / the independent route failed), partially failed, run
off-line (a fixture/cache pass with zero network requests), or genuinely
measured live.  An off-line or degraded pass read as "found nothing", which
misstates a measurement gap as the absence of contrary authority.

Shipped delta (``product/static/query.html``):
* ``adversarialPassState()`` classifies the published provenance into
  unknown / degraded / skipped / partial_failure / offline / measured;
* ``#adversarialPassState`` card above the discovery list states that class
  with its own numbers (mode, network calls, probes, candidates, new rows,
  counter rows, never-seen rate, failure summary) and always says an empty list
  does not prove no contrary authority exists;
* the empty-panel copy distinguishes "measured, found nothing" from "not
  measured here";
* discovered rows are still listed above the state card; nothing is hidden.

Raw bundle rows, provenance, answer bytes and geometry are never mutated.  Tests
execute the REAL shipped page through ``product/adversarial_pass_state_probe.js``
(dom_shim) on synthetic states, the fixture bundle, the offline slice family and
the live gate-packet bundle that actually ran the pass, plus discrimination
controls.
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
PROBE = PRODUCT / "adversarial_pass_state_probe.js"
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
GATE_BUNDLE = (
    ROOT / "results" / "product" / "gate_packet" / "38839347028" / "questions"
    / "de-kapitalverletzung.bundle.json"
)
ARTIFACT = (
    ROOT / "results" / "product" / "adversarial_pass_state"
    / "CYCLE_53226868951.json"
)

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/adversarial_pass_state_probe.js unavailable",
)

# Exact shipped-page tokens the discrimination controls mutate.
NOTE_CALL = "document.getElementById(\"adversarialList\").innerHTML=adversarialPassNote()"
NOTE_REMOVED = "document.getElementById(\"adversarialList\").innerHTML=\"\""
TAIL = (
    "const tail=\" — l’absence de ligne ou une liste vide ne prouve pas "
    "l’absence d’autorité contraire.\";"
)
TAIL_EMPTY = "const tail=\"\";"
DEGRADED_BRANCH = 'if(degraded)state="degraded";'
DEGRADED_OFF = 'if(false)state="degraded";'
OFFLINE_BRANCH = 'else if(mode==="offline"&&(nProbes===0||network===0))state="offline";'
OFFLINE_OFF = 'else if(false)state="offline";'
FAILURE_DETAIL = "+(st.failure_summary?' (ex. '+esc(st.failure_summary)+')':\"\")"
FAILURE_DETAIL_OFF = '""'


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


def test_synthetic_states_all_hold():
    report = _probe()
    assert report["probe"] == "adversarial_pass_state_probe/1"
    assert report["failed_invariants"] == []
    assert all(report["invariants"].values()), report["invariants"]
    synth = report["states"]["synthetic"]
    assert synth["unknown"]["expected_state_matched"] is True
    assert synth["offline"]["expected_state_matched"] is True
    assert synth["degraded_writer_abort"]["expected_state_matched"] is True
    assert synth["skipped"]["expected_state_matched"] is True
    assert synth["partial_failure"]["expected_state_matched"] is True
    assert synth["measured_live"]["expected_state_matched"] is True
    assert synth["measured_live_zero"]["expected_state_matched"] is True


def test_fixture_bundle_offline_pass_is_not_reported_as_measured():
    report = _probe(BUNDLE)
    assert all(report["invariants"].values()), report["failed_invariants"]
    real = report["states"]["real"]
    assert real["expected_state"] == "offline"
    assert real["reported_state"] == "offline"
    assert real["tail_present"] is True
    assert real["old_unqualified_claim_absent"] is True
    assert real["n_discovered"] == 0
    assert real["empty_state_named"] is True
    assert real["bundle_rows_identical"] is True
    assert real["bundle_provenance_identical"] is True
    assert real["geometry_identical"] is True


@pytest.mark.parametrize("rel", FAMILY)
def test_offline_slice_family_adversarial_state_is_honest(rel):
    path = SLICE_DIR / rel
    if not path.is_file():
        pytest.skip(f"offline slice fixture absent: {rel}")
    report = _probe(path)
    assert all(report["invariants"].values()), (
        rel, report["failed_invariants"], report["states"]["real"])
    real = report["states"]["real"]
    assert real["state_card_present"] is True
    assert real["state_matches_provenance"] is True
    assert real["tail_present"] is True
    assert real["old_unqualified_claim_absent"] is True
    assert real["bundle_provenance_identical"] is True
    assert real["geometry_identical"] is True


def test_live_gate_packet_pass_is_reported_and_discoveries_named():
    if not GATE_BUNDLE.is_file():
        pytest.skip("gate packet bundle absent")
    report = _probe(GATE_BUNDLE)
    assert all(report["invariants"].values()), (
        report["failed_invariants"], report["states"]["real"])
    real = report["states"]["real"]
    assert real["expected_state"] == "measured"
    assert real["reported_state"] == "measured"
    assert real["n_discovered"] >= 1
    assert real["discovered_named"] is True
    assert real["tail_present"] is True
    assert real["bundle_rows_identical"] is True


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    fresh = _probe(BUNDLE)
    assert record["probe"] == fresh["probe"] == "adversarial_pass_state_probe/1"
    assert record["invariants"] == fresh["invariants"]
    assert record["states"] == fresh["states"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["n_clusters"] == fresh["n_clusters"]
    assert record["failed_invariants"] == fresh["failed_invariants"] == []
    assert len(record["invariants"]) == 27


def test_page_contract_carries_the_adversarial_pass_state_assertion():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)], capture_output=True, text=True,
        cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "a bundle with no adversarial finding says so instead of inventing one" in proc.stdout
    match = re.search(r"PASS (\d+) assertions", proc.stdout)
    assert match and int(match.group(1)) >= 109, proc.stdout


def _mutant(tmp_path: Path, old: str, new: str, name: str) -> Path:
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(old) == 1, f"expected one mutation anchor for {name}"
    path = tmp_path / name
    path.write_text(html.replace(old, new, 1), encoding="utf-8")
    return path


def test_discrimination_control_state_card_removed_is_detected(tmp_path):
    mutant = _mutant(tmp_path, NOTE_CALL, NOTE_REMOVED, "nostate_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["state_offline_disclosed"] is False
    assert broken["invariants"]["state_degraded_writer_abort_disclosed"] is False
    assert broken["states"]["synthetic"]["offline"]["state_card_present"] is False


def test_discrimination_control_tail_disclaimer_removed_is_detected(tmp_path):
    mutant = _mutant(tmp_path, TAIL, TAIL_EMPTY, "notail_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["state_measured_live_disclosed"] is False
    assert broken["invariants"]["state_unknown_disclosed"] is False


def test_discrimination_control_degraded_classification_removed_is_detected(tmp_path):
    mutant = _mutant(tmp_path, DEGRADED_BRANCH, DEGRADED_OFF, "nodegraded_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["state_degraded_writer_abort_disclosed"] is False
    assert broken["states"]["synthetic"]["degraded_writer_abort"]["state"] == "degraded"
    assert broken["states"]["synthetic"]["degraded_writer_abort"]["expected_state_matched"] is False


def test_discrimination_control_offline_classification_removed_is_detected(tmp_path):
    mutant = _mutant(tmp_path, OFFLINE_BRANCH, OFFLINE_OFF, "nooffline_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["state_offline_disclosed"] is False
    assert broken["states"]["synthetic"]["offline"]["expected_state_matched"] is False


def test_discrimination_control_failure_detail_removed_is_detected(tmp_path):
    mutant = _mutant(tmp_path, FAILURE_DETAIL, FAILURE_DETAIL_OFF, "nodetail_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["state_partial_failure_disclosed"] is False
    assert broken["states"]["synthetic"]["partial_failure"]["expected_tokens_present"] is False
