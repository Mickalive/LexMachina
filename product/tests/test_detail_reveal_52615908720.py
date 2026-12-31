"""List→map reveal audit on the decision detail panel (run 52615908720).

QUERY_MAP_MVP §§7-8 require the answer, the counter-authority search and the
clickable map to be one audit layer.  Answer citations, counter-authority cards,
adversarial discoveries, cluster members and relation hops all open
``showDetail(id)``.  Before this delta, an active map filter or cluster focus
could hide/dim that decision while its detail card still opened: the jurist
could read the authority but could not see where it sat in the jurisprudence.

Shipped delta (``product/static/query.html``):

* ``filterValues()`` / ``matchesFilters()`` extract ONE shared filter predicate
  used by both ``filtered()`` and the hiding audit, so "is this decision
  visible?" cannot drift from "is it painted?";
* ``blockingControls()`` attributes each exclusion to the specific toolbar
  control that causes it (testing controls independently against neutral
  others), and ``hiddenReasons()`` adds cluster focus dimming;
* ``detailMapNotice(d)`` discloses the hiding controls, the visible/total
  painted count and a one-click ``revealOnMap(id)`` link;
* ``revealOnMap(id)`` resets ONLY the controls excluding that decision (never
  unrelated filters), clears a blocking cluster focus and rebuilds the detail
  card against the new visible map with the selection ring intact.

These tests execute the REAL shipped page through
``product/detail_reveal_probe.js`` (dom_shim), on the synthetic bundle, the
shipped fixture bundle and a committed artifact, with three discrimination
controls proving the probe catches a removed implementation.  Display-only
delta: no retrieval, legal-usefulness, frozen-bar or serve claim.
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
PROBE = PRODUCT / "detail_reveal_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "detail_reveal" / "CYCLE_52615908720.json"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/detail_reveal_probe.js unavailable",
)

# Exact shipped-page tokens the discrimination controls mutate.
NOTICE_WIRING = "    detailMapNotice(d);"
NOTICE_DETACHED = "    void 0;"
TARGETED_RESET = "    const c=FILTER_CONTROLS.find(x=>x.id===cid);"
BROAD_RESET = '    const c=FILTER_CONTROLS.find(x=>x.id==="filter");'
SHARED_Q_FILTER = "  if(v.q&&!bodyText(d).includes(v.q))return false;"
DISABLED_Q_FILTER = "  if(false&&v.q&&!bodyText(d).includes(v.q))return false;"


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


def test_synthetic_bundle_all_reveal_invariants_hold():
    report = _probe()
    assert report["schema"] == "product-detail-reveal-probe/1"
    assert report["n_decisions"] == 4
    assert all(report["invariants"].values()), report["invariants"]
    assert report["states"]["baseline"]["ring"] is True
    assert report["states"]["filter_hidden"]["target_visible"] is False
    assert report["states"]["filter_hidden"]["reveal_link"] is True


def test_real_fixture_bundle_reveals_hidden_and_cluster_dimmed_rows():
    report = _probe(BUNDLE)
    inv = report["invariants"]
    assert all(inv.values()), inv
    assert report["n_decisions"] == 105
    assert report["states"]["filter_hidden"]["pts"] == 1
    assert report["states"]["filter_hidden"]["target_visible"] is False
    assert report["states"]["reveal"]["pts"] == 105
    assert report["states"]["reveal"]["notice"] is False
    assert report["states"]["focus_dim"]["dimmed"] is True
    assert report["states"]["focus_reveal"]["focus"] is None


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    fresh = _probe(BUNDLE)
    assert record["schema"] == fresh["schema"] == "product-detail-reveal-probe/1"
    assert record["invariants"] == fresh["invariants"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["target"] == fresh["target"]
    assert record["states"] == fresh["states"]


def test_discrimination_control_without_notice_wiring_is_detected(tmp_path):
    """Dropping detailMapNotice from showDetail leaves hidden rows undisclosed."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(NOTICE_WIRING) == 1, "notice wiring is not the expected one"
    mutant_path = tmp_path / "no_notice_query.html"
    mutant_path.write_text(html.replace(NOTICE_WIRING, NOTICE_DETACHED, 1), encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["invariants"]["filter_hidden_row_discloses_notice"] is False
    assert broken["invariants"]["focus_dim_discloses_notice"] is False
    assert broken["invariants"]["geometry_identical"] is True


def test_discrimination_control_with_broad_filter_reset_is_detected(tmp_path):
    """Resetting every filter instead of only the blocking ones loses the audit."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(TARGETED_RESET) == 1, "targeted reset is not the expected one"
    mutant_path = tmp_path / "broad_reset_query.html"
    mutant_path.write_text(html.replace(TARGETED_RESET, BROAD_RESET, 1), encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["invariants"]["targeted_reveal_restores_point"] is False
    assert broken["invariants"]["reveal_restores_point_with_selection"] is True


def test_discrimination_control_without_shared_filter_predicate_is_detected(tmp_path):
    """If the shared predicate stops applying the text filter, hiding is missed."""
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(SHARED_Q_FILTER) == 1, "shared filter predicate is not the expected one"
    mutant_path = tmp_path / "no_q_filter_query.html"
    mutant_path.write_text(html.replace(SHARED_Q_FILTER, DISABLED_Q_FILTER, 1), encoding="utf-8")

    broken = _probe(BUNDLE, mutant_path, expect_ok=False)
    assert broken["invariants"]["filter_hidden_row_discloses_notice"] is False
    assert broken["invariants"]["focus_dim_discloses_notice"] is True


def test_shipped_page_contract_covers_the_reveal_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # The page contract legitimately grows with later FAST-MVP legs (it was 93
    # when this leg shipped); require at least that floor and the reveal labels.
    match = re.search(r"PASS (\d+) assertions", proc.stdout)
    assert match and int(match.group(1)) >= 93, proc.stdout
    assert "a hidden decision opened from a list discloses why it is off the map" in proc.stdout
    assert "revealOnMap repaints the hidden decision with its selection ring" in proc.stdout
    assert "revealOnMap resets only the controls excluding the decision" in proc.stdout
    assert "a cluster-dimmed decision is disclosed and revealed" in proc.stdout
