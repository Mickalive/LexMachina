"""Contract tests for the FAST-MVP multilingual merge-burial benchmark.

These tests do NOT re-assert a product verdict. They check:
  * the frozen verdict precedence on synthetic pair maps;
  * that the instrument runs end-to-end into a SCRATCH directory (never the
    committed claim-bearing paths) and returns a well-formed record;
  * that the committed freeze record still pins the committed hypothesis and
    instrument bytes (post-freeze edits are detected, not silently accepted).

The scratch run needs the shipped product reranker import in this image. If the
reranker cannot be imported the instrument must return NOT_MEASURED_VACUOUS
(exit 2), never a pass; the test asserts that behaviour too.
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation import fast_mvp_multilingual_merge_burial_benchmark as B  # noqa: E402


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _pair(**over):
    base = {
        "slug": "rent-default", "language": "fr", "measurable": True,
        "merge_burial": False,
        "dedicated_counter_pass": {"reached_k20": []},
        "merged_user_composition": {"reached_k20": []},
        "merge_buried_ids": [],
        "merged_construction": {"construction_valid": True},
    }
    base.update(over)
    return base


def test_verdict_precedence():
    m_held = {"pairs": [_pair()], "any_measurable": True, "any_present_gt": True}
    assert B._verdict(m_held, True) == (B.VERDICT_HELD, B.EXIT_HELD)

    m_bury = {"pairs": [
        _pair(merge_burial=True, merge_buried_ids=["x"],
              dedicated_counter_pass={"reached_k20": ["x"]}),
    ], "any_measurable": True, "any_present_gt": True}
    assert B._verdict(m_bury, True) == (B.VERDICT_BURIES, B.EXIT_FALSIFIED)

    m_vac = {"pairs": [_pair(measurable=False)], "any_measurable": False,
             "any_present_gt": True}
    assert B._verdict(m_vac, True) == (B.VERDICT_VACUOUS, B.EXIT_NOT_MEASURED)

    # A blocking control failure can NEVER yield a pass or a falsification.
    assert B._verdict(m_held, False) == (B.VERDICT_VACUOUS, B.EXIT_NOT_MEASURED)

    # A non-measurable pair that happens to look buried must not fire.
    m_nm = {"pairs": [
        _pair(measurable=False, merge_burial=True,
              dedicated_counter_pass={"reached_k20": ["x"]}),
    ], "any_measurable": True, "any_present_gt": True}
    assert B._verdict(m_nm, True) == (B.VERDICT_HELD, B.EXIT_HELD)


def test_freeze_record_pins_current_bytes():
    freeze = json.loads((REPO_ROOT / B.FREEZE_RELPATH).read_text(encoding="utf-8"))
    assert freeze["hypothesis"]["sha256"] == _sha(REPO_ROOT / B.HYPOTHESIS_RELPATH)
    assert freeze["instrument_sha256"] == _sha(REPO_ROOT / B.ENGINE_RELPATH)
    assert freeze["frozen_spec_sha256"] == B.SPEC_SHA256
    assert freeze["cache_manifest_sha256"] == B.CACHE_MANIFEST_SHA256


def test_instrument_scratch_run_is_well_formed():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "scratch.json"
        report = Path(td) / "scratch.md"
        rc, rec = B.run(B.RUN_ID, out, report, None, REPO_ROOT)
        assert rec["schema"] == B.SCHEMA
        assert rec["lane"] == "evaluation"
        assert rec["direction_version"] == 68
        assert rec["no_universal_174k_benchmarks"] is True
        assert rec["network_calls"] == 0
        assert rec["packet_admitted"] is False
        assert rec["human_gate_ready"] is False
        assert rc in (0, 1, 2)
        assert rec["verdict"] in (
            B.VERDICT_BURIES, B.VERDICT_HELD, B.VERDICT_VACUOUS)
        assert isinstance(rec["controls"], list) and rec["controls"]
        # Every control is boolean-valued; a pass requires all of them.
        for c in rec["controls"]:
            assert c["passed"] in (True, False)
        if rc in (0, 1):
            assert all(c["passed"] for c in rec["controls"])
            assert len(rec["pairs"]) == 12
            for p in rec["pairs"]:
                assert "dedicated_counter_pass" in p
                assert "merged_user_composition" in p
                assert "merge_burial" in p
        else:
            assert rec["verdict"] == B.VERDICT_VACUOUS
        assert out.is_file()
        assert report.is_file()
