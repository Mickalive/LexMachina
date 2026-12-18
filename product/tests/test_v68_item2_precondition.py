"""Direction v68 ordered work (2): executable item-(2) precondition pin.

Pins the product-side answer to the evaluation lane's v68 item-(2) precondition
gate (run 50370939399), whose relation is a per-role **multiset superset** over
the frozen 15-member flagship family (offline/rent-default 11 + server/served
4; accepted probe digest ``aac86527...``):

1. the role mapping matches the gate's ``role_of`` (any ``server_slice``
   bundle is ``server/served``; other shipped bundles are
   ``offline/<query-slug>``);
2. the superset relation is a per-role comparison, never a matched total: an
   equal-total population with a role deficit must FAIL;
3. on the committed bytes of this tree P1 (landed rejection/incumbent leg) is
   true and P2 (per-role fixed-path inventory) is satisfied with no bundle
   claiming a foreign predicate source;
4. the freshly regenerated served slice of this cycle
   (``results/product/server_slice/50383070599``) carries the fixed-path
   content filter and downgrades the accepted defective incumbent
   ``bge_BGE_121_III_260`` (D3+D4) to unverified/unevidenced;
5. the committed probe artifact for this run (``CYCLE_50383070599.json``)
   records zero verified+defective rows on the fixed-path family, zero false
   rejects and the full ordered-work (2) success rule met, with packet-of-record
   v3 bytes unchanged.

No frozen rubric, threshold, bar or evaluation scorer is imported, re-derived
or edited. This is REPORTED-ONLY verification of committed product bytes.
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import v68_item2_precondition as pre  # noqa: E402

RUN_ID = "50383070599"
ARTIFACT = (
    ROOT / "results" / "product" / "v68_item2_precondition"
    / f"CYCLE_{RUN_ID}.json"
)
PROBE_ARTIFACT = (
    ROOT / "results" / "product" / "counter_content_family"
    / f"CYCLE_{RUN_ID}.json"
)
FRESH_SERVED = (
    ROOT / "results" / "product" / "server_slice" / RUN_ID / "served.bundle.json"
)
FRESH_SUMMARY = (
    ROOT / "results" / "product" / "server_slice" / RUN_ID / "summary.json"
)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class TestV68Item2Precondition(unittest.TestCase):
    def test_role_of_matches_evaluation_gate_mapping(self):
        self.assertEqual(
            pre.role_of(
                "results/product/server_slice/50041980429/served.bundle.json"
            ),
            "server/served",
        )
        self.assertEqual(
            pre.role_of(
                "results/product/offline_slice/20261024T142517Z"
                "/rent-default.bundle.json"
            ),
            "offline/rent-default",
        )
        self.assertEqual(
            pre.role_of(
                "results/product/offline_slice/x/petty-theft-dismissal"
                ".bundle.json"
            ),
            "offline/petty-theft-dismissal",
        )

    def test_multiset_superset_is_per_role_never_total(self):
        # Equal totals (15 vs 15) but server/served is short one: MUST FAIL.
        deficit = pre.multiset_superset(
            {"offline/rent-default": 11, "server/served": 4},
            {"offline/rent-default": 12, "server/served": 3},
        )
        self.assertFalse(deficit["all_satisfied"])
        self.assertEqual(deficit["total_have"], deficit["total_required"])
        self.assertFalse(deficit["roles"]["server/served"]["satisfied"])
        self.assertEqual(deficit["roles"]["server/served"]["delta"], -1)

        # Superset on every role passes, with surplus reported per role.
        superset = pre.multiset_superset(
            {"offline/rent-default": 11, "server/served": 4},
            {"offline/rent-default": 24, "server/served": 4},
        )
        self.assertTrue(superset["all_satisfied"])
        self.assertEqual(superset["roles"]["offline/rent-default"]["delta"], 13)
        self.assertEqual(superset["roles"]["server/served"]["delta"], 0)

        # Extra roles not present in the frozen family are allowed and reported.
        extra = pre.multiset_superset(
            {"offline/rent-default": 11, "server/served": 4},
            {"offline/rent-default": 11, "server/served": 4,
             "offline/business-judgment-rule": 1},
        )
        self.assertTrue(extra["all_satisfied"])
        self.assertEqual(
            extra["roles"]["offline/business-judgment-rule"]["required"], 0
        )

    def test_frozen_role_table_is_the_15_member_family(self):
        self.assertEqual(
            pre.FROZEN_FAMILY_ROLE_MINIMUMS,
            {"offline/rent-default": 11, "server/served": 4},
        )
        self.assertEqual(pre.FROZEN_FAMILY_TOTAL, 15)
        self.assertEqual(
            sum(pre.FROZEN_FAMILY_ROLE_MINIMUMS.values()),
            pre.FROZEN_FAMILY_TOTAL,
        )
        self.assertEqual(
            pre.FROZEN_PREDICATE_SOURCE_SHA256,
            "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
        )

    def test_current_bytes_satisfy_p1_and_p2(self):
        rec = pre.run()
        self.assertTrue(rec["p1_rejection_incumbent_leg"]["landed"])
        self.assertTrue(rec["p1_rejection_incumbent_leg"]["state_delivery_landed"])
        p2 = rec["p2_full_family_regenerated"]
        self.assertTrue(p2["satisfied"])
        self.assertEqual(p2["foreign_predicate_source"], [])
        roles = p2["relation"]["roles"]
        self.assertGreaterEqual(roles["offline/rent-default"]["have"], 11)
        self.assertGreaterEqual(roles["server/served"]["have"], 4)
        self.assertTrue(rec["precondition"]["item2_precondition_satisfied"])

    def test_committed_precondition_artifact_matches_current_tree(self):
        self.assertTrue(ARTIFACT.is_file())
        rec = _load(ARTIFACT)
        self.assertEqual(rec["schema"], pre.SCHEMA)
        self.assertEqual(rec["run_id"], RUN_ID)
        self.assertEqual(rec["direction_version"], 68)
        self.assertTrue(rec["precondition"]["p1"])
        self.assertTrue(rec["precondition"]["p2"])
        self.assertTrue(rec["precondition"]["item2_precondition_satisfied"])
        # The committed artifact's fixed-path bundle list is a subset of the
        # current tree's fixed-path inventory (new bundles may be added later,
        # never dropped without a trace).
        current = {b["path"] for b in pre.run()["fixed_path_bundles"]}
        for entry in rec["fixed_path_bundles"]:
            self.assertIn(entry["path"], current, entry["path"])
            self.assertEqual(entry["role"], pre.role_of(entry["path"]))

    def test_fresh_served_slice_is_content_filtered_and_downgrades_named_row(self):
        self.assertTrue(FRESH_SERVED.is_file())
        doc = _load(FRESH_SERVED)
        span = (doc.get("provenance") or {}).get("counter_evidence_span") or {}
        cf = span.get("content_filter") or {}
        self.assertTrue(cf)
        self.assertEqual(
            cf.get("predicate_source_sha256"),
            pre.FROZEN_PREDICATE_SOURCE_SHA256,
        )
        self.assertTrue(span.get("applied"))
        self.assertIn("bge_BGE_121_III_260", span.get("downgraded_ids") or [])
        downgrade = next(
            d for d in (span.get("downgrades") or [])
            if d.get("decision_id") == "bge_BGE_121_III_260"
        )
        self.assertTrue(downgrade["before"]["counter_evidence_verified"])
        self.assertFalse(downgrade["after"]["counter_evidence_verified"])
        self.assertIn("D3_markup_residue", downgrade["defects"])
        self.assertIn("D4_language_marker_mismatch", downgrade["defects"])
        row = next(
            d for d in doc.get("decisions") or []
            if d.get("decision_id") == "bge_BGE_121_III_260"
        )
        self.assertIs(row.get("counter_evidence_verified"), False)
        self.assertTrue(row.get("counter_evidence_unevidenced"))
        summary = _load(FRESH_SUMMARY)
        self.assertEqual(summary["verdict"], "PASS")

    def test_probe_artifact_zero_defects_and_v3_bytes_unchanged(self):
        self.assertTrue(PROBE_ARTIFACT.is_file())
        rec = _load(PROBE_ARTIFACT)
        fixed = rec["fixed_path_family"]["totals"]
        self.assertEqual(fixed["n_verified_defective"], 0)
        hist = fixed["defect_histogram"]
        self.assertEqual(hist["D2_letterhead_zone"], 0)
        self.assertEqual(hist["D3_markup_residue"], 0)
        self.assertEqual(hist["D4_language_marker_mismatch"], 0)
        self.assertEqual(rec["false_reject_count"], 0)
        self.assertTrue(rec["ordered_work_2_full_success_rule"]["met"])
        v3 = rec["packet_v3_reemission"]
        self.assertTrue(v3["available"])
        self.assertTrue(all(v3["checks"].values()))
        # The fresh served slice is inside the measured fixed-path family.
        self.assertTrue(
            any(
                b["path"].endswith("/server_slice/50383070599/served.bundle.json")
                for b in rec["fixed_path_family"]["bundles"]
            )
        )


if __name__ == "__main__":
    unittest.main()
