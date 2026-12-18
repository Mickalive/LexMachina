"""The map discloses WHY a counter row is unevidenced, from the bundle's own provenance.

QUERY_MAP_MVP §6 / §9 require the counter-authority pass to publish "status +
uncertainty/evidence" and require the map to be an audit layer for the answer.
The bundle already carries the product's own reason for an unevidenced counter
row (``counter_evidence_unevidenced_reason`` / the selected=false
``counter_evidence_span.reason_code``) and, at bundle level, what the evidence
filter did (``provenance.counter_evidence_span``: candidates, selection,
abstentions, downgrades).  Before this cycle the shipped page printed only the
state — "non étayée · conservée" — so a jurist could see that the row carried
no evidence but not the reason the product itself records for it.

The contract is asserted through ``product/counter_evidence_reason_probe.js``
against the REAL page and a committed offline-slice bundle that carries both an
unevidenced reason row (``vd_gerichte_JL09.019144``, ``pivot_absent``) and three
verified counter rows:

* the counter panel renders the seam's own line with its real numbers;
* the reason code appears verbatim in the counter list and in the detail panel,
  with the page's own French gloss;
* verified counter rows are NOT blamed with a reason they do not carry;
* no counter card is dropped by the disclosure;
* a bundle without seam provenance renders no phantom line;
* bundle geometry is byte-identical (display state only).

A discrimination control rewrites the detail panel's ``<code data-reason>``
element so the reason is no longer rendered there, and the probe must fail.
Display-state only: no retrieval, classification, legal-usefulness, frozen-bar
or serve claim; the reason string is copied verbatim from the bundle.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
if str(ROOT) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(ROOT))

NODE = shutil.which("node")
PROBE = PRODUCT / "counter_evidence_reason_probe.js"
PAGE = PRODUCT / "static" / "query.html"
BUNDLE = (ROOT / "results" / "product" / "offline_slice"
          / "20261217T135951Z" / "rent-default.bundle.json")

#: The one element the detail panel must render the reason into.  Rewriting its
#: attribute leaves the page runnable but the reason invisible in the panel.
DETAIL_REASON_ELEMENT = '<code data-reason="'

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/counter_evidence_reason_probe.js unavailable",
)


def _run(bundle_path: Path, html_path: Path | None = None) -> subprocess.CompletedProcess:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)


def _report(bundle_path: Path = BUNDLE, html_path: Path | None = None) -> dict:
    proc = _run(bundle_path, html_path)
    data = json.loads(proc.stdout)
    return {"rc": proc.returncode, "report": data}


def test_pinned_bundle_carries_both_a_reason_row_and_verified_counter_rows():
    bundle = json.loads(BUNDLE.read_text(encoding="utf-8"))
    rows = bundle["decisions"]
    reason_rows = [r for r in rows if r.get("counter_evidence_unevidenced_reason")]
    verified = [r for r in rows if r.get("counter_status") not in (None, "none", "cited")
                and r.get("counter_evidence_verified") is True]
    assert reason_rows, "pinned bundle has no unevidenced counter row to disclose"
    assert verified, "pinned bundle has no verified counter row to contrast against"
    seam = (bundle.get("provenance") or {}).get("counter_evidence_span") or {}
    assert seam.get("applied") is True
    assert seam.get("n_selected") == 0 and seam.get("n_candidates") == 1


def test_real_page_discloses_counter_evidence_reason():
    out = _report()
    assert out["rc"] == 0, out["report"]
    report = out["report"]
    assert report["schema"] == "product-counter-evidence-reason-probe/1"
    assert report["all_invariants"] is True
    for name, value in report["invariants"].items():
        assert value is True, f"{name} failed on the shipped page"


def test_disclosed_numbers_are_recomputed_from_the_committed_bundle():
    report = _report()["report"]
    bundle = json.loads(BUNDLE.read_text(encoding="utf-8"))
    seam = (bundle.get("provenance") or {}).get("counter_evidence_span") or {}
    got = report["seam"]
    assert got["applied"] is seam.get("applied")
    assert got["n_candidates"] == seam.get("n_candidates")
    assert got["n_selected"] == seam.get("n_selected")
    assert got["abstained_ids"] == seam.get("abstained_ids", [])
    assert got["abstention_reasons"] == seam.get("abstention_reasons", {})

    reason_rows = [r for r in bundle["decisions"]
                   if r.get("counter_evidence_unevidenced_reason")]
    assert report["picks"]["n_reason_rows"] == len(reason_rows)
    assert report["picks"]["first_reason_code"] == reason_rows[0]["counter_evidence_unevidenced_reason"]
    # The gloss comes from the page's own table, so it must name the reason.
    assert report["picks"]["expected_gloss"]
    assert report["picks"]["first_reason_code"] in report["picks"]["expected_gloss"] or \
        "filtre de preuve" in report["picks"]["expected_gloss"]


def test_discrimination_control_unwired_detail_reason_fails_the_probe(tmp_path):
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(DETAIL_REASON_ELEMENT) == 1, (
        "detail-panel reason element is not the expected single occurrence")
    mutant = html.replace(DETAIL_REASON_ELEMENT, '<code data-x="', 1)
    assert mutant != html
    mutant_path = tmp_path / "unwired_reason_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    out = _report(html_path=mutant_path)
    assert out["rc"] == 1, out["report"]
    broken = out["report"]
    assert broken["all_invariants"] is False
    assert broken["invariants"]["reason_and_gloss_in_detail_panel"] is False
    # The list disclosure is independent and must still hold, so the mutant
    # fails on exactly the panel it broke.
    assert broken["invariants"]["reason_pill_in_counter_list"] is True
