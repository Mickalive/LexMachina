"""Cycle 46223946441 — state-pointer hygiene, executable.

The lane still named CYCLE_40269774540 / 5adaa66d as accepted while run
40284658455 had both halves of requirement 4.  These tests pin the repaired
pointer, prove the instrument is non-vacuous (a bad gate/head/posture FAILS),
and confirm the shipped vertical slice still keeps its verified counter
evidence content-clean after the pointer-only change.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT), str(ROOT / "product")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from product.state_pointer_hygiene import verify  # noqa: E402
import offline_slice as ofs  # noqa: E402
from product.query.counter_evidence_span import frozen_content_defects  # noqa: E402

RUN = "40284658455"
STATE = ROOT / "state" / "product.json"
GATE = ROOT / "results" / "audit" / "product" / f"CYCLE_{RUN}_GATE.json"
ARTIFACT = (ROOT / "results" / "product" / "state_pointer_hygiene" /
            "CYCLE_46223946441.json")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_state_pointer_is_advanced_and_discloses_both_halves():
    st = _load(STATE)
    assert st["accepted_run_id"] == f"CYCLE_{RUN}"
    assert st["accepted_commit"] == (
        "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83")
    blk = st["cycle_46223946441_state_pointer_hygiene"]
    assert blk["pointer_before"]["accepted_run_id"] == "CYCLE_40269774540"
    assert blk["pointer_after"] == {
        "accepted_run_id": f"CYCLE_{RUN}",
        "accepted_commit": st["accepted_commit"],
    }
    halves = blk["both_halves"]
    assert halves["half_1"]["gate"] == "PASS"
    assert halves["half_1"]["safe_to_integrate"] is True
    assert halves["half_1"]["required_fixes"] == []
    assert halves["half_2"]["head"].startswith(st["accepted_commit"])
    assert halves["half_2"]["subject"] == f"accept product cycle {RUN}"
    # Append-only: prior pointer text survives in the state and in git history.
    assert "CYCLE_40269774540" in st["accepted_run_supersession"]
    assert "5adaa66d" in st["accepted_run_supersession"]


def test_instrument_passes_on_the_tree_and_matches_the_committed_artifact():
    result = verify()
    assert result["verdict"] == "PASS", result["checks"]
    assert result["n_failed"] == 0 and result["n_claims"] == 6
    assert ARTIFACT.is_file()
    recorded = _load(ARTIFACT)
    assert recorded["verdict"] == result["verdict"]
    assert recorded["checks"] == result["checks"]
    assert recorded["state_sha256"] == result["state_sha256"]


def test_instrument_is_non_vacuous_on_each_half_and_on_posture():
    st = _load(STATE)
    gate = _load(GATE)
    head = st["accepted_commit"]

    bad_gate = dict(gate, gate="REVISE")
    assert verify(state=st, gate=bad_gate, head=head)["verdict"] == "FAIL"
    unsafe = dict(gate, safe_to_integrate=False)
    assert verify(state=st, gate=unsafe, head=head)["verdict"] == "FAIL"
    with_fixes = dict(gate, required_fixes=["F1"])
    assert verify(state=st, gate=with_fixes, head=head)["verdict"] == "FAIL"

    wrong_head = "0" * 40
    bad_head = verify(state=st, gate=gate, head=wrong_head)
    assert bad_head["verdict"] == "FAIL"
    assert [c["check"] for c in bad_head["checks"]
            if c["status"] == "FAIL"] == ["branch_half", "disclosure"]

    opened = dict(st, human_gate_ready=True, packet_admitted=True)
    assert verify(state=opened, gate=gate, head=head)["verdict"] == "FAIL"
    stopped = dict(st, continue_recommended=False)
    assert verify(state=stopped, gate=gate, head=head)["verdict"] == "FAIL"


def test_the_shipped_slice_still_renders_and_keeps_its_evidence_clean():
    """The pointer fix is state-only: re-run the real fixture slice and check
    the v68 counter-evidence contract did not move."""
    bundle = ofs.build_bundle("corporate-criminal-liability", top_n=100)
    rows = bundle["decisions"]
    assert len(rows) >= 100
    assert all(isinstance(d.get("x"), float) and isinstance(d.get("y"), float)
               for d in rows)
    assert len({d["cluster_id"] for d in rows}) >= 2
    assert bundle["answer"]["status"] == "ready"
    assert bundle["answer"]["cited_decision_ids"]

    verified = [d for d in rows if d.get("counter_evidence_verified") is True]
    assert verified, "the flagship family must retain at least one sound row"
    for row in verified:
        assert frozen_content_defects(str(row.get("counter_evidence") or ""),
                                      row) == [], row["decision_id"]
    sound = next((d for d in rows
                  if d["decision_id"] == "bstger_SK.2023.49"), None)
    assert sound is not None
    assert sound["counter_evidence_verified"] is True
    assert frozen_content_defects(str(sound.get("counter_evidence") or ""),
                                  sound) == []
