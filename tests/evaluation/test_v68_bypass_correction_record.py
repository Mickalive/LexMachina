"""Executable confirmation of v68 bypass-clause correction-of-record (item 1).

This is an OPERATIONAL guard, not a new measurement and not a bar movement.
It pins the correction note's key provenance claims against the accepted
product mount bundle named by the correction. If the bundle is absent, the
mount-specific checks are skipped (the note-existence checks still run).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MOUNT_BUNDLE = Path(
    "/tmp/lex_accepted/product/results/product/offline_slice/20261024T142517Z/"
    "rent-default.bundle.json"
)
CORRECTION_NOTE = REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
READING = REPO / "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_READING.md"
FALSIFIER_RESULT = REPO / "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json"

EXPECTED_SHA256 = "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9"
DEFECTIVE_ROW = "gr_gerichte_ERZ 2010 25"


def test_correction_note_exists_and_names_residual():
    text = CORRECTION_NOTE.read_text(encoding="utf-8")
    # the remaining residual is rejection/incumbent handling (case-insensitive)
    assert "rejection/incumbent" in text.lower()
    assert "pivot_absent" in text
    assert "applied = true" in text.lower() or "applied=true" in text.lower().replace(" ", "")
    assert EXPECTED_SHA256 in text
    assert DEFECTIVE_ROW in text
    # must not claim the measurement changed
    assert "measurement unchanged" in text.lower() or "measurement stands exactly as frozen" in text.lower()


def test_reading_contains_superseded_bypass_clause():
    # the original clause is preserved as historical record; correction supersedes it
    text = READING.read_text(encoding="utf-8")
    assert "fixture_generation" in text and "bypasses" in text
    assert "NOT_YET_DISCRIMINATING" in text


def test_falsifier_measurement_record_unchanged():
    d = json.loads(FALSIFIER_RESULT.read_text(encoding="utf-8"))
    assert d["falsification_proven"] is False
    assert d["hypothesis_checks"]["H2_all_verified_scored_rows_content_defective"] is False
    agg = d["aggregate"]
    # 4 defective / 5 verified scored as recorded (accepts either key naming)
    counts = agg.get("defect_class_histogram_enriched_verified_scored") or agg.get("defect_histogram")
    assert counts["D2_letterhead_zone"] == 2
    assert counts["D3_markup_residue"] == 2
    assert counts["D4_language_marker_mismatch"] == 1
    n_verified = agg.get("n_verified_scored_counter_rows_enriched") or agg.get("n_verified_scored_rows_total")
    n_defective = agg.get("n_verified_scored_counter_rows_enriched_defective") or agg.get("n_defective_verified_scored_rows_total")
    n_sound = agg.get("n_verified_scored_counter_rows_enriched_sound")
    if n_sound is None and n_verified is not None and n_defective is not None:
        n_sound = n_verified - n_defective
    assert n_verified == 5
    assert n_defective == 4
    assert n_sound == 1


def test_accepted_bundle_proves_path_routing_closed_and_incumbent_residual():
    if not MOUNT_BUNDLE.exists():
        # mount-specific: skip when accepted product mount is absent
        return
    b = MOUNT_BUNDLE.read_bytes()
    assert hashlib.sha256(b).hexdigest() == EXPECTED_SHA256
    obj = json.loads(b)
    prov = obj["provenance"]["counter_evidence_span"]
    # routing leg closed
    assert prov["applied"] is True
    assert prov["n_candidates"] == 1
    assert prov["n_selected"] == 0
    assert prov["n_abstained"] == 1
    assert prov["abstained_ids"] == [DEFECTIVE_ROW]
    assert prov["abstention_reasons"] == {"pivot_absent": 1}
    # incumbent residual: the row is still verified with defective letterhead.
    # the row lives in `decisions` (not a top-level counter_authorities list).
    decisions = obj.get("decisions") or []
    rows = [ca for ca in decisions if ca.get("decision_id") == DEFECTIVE_ROW]
    assert rows, "defective row must be present in bundle decisions"
    row = rows[0]
    assert row.get("counter_evidence_verified") is True
    ev = row.get("counter_evidence") or ""
    assert "Kantonsgericht" in ev[:120]
    assert "Graub" in ev[:120]
