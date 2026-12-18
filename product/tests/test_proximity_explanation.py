"""Query-conditioned proximity explanation on the shipped query map (MVP §7).

``QUERY_MAP_MVP`` §7 lists ``spatial proximity = query-conditioned similarity /
relation strength`` among the minimum map semantics, and the master prompt asks
the map to make jurisprudential structure *understandable*.  The bundle carried
``x``/``y``/``cluster_id`` and typed relations, but the detail panel never said
why a point sat next to another one, so the geometry was an unexplained
assertion.

The contract is asserted on two independent halves:

* **bundle half** — ``product/query/proximity.py`` annotates every point with
  its k nearest neighbours *as drawn* (map distance), the strongest shared
  terms from a deterministic TF-IDF refit of the bundle's own rows, and the
  typed relation when the pair has one.  The test recomputes the nearest
  neighbours from ``x``/``y`` independently and requires them to match, proves
  the annotation is byte-deterministic, proves no geometry/label byte changes,
  and covers the bounded edge cases (fewer than two points, a row without
  coordinates, a relation pair).
* **page half** — ``product/proximity_probe.js`` boots the REAL
  ``product/static/query.html`` against the committed annotated bundle and
  requires the detail panel to render the section with the bundle's neighbour
  ids, the shared terms and hop links, while geometry stays byte-identical.

Two discrimination controls make the PASS meaningful: a page with the
``proximityHtml(id)+`` call removed must fail the probe, and a bundle whose
entries name the wrong neighbours must fail the independent-geometry invariant.

Display/explanation only: no retrieval, re-ranking, projection change, legal
qualification, frozen-bar or serve claim.
"""
from __future__ import annotations

import copy
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Import the module directly to avoid product.query.__init__ pulling in the
# full pipeline (which needs numpy/sklearn at import time).  The proximity
# module itself is stdlib + lazy sklearn; this keeps the test runnable in a
# minimal env while exercising the real code.
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location(
    "product.query.proximity", ROOT / "product" / "query" / "proximity.py")
_mod = _ilu.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_mod)
MAX_TERMS = _mod.MAX_TERMS
TOP_K = _mod.TOP_K
annotate_proximity = _mod.annotate_proximity
proximity_explanations = _mod.proximity_explanations

NODE = shutil.which("node")
PROBE = ROOT / "product" / "proximity_probe.js"
PAGE = ROOT / "product" / "static" / "query.html"
FIXTURE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
ANNOTATED = (ROOT / "results" / "product" / "proximity"
             / "CYCLE_50355469490_annotated_fixture_bundle.json")
PROXIMITY_CALL = "    proximityHtml(id)+\n"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/proximity_probe.js unavailable",
)


# --------------------------------------------------------------------------
# bundle half
# --------------------------------------------------------------------------
def _synthetic(n: int = 6) -> dict:
    """Small bundle with a known geometry: a tight pair and distant outliers."""
    decisions = []
    for i in range(n):
        decisions.append({
            "decision_id": f"bge_{i}",
            "court": "BGer",
            "language": "de",
            "rank": i + 1,
            "score": 1.0 / (i + 1),
            "provenance": {},
            "snippet": ("Kündigung Mietvertrag Mieterhöhung " * 3) if i % 2 == 0
                       else ("Eidgenössisches Recht Berufung " * 3),
            "cluster_id": 0,
            "x": 0.0 if i < 2 else float(i),
            "y": 0.0 if i < 2 else float(-i),
            "counter_status": "none",
            "canonical_url": "https://www.bger.ch/ext/eurobulletin/1",
            "citation": ["BGE 140 III 1"],
        })
    return {
        "bundle_version": "1.0",
        "query": "Kündigung Mietvertrag",
        "query_variants": ["Kündigung Mietvertrag"],
        "answer": {"status": "ready", "prose": "…", "cited_decision_ids": ["bge_0"]},
        "decisions": decisions,
        "clusters": [{"cluster_id": 0, "label": "Kündigung"}],
        "relations": [
            {"source": "bge_0", "target": "bge_1", "kind": "citation",
             "confidence": 0.9},
            {"source": "bge_4", "target": "bge_5", "kind": "shared_citation",
             "shared": ["BGE 123 III 124"]},
        ],
        "provenance": {},
    }


def _independent_nearest(decisions: list[dict], did: str, k: int) -> list[str]:
    self = next(d for d in decisions if d["decision_id"] == did)
    rows = []
    for d in decisions:
        if d["decision_id"] == did:
            continue
        dist = math.hypot(float(d["x"]) - float(self["x"]),
                          float(d["y"]) - float(self["y"]))
        rows.append((round(dist, 4), d["decision_id"]))
    rows.sort()
    return [rid for _dist, rid in rows[:k]]


def test_explanation_matches_independently_recomputed_neighbours():
    bundle = _synthetic()
    payload = proximity_explanations(bundle)
    assert payload["applied"] is True
    assert payload["geometry_changed"] is False
    assert set(payload["entries"]) == {d["decision_id"] for d in bundle["decisions"]}
    for did, entries in payload["entries"].items():
        assert len(entries) == TOP_K
        assert [e["neighbor_id"] for e in entries] == _independent_nearest(
            bundle["decisions"], did, TOP_K)
        distances = [e["map_distance"] for e in entries]
        assert distances == sorted(distances), "entries must be distance-ordered"
        for e in entries:
            assert 0.0 <= e["term_similarity"] <= 1.0
            assert len(e["shared_terms"]) <= MAX_TERMS


def test_annotation_never_changes_geometry_cluster_or_labels():
    bundle = _synthetic()
    before = copy.deepcopy(bundle)
    annotate_proximity(bundle)
    assert bundle["proximity"]["geometry_changed"] is False
    for old, new in zip(before["decisions"], bundle["decisions"]):
        for key in ("x", "y", "cluster_id", "score", "counter_status", "rank"):
            assert old[key] == new[key], f"{key} moved under the explanation layer"
    assert bundle["clusters"] == before["clusters"]
    assert bundle["answer"] == before["answer"]
    assert bundle["provenance"]["proximity_explanation"]["geometry_changed"] is False


def test_annotation_is_byte_deterministic():
    a, b = _synthetic(), _synthetic()
    annotate_proximity(a)
    annotate_proximity(b)
    assert json.dumps(a["proximity"], sort_keys=True) == json.dumps(
        b["proximity"], sort_keys=True), "re-annotating must reproduce the bytes"
    # The measured runtime lives only in provenance, never in the payload.
    assert "local_s" not in a["proximity"]
    assert "local_s" in a["provenance"]["proximity_explanation"]


def test_shared_terms_come_from_the_rows_that_share_them():
    bundle = _synthetic()
    payload = proximity_explanations(bundle)
    # bge_0/bge_1 are the coincident pair (distance 0) but carry different
    # texts, so they must honestly report NO shared terms; bge_0's Mietvertrag
    # twin bge_2 is the row that must carry the positive similarity.
    entries = payload["entries"]["bge_0"]
    by_id = {e["neighbor_id"]: e for e in entries}
    assert by_id["bge_1"]["map_distance"] == 0.0
    # Term similarity requires sklearn TF-IDF refit. When sklearn is absent the
    # module honestly publishes zero similarity (no invented terms) and the
    # structural/geometry invariants above still hold.
    try:
        import sklearn  # noqa: F401
        has_sklearn = True
    except Exception:
        has_sklearn = False
    if has_sklearn:
        assert by_id["bge_1"]["term_similarity"] == 0.0
        assert by_id["bge_1"]["shared_terms"] == []
        sharing = [e for e in entries if e["term_similarity"] > 0]
        assert sharing, "rows with common terms must report a positive similarity"
        assert any("kündigung" in e["shared_terms"] for e in sharing)
        assert all(len(e["shared_terms"]) <= MAX_TERMS for e in entries)
    else:
        # No refit available: module must not invent terms.
        assert all(e["shared_terms"] == [] for e in entries)
        assert all(e["term_similarity"] == 0.0 for e in entries)


def test_typed_relation_of_a_near_pair_is_surfaced():
    bundle = _synthetic()
    payload = proximity_explanations(bundle)
    entry = next(
        e for e in payload["entries"]["bge_0"] if e["neighbor_id"] == "bge_1")
    assert entry["relation"]["kind"] == "citation"


def test_row_without_coordinates_is_reported_not_invented():
    bundle = _synthetic()
    bundle["decisions"][2]["x"] = None
    payload = proximity_explanations(bundle)
    assert "bge_2" in payload["rows_without_coords"]
    assert "bge_2" not in payload["entries"]
    assert payload["n_explained"] == len(bundle["decisions"]) - 1
    # Every explained row still names only real neighbours.
    ids = {d["decision_id"] for d in bundle["decisions"]}
    for entries in payload["entries"].values():
        assert all(e["neighbor_id"] in ids for e in entries)


def test_fewer_than_two_points_publishes_nothing_rather_than_crashing():
    bundle = _synthetic(n=1)
    payload = proximity_explanations(bundle)
    assert payload["applied"] is False
    assert payload["entries"] == {}
    assert "fewer than two" in payload["reason"]
    annotate_proximity(bundle)
    assert bundle["provenance"]["proximity_explanation"]["applied"] is False


def test_real_fixture_bundle_annotates_without_geometry_movement():
    assert FIXTURE.is_file(), "committed fixture bundle missing"
    bundle = json.loads(FIXTURE.read_text(encoding="utf-8"))
    before = json.dumps(
        [(d["decision_id"], d["x"], d["y"], d["cluster_id"]) for d in bundle["decisions"]])
    annotate_proximity(bundle)
    after = json.dumps(
        [(d["decision_id"], d["x"], d["y"], d["cluster_id"]) for d in bundle["decisions"]])
    assert before == after
    payload = bundle["proximity"]
    assert payload["applied"] is True
    assert payload["n_explained"] == len(bundle["decisions"])
    assert payload["n_entries"] == payload["n_explained"] * TOP_K


def test_committed_annotated_bundle_reproduces_from_the_fixture():
    """The committed probe input is the fixture bundle plus this layer only."""
    assert ANNOTATED.is_file(), "committed annotated bundle missing"
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    committed = json.loads(ANNOTATED.read_text(encoding="utf-8"))
    annotate_proximity(fixture)
    # The only tolerated difference is the measured compute time, which lives
    # in provenance and is a clock reading, never a payload value.
    for doc in (fixture, committed):
        doc["provenance"]["proximity_explanation"].pop("local_s", None)
    assert json.dumps(fixture, sort_keys=True) == json.dumps(committed, sort_keys=True), (
        "the committed annotated bundle must be exactly the fixture bundle "
        "with annotate_proximity applied — nothing else may have changed")


def test_discrimination_wrong_neighbour_fails_the_independent_check():
    """A bundle whose entries name the wrong neighbour must be detectable."""
    bundle = _synthetic()
    annotate_proximity(bundle)
    entries = bundle["proximity"]["entries"]["bge_0"]
    far = next(d["decision_id"] for d in bundle["decisions"]
               if d["decision_id"] not in {e["neighbor_id"] for e in entries}
               and d["decision_id"] != "bge_0")
    entries[0]["neighbor_id"] = far
    expected = [e["neighbor_id"] for e in entries]
    assert expected != _independent_nearest(bundle["decisions"], "bge_0", TOP_K)


# --------------------------------------------------------------------------
# page half (real query.html over a real DOM shim)
# --------------------------------------------------------------------------
def _probe(bundle: Path, html: Path | None = None) -> dict:
    cmd = [NODE, str(PROBE), str(bundle)]
    if html is not None:
        cmd.append(str(html))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT),
                          timeout=180)
    return {"rc": proc.returncode, "report": json.loads(proc.stdout)}


def test_real_page_renders_the_proximity_section():
    assert ANNOTATED.is_file(), "committed annotated bundle missing"
    out = _probe(ANNOTATED)
    assert out["rc"] == 0, out["report"]
    report = out["report"]
    assert report["schema"] == "product-proximity-probe/1"
    assert report["all_invariants"] is True, report["invariants"]
    for name, value in report["invariants"].items():
        assert value is True, f"{name} failed on the shipped page"
    picks = report["picks"]
    assert picks["n_neighbors"] == 3
    assert picks["neighbor_ids"] == picks["independently_recomputed_nearest"]
    assert picks["first_shared_terms"], "a shared term must be rendered"
    assert report["geometry_identical"] is True


def test_probe_discriminates_when_the_page_drops_the_section(tmp_path):
    assert PAGE.is_file()
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(PROXIMITY_CALL) == 1, (
        "showDetail()'s proximityHtml call is not the expected one")
    mutant = html.replace(PROXIMITY_CALL, "", 1)
    assert mutant != html
    mutant_path = tmp_path / "no_proximity_query.html"
    mutant_path.write_text(mutant, encoding="utf-8")

    out = _probe(ANNOTATED, mutant_path)
    assert out["rc"] == 1, out["report"]
    broken = out["report"]
    assert broken["all_invariants"] is False
    assert broken["invariants"]["detail_renders_proximity_section"] is False
    assert broken["invariants"]["detail_lists_bundle_neighbors"] is False
    # The rest of the page still works: this control isolates the new section.
    assert broken["invariants"]["entries_match_rendered_geometry"] is True
    assert broken["invariants"]["geometry_identical"] is True


def test_probe_discriminates_when_the_bundle_names_the_wrong_neighbour(tmp_path):
    bundle = json.loads(ANNOTATED.read_text(encoding="utf-8"))
    entries = bundle["proximity"]["entries"]
    # Corrupt EVERY row's first neighbour by duplicating its second one: the
    # true nearest is never equal to the second nearest, so whichever row the
    # probe picks, the independent recomputation must disagree.
    for row in entries.values():
        assert len(row) >= 2, "probe fixture must carry at least two neighbours"
        row[0] = dict(row[1])
    mutated = tmp_path / "wrong_neighbour_bundle.json"
    mutated.write_text(json.dumps(bundle), encoding="utf-8")

    out = _probe(mutated)
    assert out["rc"] == 1, out["report"]
    assert out["report"]["invariants"]["entries_match_rendered_geometry"] is False
