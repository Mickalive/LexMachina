"""Query-map view control: zoom / pan / fit-as-reset (direction v68, FAST-MVP).

QUERY_MAP_MVP §9 requires "reset / fit view" on a map that holds 100-300
query-specific decisions.  Before this leg the shipped page had no view at all:
``VIEW`` was written by ``fit()`` and read by nothing, so overlapping points
could never be separated and "Ajuster" always reset an unchanging view.

The page now applies ONE display-only screen-space transform
(``applyView`` inside ``screenPos``): the wheel zooms about the cursor, a drag
pans, +/- and the toolbar buttons drive the same ``zoomAt()``, "Ajuster"
restores the exact identity view the map shipped with, and opening an authority
the view panned off-canvas brings it back into the canvas.  Points'
query-conditioned geometry (``p.x``/``p.y``), cluster ids, ranks and bundle
bytes are never touched.

These tests execute the REAL shipped page through ``product/map_view_probe.js``
(dom_shim + the page's own wheel/mousedown/mousemove/mouseup/click/keydown
wiring via ``dispatchEvent``), not a predicate copy.  Each discrimination
control removes one real implementation line and proves the probe fails without
it.  Display state only: no retrieval, legal-usefulness, frozen-bar or serve
claim.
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
PROBE = PRODUCT / "map_view_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ARTIFACT = ROOT / "results" / "product" / "map_view" / "CYCLE_53236763303.json"
SLICE_FAMILY = sorted((ROOT / "results" / "product" / "offline_slice").glob("40247189361-*/*.bundle.json"))

INVARIANTS = [
    "identity_default",
    "wheel_anchor_invariant",
    "drag_pan_translation",
    "drag_not_a_click",
    "zoomed_hit_test_opens_that_decision",
    "fit_resets_view",
    "zoom_button_clamps",
    "keyboard_zoom_and_reset",
    "detail_brings_point_on_screen",
    "bundle_bytes_unchanged",
]

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/map_view_probe.js unavailable",
)


def _run(args: list[str], *, expect_ok: bool) -> dict:
    proc = subprocess.run(args, capture_output=True, text=True, cwd=str(ROOT), timeout=300)
    if expect_ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        # A deliberately broken page must report non-green invariants (exit 1)
        # and still emit parseable JSON; it must never crash.
        assert proc.returncode == 1, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def _probe(bundle: Path, html: Path | None = None, *, expect_ok: bool = True) -> dict:
    cmd = [NODE, str(PROBE), str(bundle)]
    if html is not None:
        cmd.append(str(html))
    return _run(cmd, expect_ok=expect_ok)


def _synthetic(html: Path | None = None, *, expect_ok: bool = True) -> dict:
    cmd = [NODE, str(PROBE), "--synthetic"]
    if html is not None:
        cmd += ["--html", str(html)]
    return _run(cmd, expect_ok=expect_ok)


def _mutate(tmp_path: Path, needle: str, replacement: str, name: str) -> Path:
    """Copy the shipped page with exactly one implementation line changed."""
    src = PAGE.read_text(encoding="utf-8")
    assert src.count(needle) == 1, f"needle {needle!r} found {src.count(needle)}x in query.html"
    out = tmp_path / name
    out.write_text(src.replace(needle, replacement), encoding="utf-8")
    return out


def test_synthetic_probe_reports_every_invariant():
    report = _synthetic()
    assert report["all_invariants"] is True, report["failed_invariants"]
    assert sorted(report["invariants"]) == sorted(INVARIANTS)
    assert report["n_decisions"] == 14
    assert report["bundle_path"] == "synthetic"


def test_fixture_bundle_probe_is_green():
    assert BUNDLE.is_file(), BUNDLE
    report = _probe(BUNDLE)
    assert report["all_invariants"] is True, report["failed_invariants"]
    assert sorted(report["invariants"]) == sorted(INVARIANTS)
    assert report["n_decisions"] >= 100, "the map contract is 100-300 decisions"
    assert report["invariants"]["identity_default"] is True
    assert report["invariants"]["bundle_bytes_unchanged"] is True


@pytest.mark.parametrize("bundle", SLICE_FAMILY, ids=lambda p: p.parent.name)
def test_committed_offline_slice_family_is_green(bundle):
    report = _probe(bundle)
    assert report["all_invariants"] is True, report["failed_invariants"]
    assert report["invariants"]["bundle_bytes_unchanged"] is True


def test_invariant_set_is_pinned():
    """The probe may not silently drop an invariant it used to report."""
    report = _synthetic()
    assert set(report["invariants"]) == set(INVARIANTS)


def test_no_wheel_handler_means_no_zoom(tmp_path):
    page = _mutate(
        tmp_path,
        'cv.addEventListener("wheel",e=>{\n  e.preventDefault();\n  const r=cv.getBoundingClientRect();\n'
        "  zoomAt(e.clientX-r.left,e.clientY-r.top,e.deltaY<0?VIEW_ZOOM_STEP:1/VIEW_ZOOM_STEP);\n"
        "},{passive:false});",
        "/* wheel handler removed by discrimination control */",
        "no_wheel.html",
    )
    report = _synthetic(html=page, expect_ok=False)
    assert "wheel_anchor_invariant" in report["failed_invariants"]


def test_pan_that_never_writes_the_offset_fails(tmp_path):
    page = _mutate(
        tmp_path,
        "    if(Math.abs(dx)+Math.abs(dy)>4)DRAG_MOVED=true;\n    VIEW.ox+=dx;VIEW.oy+=dy;\n    draw();",
        "    if(Math.abs(dx)+Math.abs(dy)>4)DRAG_MOVED=true;\n    draw();",
        "no_pan.html",
    )
    report = _synthetic(html=page, expect_ok=False)
    assert "drag_pan_translation" in report["failed_invariants"]


def test_drag_that_also_selects_fails(tmp_path):
    page = _mutate(
        tmp_path,
        "  if(DRAG_MOVED){DRAG_MOVED=false;return}\n",
        "",
        "drag_selects.html",
    )
    report = _synthetic(html=page, expect_ok=False)
    assert "drag_not_a_click" in report["failed_invariants"]


def test_fit_that_does_not_reset_the_view_fails(tmp_path):
    page = _mutate(
        tmp_path,
        "  VIEW={scale:1,ox:0,oy:0};draw();\n  if(changed)status(",
        "  draw();\n  if(changed)status(",
        "fit_no_reset.html",
    )
    report = _synthetic(html=page, expect_ok=False)
    assert "fit_resets_view" in report["failed_invariants"]


def test_detail_without_onscreen_recovery_fails(tmp_path):
    page = _mutate(
        tmp_path,
        "  ensureOnScreen(id);\n",
        "",
        "no_onscreen.html",
    )
    report = _synthetic(html=page, expect_ok=False)
    assert "detail_brings_point_on_screen" in report["failed_invariants"]


def test_page_contract_passes_with_the_view_section():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)], capture_output=True, text=True, cwd=str(ROOT), timeout=300
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    match = re.search(r"PASS (\d+) assertions", proc.stdout)
    assert match, proc.stdout
    assert int(match.group(1)) >= 120, proc.stdout
    for label in (
        "toolbar exposes zoom in/out controls",
        "wheel zoom keeps the point under the cursor fixed",
        "dragging pans the map by exactly the drag delta",
        "the release of a drag does not select a decision",
        '"Ajuster" restores the identity view',
    ):
        assert "ok - " + label in proc.stdout, label


def test_committed_artifact_matches_a_fresh_probe_run():
    """The artifact of record must be reproducible by the shipped instrument."""
    assert ARTIFACT.is_file(), ARTIFACT
    recorded = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert recorded["all_invariants"] is True, recorded["failed_invariants"]
    assert sorted(recorded["invariants"]) == sorted(INVARIANTS)
    assert recorded["run_id"] == "53236763303"
    assert recorded["bundle_path"].endswith("CYCLE_fixture_bundle.json")
    fresh = _probe(ROOT / recorded["bundle_path"])
    assert fresh["invariants"] == recorded["invariants"]
    assert fresh["n_decisions"] == recorded["n_decisions"]
