"""Counter-authority emphasis toggle on the query map (run 52675900870).

QUERY_MAP_MVP §9 requires a "toggle / emphasis for counter-authorities" and §7
requires counter-authorities to be visually discoverable.  The shipped page
already had a status filter that REMOVES every non-matching row; removing the
context is not the same as emphasising the marked rows inside their
jurisprudential neighbourhood.

Shipped delta (``product/static/query.html``):

* ``#counterEmphasis`` toolbar toggle (aria-pressed) wired through
  ``toggleCounterEmphasis()`` / ``setCounterEmphasis()``;
* ``emphasisTarget(d)`` = qualified counter row (isCounter), independent
  adversarial discovery (isAdversarial) or heuristic counter surface
  (hasSurface); ``emphasisDimmed(d)`` is true only for unmarked rows while the
  toggle is active, so marked rows keep full alpha and unmarked context is
  dimmed to 0.12 but NEVER removed;
* ``dimmedForMap(d)`` ORs cluster focus and emphasis dimming;
* the accepted list→map reveal audit extends to emphasis: opening a dimmed
  unmarked row discloses "emphase contre-autorités active" and
  ``revealOnMap(id)`` turns the emphasis off and repaints the selection ring;
* ``renderBundle`` resets the toggle (it is query-specific display state).

These tests execute the REAL shipped page through
``product/counter_emphasis_probe.js`` (dom_shim + recording 2D context) on the
synthetic bundle, the shipped fixture bundle and the committed artifact, with
four discrimination controls proving the probe catches a removed implementation
or a disconnected control.  Display-only delta: no retrieval, legal-usefulness,
frozen-bar or serve claim.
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
PROBE = PRODUCT / "counter_emphasis_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "counter_emphasis" / "CYCLE_52675900870.json"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/counter_emphasis_probe.js unavailable",
)

# Exact shipped-page tokens the discrimination controls mutate.
COMBINED_DIM = "function dimmedForMap(d){return focusDimmed(d)||emphasisDimmed(d)}"
COMBINED_DIM_MUTANT = "function dimmedForMap(d){return focusDimmed(d)}"
REVEAL_RESET = "  if(wasEmphasis)setCounterEmphasis(false);"
REVEAL_RESET_MUTANT = "  void 0;"
BUNDLE_RESET = "  COUNTER_EMPHASIS=false;PRE_EMPHASIS_STATUS=null;syncCounterEmphasis();"
BUNDLE_RESET_MUTANT = "  void 0;"
BUTTON_WIRING = "  if(_emphBtn)_emphBtn.addEventListener(\"click\",toggleCounterEmphasis);"
BUTTON_WIRING_MUTANT = "  if(_emphBtn)void 0;"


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


def _mutant(tmp_path: Path, name: str, old: str, new: str) -> Path:
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(old) == 1, f"mutation anchor is not unique: {name}"
    path = tmp_path / f"{name}_query.html"
    path.write_text(html.replace(old, new, 1), encoding="utf-8")
    return path


def test_synthetic_bundle_all_emphasis_invariants_hold():
    report = _probe()
    assert report["schema"] == "product-counter-emphasis-probe/1"
    assert report["n_decisions"] == 6
    assert report["n_marked"] == 4
    assert report["n_unmarked"] == 2
    assert all(report["invariants"].values()), report["invariants"]
    st = report["states"]
    assert st["baseline"]["pressed"] == "false"
    assert st["baseline"]["dimmed"] == []
    assert st["enabled"]["pressed"] == "true"
    assert all(a == 0.88 for a in st["enabled"]["marked_alphas"].values())
    assert all(a == 0.12 for a in st["enabled"]["unmarked_alphas"].values())
    assert st["revealed"]["emphasis"] is False
    assert st["revealed"]["ring"] is True


def test_real_fixture_bundle_dims_only_the_unmarked_context():
    report = _probe(BUNDLE)
    assert report["n_decisions"] == 105
    assert report["n_marked"] == 3
    assert report["n_unmarked"] == 102
    assert all(report["invariants"].values()), report["invariants"]
    st = report["states"]
    assert len(st["enabled"]["marked_alphas"]) == 3
    assert all(not abs(a - 0.12) < 1e-9 for a in st["enabled"]["marked_alphas"].values())
    assert all(abs(a - 0.12) < 1e-9 for a in st["enabled"]["unmarked_alphas"].values())
    assert st["focus_combined"]["unmarked_in_focus_alpha"] == 0.12
    assert st["focus_combined"]["marked_in_focus_alpha"] == 0.88


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    fresh = _probe(BUNDLE)
    assert record["schema"] == fresh["schema"] == "product-counter-emphasis-probe/1"
    assert record["invariants"] == fresh["invariants"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["n_marked"] == fresh["n_marked"]
    assert record["n_unmarked"] == fresh["n_unmarked"]
    assert record["states"] == fresh["states"]


def test_discrimination_control_without_combined_dim_is_detected(tmp_path):
    """Ignoring emphasisDimmed in draw() leaves unmarked rows undimmed."""
    mutant = _mutant(tmp_path, "no_emphasis_dim", COMBINED_DIM, COMBINED_DIM_MUTANT)
    broken = _probe(BUNDLE, mutant, expect_ok=False)
    assert broken["invariants"]["emphasis_dims_only_unmarked"] is False
    assert broken["invariants"]["baseline_no_emphasis_dim"] is True
    assert broken["invariants"]["geometry_identical"] is True


def test_discrimination_control_without_reveal_reset_is_detected(tmp_path):
    """revealOnMap must clear emphasis for a row the emphasis dimmed."""
    mutant = _mutant(tmp_path, "no_reveal_reset", REVEAL_RESET, REVEAL_RESET_MUTANT)
    broken = _probe(BUNDLE, mutant, expect_ok=False)
    assert broken["invariants"]["reveal_disables_emphasis_and_rings_selection"] is False
    assert broken["invariants"]["dimmed_row_discloses_emphasis"] is True


def test_discrimination_control_without_bundle_reset_is_detected(tmp_path):
    """Emphasis is query-specific display state and must reset per bundle."""
    mutant = _mutant(tmp_path, "no_bundle_reset", BUNDLE_RESET, BUNDLE_RESET_MUTANT)
    broken = _probe(BUNDLE, mutant, expect_ok=False)
    assert broken["invariants"]["new_bundle_resets_emphasis"] is False
    assert broken["invariants"]["button_toggles_pressed_state"] is True


def test_discrimination_control_with_disconnected_button_is_detected(tmp_path):
    """The toolbar button must be wired to the toggle, not inert decoration."""
    mutant = _mutant(tmp_path, "no_button_wiring", BUTTON_WIRING, BUTTON_WIRING_MUTANT)
    broken = _probe(BUNDLE, mutant, expect_ok=False)
    assert broken["invariants"]["button_toggles_pressed_state"] is False
    assert broken["invariants"]["baseline_no_emphasis_dim"] is True


def test_shipped_page_contract_covers_the_emphasis_leg():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS 100 assertions" in proc.stdout, proc.stdout
    assert "the toolbar exposes a counter-authority emphasis toggle" in proc.stdout
    assert "the emphasis toggle keeps every point on the map" in proc.stdout
    assert "emphasis dims exactly the unmarked context, not marked rows" in proc.stdout
    assert "the emphasis paint probe invariants hold on the shipped page" in proc.stdout
    assert "opening a dimmed row discloses the active emphasis" in proc.stdout
    assert "revealOnMap disables the emphasis for the revealed row" in proc.stdout
