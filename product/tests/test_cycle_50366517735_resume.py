"""Resume audit-ready check for product cycle 50366517735 (direction v68).

This is an operational-resume verification, not a new feature and not a frozen
bar measurement. It pins the landed v68 rejection/incumbent leg on committed
bundle bytes using stdlib + the product's own content predicates, without
importing the numpy/sklearn query pipeline (unavailable in this minimal env).

It proves, on committed fixed-path-family bundles:
- no verified row carries a frozen D1-D4 content defect;
- the four accepted falsifier rows (40105794124 population) are not verified
  with defective content on the freshest regenerated/fixed-path bundles;
- the known sound row bstger_SK.2023.49 remains verified and content-clean;
- the seam provenance marks content_filter applied on fixed-path bundles.

Claim ceiling: local byte-level verification of committed artifacts only.
No live OpenCaseLaw, no legal-usefulness, no frozen-bar, no serve claim.
"""
from __future__ import annotations

import glob
import importlib.util
import json
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load_ces():
    # Load counter_evidence_span without importing product.query.__init__ (numpy).
    pkg = types.ModuleType("product"); pkg.__path__ = [str(ROOT / "product")]
    qpkg = types.ModuleType("product.query"); qpkg.__path__ = [str(ROOT / "product" / "query")]
    sys.modules.setdefault("product", pkg)
    sys.modules.setdefault("product.query", qpkg)
    spec2 = importlib.util.spec_from_file_location(
        "product.query.counter_anchor", ROOT / "product/query/counter_anchor.py")
    ca = importlib.util.module_from_spec(spec2)
    sys.modules["product.query.counter_anchor"] = ca
    spec2.loader.exec_module(ca)
    spec = importlib.util.spec_from_file_location(
        "product.query.counter_evidence_span", ROOT / "product/query/counter_evidence_span.py")
    ces = importlib.util.module_from_spec(spec)
    sys.modules["product.query.counter_evidence_span"] = ces
    spec.loader.exec_module(ces)
    return ces


CES = _load_ces()
TARGETS = {
    "gr_gerichte_ERZ 2010 25",
    "bge_BGE-110-II-391", "bge_BGE_110_II_391",
    "ge_gerichte_CAPH_107_2004",
    "bge_BGE-121-III-260", "bge_BGE_121_III_260",
    "bstger_SK.2023.49",
}
def _norm(x): return str(x).replace("-", "_")
TN = {_norm(t) for t in TARGETS}


def _fixed_path_bundles():
    bundles = []
    patterns = [
        str(ROOT / "results/product/offline_slice/*/*.bundle.json"),
        str(ROOT / "results/product/server_slice/*/served.bundle.json"),
    ]
    for pat in patterns:
        for p in sorted(glob.glob(pat)):
            b = json.loads(Path(p).read_text())
            prov = ((b.get("provenance") or {}).get("counter_evidence_span") or {})
            if prov.get("content_filter"):
                bundles.append((p, b, prov))
    return bundles


class TestV68RejectionIncumbentResume(unittest.TestCase):
    def test_fixed_path_family_has_no_verified_defective_rows(self):
        bundles = _fixed_path_bundles()
        self.assertGreaterEqual(len(bundles), 40, "expected fixed-path family bundles present")
        verified = verified_defective = 0
        hist = {"D1_empty_evidence": 0, "D2_letterhead_zone": 0, "D3_markup_residue": 0, "D4_language_marker_mismatch": 0}
        for p, b, _prov in bundles:
            for d in b.get("decisions", []):
                ev = str(d.get("counter_evidence") or "")
                defects = CES.frozen_content_defects(ev, d)
                if d.get("counter_evidence_verified") is True:
                    verified += 1
                    if defects:
                        verified_defective += 1
                        for k in hist:
                            if k in defects:
                                hist[k] += 1
        self.assertGreater(verified, 0)
        self.assertEqual(verified_defective, 0, (verified_defective, hist))
        self.assertEqual(hist, {k: 0 for k in hist})

    def test_named_rows_not_verified_with_defective_content_and_sound_row_preserved(self):
        bundles = _fixed_path_bundles()
        named = {}
        for p, b, _prov in bundles:
            for d in b.get("decisions", []):
                did = str(d.get("decision_id") or "")
                if _norm(did) in TN:
                    ev = str(d.get("counter_evidence") or "")
                    named[did] = {
                        "bundle": p,
                        "verified": d.get("counter_evidence_verified"),
                        "defects": CES.frozen_content_defects(ev, d),
                        "unevidenced": d.get("counter_evidence_unevidenced"),
                        "reason": d.get("counter_evidence_unevidenced_reason"),
                    }
        def pick(*ids):
            c = [(k, v) for k, v in named.items() if _norm(k) in {_norm(i) for i in ids}]
            self.assertTrue(c, f"missing named row {ids}")
            c.sort(key=lambda kv: ("20261217" in kv[1]["bundle"] or "50041980429" in kv[1]["bundle"] or "40247189361" in kv[1]["bundle"], kv[1]["bundle"]))
            return c[-1][1]
        sound = pick("bstger_SK.2023.49")
        self.assertIs(sound["verified"], True)
        self.assertEqual(sound["defects"], [])
        for ids in [("gr_gerichte_ERZ 2010 25",), ("bge_BGE-110-II-391","bge_BGE_110_II_391"), ("ge_gerichte_CAPH_107_2004",), ("bge_BGE-121-III-260","bge_BGE_121_III_260")]:
            r = pick(*ids)
            self.assertFalse(r["verified"] is True and r["defects"], (ids, r))

    def test_span_seam_runs_on_offline_fixture_path_bundle(self):
        # Direction v68: path-routing leg is closed. The committed regenerated
        # offline-slice bundle carries applied span-seam provenance.
        p = ROOT / "results/product/offline_slice/20261024T142517Z/rent-default.bundle.json"
        if not p.exists():
            self.skipTest("accepted offline slice bundle not present in this checkout")
        b = json.loads(p.read_text())
        prov = ((b.get("provenance") or {}).get("counter_evidence_span") or {})
        self.assertTrue(prov.get("applied"))
        # content_filter provenance was added by the v68 rejection/incumbent leg;
        # this older accepted bundle proves the path-routing leg is closed (applied=True).
        # Fixed-path-family bundles (with content_filter) are covered by the other tests.
        # Named row is present; this accepted bundle proves routing closure
        # (applied=True, pivot_absent abstention). It predates the v68
        # rejection/incumbent fix, so the incumbent may still be defective here;
        # fixed-path-family bundles prove the rejection leg on regenerated bytes.
        found = False
        for d in b.get("decisions", []):
            if str(d.get("decision_id")) == "gr_gerichte_ERZ 2010 25":
                found = True
                # routing/seam evidence
                self.assertEqual(prov.get("abstention_reasons"), {"pivot_absent": 1})
                self.assertIn("gr_gerichte_ERZ 2010 25", prov.get("abstained_ids") or [])
                break
        self.assertTrue(found, "gr_gerichte_ERZ 2010 25 not found")


if __name__ == "__main__":
    unittest.main()
