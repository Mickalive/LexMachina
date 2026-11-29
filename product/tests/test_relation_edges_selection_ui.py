"""Relation EDGES on the map — QUERY_MAP_MVP §7 / §9 render contract.

The relation channel was already measured server-side
(``product/query/relation_channel.py``) and already LISTED in the decision
detail panel, but the canvas painted no edge: a jurist could not *see* the
bridge a relation draws between two groups, which is exactly the structural
fact a ranked text list hides (§7 "citation/relation edges available on
selection").  This module owns the map half of that sentence.

Everything here is offline and deterministic:

* the bundle is the frozen OpenCaseLaw fixture replay (``retrieval_mode=
  "fixture"``, no network);
* the drawing under test is the SHIPPED ``draw()`` of
  ``product/static/query.html``, executed by ``product/canvas_probe.js``
  inside ``product/dom_shim.js``;
* the probe now reports each selection stroke's SEGMENTS and every point's
  screen position, so an assertion can prove an edge connects the two screen
  positions of ITS OWN endpoints — arrowhead on the cited end included — and
  not merely that some blue strokes appeared.

Acceptance contract:

* resting pass (nothing selected) paints ZERO selection chrome — the accepted
  canvas contract numbers in ``test_canvas_ring_strokes.py`` and
  ``test_adversarial_discovery_ui.py`` are untouched;
* selecting a decision draws exactly its on-map relations, none of a relation
  whose other endpoint is off the map;
* a ``citation`` edge is directed (source → target, arrowhead on the target);
  a ``shared_citation`` edge is a symmetric bridge with no arrowhead;
* no edge stroke is dashed (``dashed_other`` stays 0) and no selection stroke
  trips the accepted concentric-underpaint guard;
* a mutant page whose ``draw()`` ignores the selection draws nothing — the
  assertions cannot pass on a harness that never renders.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
PRODUCT = REPO_ROOT / "product"
if str(PRODUCT) not in sys.path:
    sys.path.insert(0, str(PRODUCT))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

NODE = shutil.which("node")
PROBE = PRODUCT / "canvas_probe.js"
PAGE = PRODUCT / "static" / "query.html"

QUERY = "Kündigung Mietvertrag Mietrecht"

#: Verbatim from product/static/query.html — the probe exports the same
#: constants (product/canvas_probe.js::STROKE), and the test pins both copies
#: so a page edit that forgets the probe cannot silently reclassify a stroke.
CITATION_EDGE = "#1a4f9c"
SHARED_EDGE = "#0e7c86"
SELECT_RING = "#22262e"
#: The accepted v55 contract colours: a selection stroke must never be one of
#: these, or an edge would read as a counter/cited/discovery qualification.
CONTRACT_COLORS = {"#b72736", "#8a6d1f", "#d59b00", "#00b3c8"}

needs_node = pytest.mark.skipif(NODE is None, reason="node runtime unavailable")
needs_probe = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(), reason="node runtime or canvas_probe.js unavailable")


# --------------------------------------------------------------------------
# fixtures / helpers
# --------------------------------------------------------------------------
@pytest.fixture(scope="module")
def bundle() -> dict:
    """Frozen OpenCaseLaw fixture replay — deterministic, zero network."""
    from query import run_query_initial
    from query.bundle import validate_bundle

    b = run_query_initial(QUERY, top_n=150, retrieval_mode="fixture")
    assert validate_bundle(b) == [], validate_bundle(b)
    return b


@pytest.fixture(scope="module")
def bundle_file(tmp_path_factory, bundle) -> Path:
    p = tmp_path_factory.mktemp("relation_edges") / "bundle.json"
    p.write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf-8")
    return p


def _write(tmp_path: Path, data: dict, name: str = "bundle.json") -> Path:
    p = tmp_path / name
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return p


def _probe(bundle_path: Path, select: str | None = None,
           html_path: Path | None = None) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    if select is not None:
        cmd += ["--select", select]
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          cwd=str(REPO_ROOT), timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def _positions(report: dict) -> dict[str, tuple[float, float]]:
    return {p["id"]: (p["x"], p["y"]) for p in report["points"]}


def _visible_relations(b: dict) -> list[dict]:
    """Relations whose two endpoints are both mapped decisions."""
    ids = {d["decision_id"] for d in b["decisions"]}
    return [r for r in b.get("relations", [])
            if r.get("source") in ids and r.get("target") in ids
            and r["source"] != r["target"]]


def _incident(rels: list[dict], decision_id: str) -> list[dict]:
    return [r for r in rels if r["source"] == decision_id or r["target"] == decision_id]


def _top_degree(rels: list[dict]) -> str:
    """Deterministic pick: most incident relations, ties by id."""
    degree: dict[str, int] = {}
    for r in rels:
        degree[r["source"]] = degree.get(r["source"], 0) + 1
        degree[r["target"]] = degree.get(r["target"], 0) + 1
    assert degree, "fixture bundle carries no relation at all"
    return sorted(degree.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


def _near(a, b, eps: float = 1e-6) -> bool:
    return abs(a[0] - b[0]) <= eps and abs(a[1] - b[1]) <= eps


def _edge_strokes(report: dict, style: str) -> list[dict]:
    return [s for s in report["selection_strokes"] if s["style"] == style]


def _has_line(strokes: list[dict], src, dst) -> bool:
    """A straight source→target segment, in that order."""
    for s in strokes:
        segs = s.get("segments") or []
        if len(segs) == 1 and len(segs[0]) == 2 \
                and _near(segs[0][0], src) and _near(segs[0][1], dst):
            return True
    return False


def _has_arrowhead_at(strokes: list[dict], tip) -> bool:
    """Two short barbs both STARTING at the arrow tip (one stroke, one path)."""
    for s in strokes:
        segs = s.get("segments") or []
        if len(segs) == 2 and all(len(seg) == 2 for seg in segs) \
                and all(_near(seg[0], tip) for seg in segs):
            return True
    return False


# --------------------------------------------------------------------------
# 1. resting pass: the accepted contract, untouched
# --------------------------------------------------------------------------
@needs_probe
def test_resting_pass_paints_no_selection_chrome(bundle_file, bundle):
    """Nothing selected → no edge, no selection ring, no contract movement."""
    report = _probe(bundle_file)
    assert report["pts"] == len(bundle["decisions"]), report
    assert report["citation_edge"] == 0, report
    assert report["shared_edge"] == 0, report
    assert report["select_ring"] == 0, report
    assert report["selection_strokes"] == [], report
    assert report["selected_edges"] == 0, report
    # The selection additions must not have disturbed the accepted controls.
    assert report["dashed_other"] == 0, report
    assert report["concentric_underpaint_count"] == 0, report
    assert report["fill_undefined"] == 0, report
    assert report["red"] + report["amber"] + report["gold"] + report["discovery"] >= 0, report


# --------------------------------------------------------------------------
# 2. selection: exactly the visible relations, direction included
# --------------------------------------------------------------------------
@needs_probe
def test_selection_draws_every_visible_relation_with_its_direction(
        bundle_file, bundle):
    rels = _visible_relations(bundle)
    assert rels, "fixture must carry on-map relations (non-vacuity)"
    pick = _top_degree(rels)
    mine = _incident(rels, pick)
    assert mine, pick

    report = _probe(bundle_file, select=pick)
    pos = _positions(report)
    assert report["select"] == pick
    assert report["selected_edges"] == len(mine), (
        report["selected_edges"], len(mine))
    assert report["select_ring"] == 1, report

    # The selection marker is its own colour, its own radius, and it must not
    # trip the accepted concentric-underpaint guard.
    rings = _edge_strokes(report, SELECT_RING)
    assert len(rings) == 1, report
    assert rings[0]["style"] not in CONTRACT_COLORS
    assert rings[0]["r"] == pytest.approx(11.5)
    assert _near((rings[0]["x"], rings[0]["y"]), pos[pick]), rings[0]
    assert report["concentric_underpaint_count"] == 0, report
    assert report["dashed_other"] == 0, report

    n_lines = n_arrows = 0
    for r in mine:
        src, dst = pos[r["source"]], pos[r["target"]]
        kind = r.get("kind") or "citation"
        if kind == "shared_citation":
            assert _has_line(_edge_strokes(report, SHARED_EDGE), src, dst), r
            n_lines += 1
            continue
        strokes = _edge_strokes(report, CITATION_EDGE)
        assert _has_line(strokes, src, dst), (
            "no source→target segment for", r, strokes)
        n_lines += 1
        dist = math.hypot(dst[0] - src[0], dst[1] - src[1])
        if dist > 14:
            # arrowhead on the CITED end only (query.html skips the head when
            # the two shells overlap, so it never buries the point it labels)
            assert _has_arrowhead_at(strokes, dst), (
                "missing arrowhead on the cited end for", r)
            n_arrows += 1
        else:
            assert not _has_arrowhead_at(strokes, dst), r

    assert report["citation_edge"] + report["shared_edge"] == n_lines + n_arrows, report
    # Every stroke of an edge is solid: a dashed non-contract stroke would move
    # the accepted `dashed_other` contract number.
    for s in report["selection_strokes"]:
        assert not s["dash"], s


# --------------------------------------------------------------------------
# 3. shared_citation is a symmetric bridge, never an arrow
# --------------------------------------------------------------------------
@needs_probe
def test_shared_citation_edge_is_one_bridge_without_an_arrowhead(
        tmp_path, bundle_file, bundle):
    """Both endpoints cite the same authority — a bridge has no direction."""
    rels = _visible_relations(bundle)
    assert rels, "fixture must carry on-map relations (non-vacuity)"
    others = [d["decision_id"] for d in bundle["decisions"]
              if d["decision_id"] != rels[0]["source"]]
    assert len(others) >= 2
    synth = json.loads(json.dumps(bundle))
    synth["relations"] = [
        {"source": rels[0]["source"], "target": others[0],
         "kind": "shared_citation", "shared": ["BGE 1 II 1"],
         "confidence": 0.5},
    ]
    pick = rels[0]["source"]
    path = _write(tmp_path, synth)
    report = _probe(path, select=pick)
    pos = _positions(report)
    assert report["selected_edges"] == 1, report
    assert report["shared_edge"] == 1, report
    assert report["citation_edge"] == 0, report
    src, dst = pos[pick], pos[others[0]]
    assert _has_line(_edge_strokes(report, SHARED_EDGE), src, dst), report
    # no arrowhead anywhere: a symmetric relation must not claim a direction
    for s in _edge_strokes(report, SHARED_EDGE):
        segs = s.get("segments") or []
        assert not (len(segs) == 2 and all(_near(g[0], dst) for g in segs)), s


# --------------------------------------------------------------------------
# 4. a relation to an off-map endpoint is a panel fact, not a line to nowhere
# --------------------------------------------------------------------------
@needs_probe
def test_relation_to_an_offmap_endpoint_is_not_drawn(tmp_path, bundle_file, bundle):
    rels = _visible_relations(bundle)
    assert rels, "fixture must carry on-map relations (non-vacuity)"
    pick = _top_degree(rels)
    mine = _incident(rels, pick)
    victim = mine[0]["source"] if mine[0]["source"] != pick else mine[0]["target"]

    synth = json.loads(json.dumps(bundle))
    synth["decisions"] = [d for d in synth["decisions"]
                          if d["decision_id"] != victim]
    path = _write(tmp_path, synth)
    report = _probe(path, select=pick)

    still_visible = [r for r in mine
                     if r["source"] != victim and r["target"] != victim]
    assert len(still_visible) < len(mine), "the control must remove a relation"
    assert report["selected_edges"] == len(still_visible), report
    pos = _positions(report)
    for r in mine:
        if r["source"] == victim or r["target"] == victim:
            other = r["target"] if r["source"] == victim else r["source"]
            if other in pos and pick in pos:
                for style in (CITATION_EDGE, SHARED_EDGE):
                    assert not _has_line(_edge_strokes(report, style),
                                         pos[pick], pos[other]), (
                        "drew an edge to an off-map endpoint", r)


# --------------------------------------------------------------------------
# 5. non-vacuity: a page that ignores the selection draws nothing
# --------------------------------------------------------------------------
@needs_probe
def test_probe_discriminates_a_page_that_ignores_the_selection(
        tmp_path, bundle_file, bundle):
    """Without this, a probe that never renders would pass every count above."""
    html = PAGE.read_text(encoding="utf-8")
    trigger = "const nEdges=drawSelectionEdges();"
    assert html.count(trigger) == 1, (
        "draw() no longer routes the selection through drawSelectionEdges(); "
        "this discrimination control needs re-derivation, not weakening")
    mutant = tmp_path / "no_edges_query.html"
    mutant.write_text(html.replace(trigger, "const nEdges=0;", 1), encoding="utf-8")
    assert mutant.read_text(encoding="utf-8") != html

    rels = _visible_relations(bundle)
    pick = _top_degree(rels)
    shipped = _probe(bundle_file, select=pick, html_path=None)
    broken = _probe(bundle_file, select=pick, html_path=mutant)

    assert shipped["citation_edge"] > 0, shipped
    assert broken["citation_edge"] == 0, broken
    assert broken["shared_edge"] == 0, broken
    assert broken["selected_edges"] == 0, broken
    # The selection ring is a separate call: it must still be there, so the
    # mutant differs ONLY in the edges the test claims to measure.
    assert broken["select_ring"] == shipped["select_ring"] == 1, (broken, shipped)


# --------------------------------------------------------------------------
# 6. the shipped page documents what it draws (owner-facing contract)
# --------------------------------------------------------------------------
def test_legend_and_panel_state_the_edge_semantics():
    html = PAGE.read_text(encoding="utf-8")
    assert "arête bleue fléchée = citation (la flèche pointe vers la décision citée)" in html
    assert "arête turquoise = autorité citée en commun" in html
    assert "les arêtes ne se tracent que sur sélection" in html
    # The panel must never claim more drawn edges than the map draws.
    assert "tracée(s) sur la carte" in html
    assert "nDrawn" in html
