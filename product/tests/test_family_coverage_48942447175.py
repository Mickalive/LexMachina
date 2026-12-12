"""Direction v68 ordered work (2) — flagship-family per-role coverage.

Pins the executable contract of the FULL-FAMILY REGENERATION leg with
discriminating controls, so the measured family deficit can never silently
re-open:

1. the frozen 15-member family (10 offline rent-default + 4 server served +
   1 prior-cycle control) re-hashes against its pins, in exactly the two roles
   the accepted Core Evaluation instrument defines (11 + 4);
2. the post-repair population is identified FROM THE BYTES
   (``provenance.counter_evidence_span.content_filter``), so a bundle that was
   not regenerated on the fixed path cannot count toward coverage;
3. the coverage relation is a MULTISET SUPERSET PER ROLE — a synthetic case
   with equal overall totals but a role deficit FAILS (the exact defect the
   evaluation precondition gate found at 3/4 server served);
4. at this head the deficit is closed: ``server_slice/served`` >= 4;
5. the frozen D2/D3/D4 histogram over the post-repair population reads 0 and
   the confirmed content-sound row is still verified (no false reject);
6. ``first_page.bundle.json`` classifies as its own role and therefore can
   never satisfy a ``server_slice/served`` requirement by accident.

No frozen family, predicate, rubric, threshold or bar is edited, re-derived or
re-tuned here.  The evaluation precondition gate remains Core Evaluation's
instrument and verdict.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
for _p in (str(ROOT), str(PRODUCT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from product import family_coverage as fc  # noqa: E402


def test_role_of_derives_from_path_shape_only():
    assert fc.role_of(
        "results/product/server_slice/20261023T224255Z/served.bundle.json"
    ) == "server_slice/served"
    assert fc.role_of(
        "results/product/offline_slice/40247189361-rent-default"
        "/rent-default.bundle.json"
    ) == "offline_slice/rent-default"
    # first_page is its OWN role: it must never satisfy server_slice/served.
    assert fc.role_of(
        "results/product/server_slice/48942447175/first_page.bundle.json"
    ) == "server_slice/first_page"
    assert fc.role_of(
        "results/product/server_slice/48942447175/first_page.bundle.json"
    ) != "server_slice/served"
    for bad in ("rent-default.bundle.json",
                "results/product/server_slice/served.bundle.json",
                "results/product/server_slice/x/not_a_bundle.txt"):
        try:
            fc.role_of(bad)
        except ValueError:
            continue
        raise AssertionError(f"role_of accepted a non-bundle/short path: {bad}")


def test_frozen_family_rehashes_in_the_two_expected_roles():
    frozen = fc.frozen_family()
    assert frozen["n_members"] == 15
    assert frozen["n_present"] == 15, frozen["missing"]
    assert frozen["all_present_and_pinned"] is True, frozen["sha256_mismatches"]
    # Exactly the accepted instrument's role split: 11 rent-default + 4 served.
    assert frozen["role_counts"] == {
        "offline_slice/rent-default": 11,
        "server_slice/served": 4,
    }
    assert frozen["source"] == "evaluation/counter_evidence_quality_benchmark.py"
    assert frozen["source_sha256_pin"] == (
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d"
    )
    for member in frozen["members"]:
        assert member["exists"] and member["sha256_matches_pin"], member


def test_multiset_superset_fails_on_a_role_deficit_with_equal_totals():
    # Discrimination control: overall totals are EQUAL (4 == 4), yet the
    # server_slice/served role is short one member.  A cardinality or
    # total-based comparison would pass; the per-role relation must not.
    frozen = {"role_counts": {"offline_slice/rent-default": 2,
                              "server_slice/served": 2}}
    post = {"role_counts": {"offline_slice/rent-default": 3,
                            "server_slice/served": 1}}
    got = fc.multiset_superset_per_role(frozen, post)
    assert sum(frozen["role_counts"].values()) == sum(post["role_counts"].values())
    assert got["satisfied"] is False
    assert [d["role"] for d in got["deficits"]] == ["server_slice/served"]
    assert got["deficits"][0]["deficit"] == 1
    assert got["deficits"][0]["post_repair_present"] == 1
    assert got["deficits"][0]["frozen_required"] == 2


def test_multiset_superset_passes_when_every_role_is_covered():
    frozen = {"role_counts": {"offline_slice/rent-default": 11,
                              "server_slice/served": 4}}
    post = {"role_counts": {"offline_slice/rent-default": 21,
                            "server_slice/served": 4}}
    got = fc.multiset_superset_per_role(frozen, post)
    assert got["satisfied"] is True
    assert got["deficits"] == []
    assert [e["satisfied"] for e in got["per_role"]] == [True, True]


def test_extra_post_repair_roles_never_create_a_deficit():
    # Regenerating the other flagship queries adds roles the frozen family does
    # not require; they are reported, not treated as failures.
    frozen = {"role_counts": {"server_slice/served": 4}}
    post = {"role_counts": {"server_slice/served": 4,
                            "offline_slice/business-judgment-rule": 10}}
    got = fc.multiset_superset_per_role(frozen, post)
    assert got["satisfied"] is True
    assert got["extra_post_repair_roles"] == [
        "offline_slice/business-judgment-rule"
    ]


def test_post_repair_population_is_selected_from_the_bytes():
    post = fc.post_repair_population()
    assert post["n_bundles"] > 0
    # Every counted bundle really carries the fixed-path marker.
    for rel in post["paths"]:
        bundle = json.loads((ROOT / rel).read_text(encoding="utf-8"))
        span = (bundle.get("provenance") or {}).get("counter_evidence_span") or {}
        assert span.get("content_filter"), rel
    # first_page bundles predate/omit the marker and must not be counted.
    assert not any(p.endswith("first_page.bundle.json") for p in post["paths"])


def test_server_served_deficit_is_closed_at_this_head():
    """The measured deficit (3 < 4) is the ordered-work item-(2) unblock."""
    frozen = fc.frozen_family()
    post = fc.post_repair_population()
    got = fc.multiset_superset_per_role(frozen, post)
    served = next(e for e in got["per_role"]
                  if e["role"] == "server_slice/served")
    assert served["frozen_required"] == 4
    assert served["post_repair_present"] >= 4, served
    assert served["satisfied"] is True
    assert got["satisfied"] is True, got["deficits"]


def test_post_repair_histogram_is_zero_and_sound_row_survives():
    post = fc.post_repair_population()
    defects = fc.defect_histogram(post)
    hist = defects["histogram"]
    assert hist["D2_letterhead_zone"] == 0, defects["verified_defective_rows"]
    assert hist["D3_markup_residue"] == 0, defects["verified_defective_rows"]
    assert hist["D4_language_marker_mismatch"] == 0, defects["verified_defective_rows"]
    assert defects["verified_defective_rows"] == []
    sound = fc.confirmed_sound_row()
    assert sound["present"] is True
    assert sound["still_verified"] is True, sound
    assert sound["defects"] == [], sound


def test_record_shape_and_success_rule():
    rec = fc.run(run_id="TEST", direction_version=68)
    assert rec["schema"] == "product-family-coverage/1"
    assert rec["run_id"] == "TEST"
    assert rec["direction_version"] == 68
    rule = rec["ordered_work_2_family_rule"]
    assert set(rule) == {
        "frozen_family_intact",
        "multiset_superset_per_role",
        "defect_histogram_zero_D2_D3_D4",
        "confirmed_sound_row_still_verified",
        "met",
    }
    assert rule["frozen_family_intact"] is True
    assert rule["multiset_superset_per_role"] is True
    assert rule["defect_histogram_zero_D2_D3_D4"] is True
    assert rule["confirmed_sound_row_still_verified"] is True
    assert rule["met"] is True
    # This instrument never claims to be an evaluation gate.
    assert "not_an_evaluation_gate" in rec
    assert "no frozen bar" in rec["claim_ceiling"]
