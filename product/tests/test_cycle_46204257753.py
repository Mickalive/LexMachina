"""Run 46204257753 — direction v68 ordered-work item (4) state-pointer hygiene.

Both halves of factory-wide requirement 4 are satisfied by run 40284658455, but
``state/product.json`` still named the prior accepted pointer and called that run
UNADJUDICATED. This test re-derives the two halves FROM COMMITTED ARTIFACTS and
pins the metadata-only advance:

1. the audit gate file exists, hashes to the recorded sha256 and says
   ``gate=PASS / safe_to_integrate=true / required_fixes=[]``;
2. an ``accept product cycle 40284658455`` commit exists on the lane branch
   (and ``origin/lab/product``, when that ref is present in the checkout);
3. the state pointer, the acceptance disclosure, the run_history entry and the
   next-recommendation characterisation agree with those two halves;
4. prior values are PRESERVED (append-only), never deleted or overwritten;
5. no claim changed: posture flags stay false, ``continue_recommended`` stays
   true, ``evidence_tier`` stays REPRODUCED, frozen rule hashes are unchanged;
6. this producer run minted no audit gate and wrote no shadow state.

No frozen bar, rubric, threshold, verdict contract or counter claim is scored or
edited here. This is state hygiene, not a new product claim.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

STATE = ROOT / "state" / "product.json"
GATE_REL = "results/audit/product/CYCLE_40284658455_GATE.json"
GATE = ROOT / GATE_REL
ARTIFACT = (
    ROOT / "results" / "product" / "state_register"
    / "CYCLE_46204257753_pointer_acceptance.json"
)

ACCEPTED_RUN = "40284658455"
ACCEPTED_CYCLE = f"CYCLE_{ACCEPTED_RUN}"
ACCEPTED_COMMIT = "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
ACCEPT_SUBJECT = f"accept product cycle {ACCEPTED_RUN}"
GATE_SHA = "d7b902214fd0931a328b366f2e431a7ade89b034ac722d07cd380bb1ddcc8011"
PRIOR_CYCLE = "CYCLE_40269774540"
PRIOR_COMMIT = "5adaa66d4ad2b9702cd023bfd49d743667f9e638"
EXECUTING_RUN = 46204257753

FROZEN_RULE_SHAS = {
    "product/frozen/RULES_LABEL.json": (
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
    ),
    "product/frozen/RULES_GEOMETRY.json": (
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633"
    ),
}


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(ROOT), capture_output=True, text=True, check=False,
    ).stdout.strip()


# --------------------------------------------------------------------------- #
# 1. the two halves of requirement 4, re-derived from committed bytes
# --------------------------------------------------------------------------- #

def test_first_half_gate_file_is_pass_and_hashes_to_recorded_sha():
    assert GATE.is_file(), "audit gate file must exist in the committed tree"
    assert hashlib.sha256(GATE.read_bytes()).hexdigest() == GATE_SHA
    gate = _load(GATE)
    assert gate["gate"] == "PASS"
    assert gate["safe_to_integrate"] is True
    assert gate["required_fixes"] == []


def test_second_half_accept_commit_exists_on_the_lane_branch():
    log = _git("log", "--all", "--format=%H%x09%an%x09%s",
               f"--grep=^{ACCEPT_SUBJECT}$")
    rows = [line.split("\t") for line in log.splitlines()]
    matching = [r for r in rows if len(r) == 3 and r[2] == ACCEPT_SUBJECT]
    assert matching, f"no '{ACCEPT_SUBJECT}' commit in lane history"
    assert any(r[0] == ACCEPTED_COMMIT for r in matching), (
        "the accepted pointer must name the accept commit itself"
    )
    assert any(r[1] == "lex-integrator" for r in matching)


def test_origin_lab_product_head_when_present_is_the_accept_commit():
    remote = _git("rev-parse", "--verify", "origin/lab/product")
    if not remote:
        pytest.skip("origin/lab/product ref absent in this checkout; "
                    "the --all accept-commit test still pins the second half")
    assert remote == ACCEPTED_COMMIT


# --------------------------------------------------------------------------- #
# 2. state pointer, disclosure and narrative all agree
# --------------------------------------------------------------------------- #

def test_state_pointer_is_advanced_to_the_verified_accepted_run():
    s = _load(STATE)
    assert s["accepted_run_id"] == ACCEPTED_CYCLE
    assert s["accepted_commit"] == ACCEPTED_COMMIT
    assert s["current_cycle_run_id"] == EXECUTING_RUN
    assert s["direction_version"] == 68


def test_acceptance_block_publishes_both_halves():
    s = _load(STATE)
    b = s["cycle_40284658455_acceptance"]
    assert b["kind"] == "STATE_POINTER_HYGIENE_ACCEPTANCE_ADVANCE"
    assert b["recorded_by_run_id"] == str(EXECUTING_RUN)
    rh = b["requirement_4_both_halves"]
    assert rh["verified"] is True
    assert rh["gate_path"] == GATE_REL
    assert rh["gate_sha256"] == GATE_SHA
    assert (rh["gate"], rh["safe_to_integrate"], rh["required_fixes"]) == (
        "PASS", True, []
    )
    assert rh["accept_commit_sha256"] == ACCEPTED_COMMIT
    assert rh["accept_commit_subject"] == ACCEPT_SUBJECT
    assert rh["origin_lab_product_head"] == ACCEPTED_COMMIT


def test_prior_pointer_values_are_preserved_not_deleted():
    s = _load(STATE)
    prior = s["cycle_40284658455_acceptance"]["prior_pointer_preserved"]
    assert prior["accepted_run_id"] == PRIOR_CYCLE
    assert prior["accepted_commit"] == PRIOR_COMMIT
    assert PRIOR_COMMIT[:8] in s["accepted_run_supersession"]
    assert ACCEPTED_COMMIT[:8] in s["accepted_run_supersession"]
    assert "PRIOR SUPERSESSION TEXT (preserved verbatim)" in s["accepted_run_supersession"]
    assert ROOT.joinpath(
        "results/audit/product/CYCLE_40269774540_GATE.json"
    ).is_file()


def test_run_history_entry_records_acceptance_and_preserves_prior_status():
    s = _load(STATE)
    entry = next(r for r in s["run_history"] if str(r.get("run_id")) == ACCEPTED_RUN)
    assert entry["status"] == "ACCEPTED_OPERATIONAL_RESUME_AUDIT_READINESS_REPAIR"
    assert entry["status_before_acceptance"] == "OPERATIONAL_RESUME_AUDIT_READINESS_REPAIR"
    assert entry["audit_gate"] == "PASS"
    assert entry["audit_gate_sha256"] == GATE_SHA
    assert entry["accept_commit"] == ACCEPTED_COMMIT
    assert "UNADJUDICATED pending independent audit" not in entry["summary"]
    assert "ACCEPTED via both halves of requirement 4" in entry["summary"]


def test_next_recommendation_no_longer_calls_accepted_run_unadjudicated():
    s = _load(STATE)
    nr = s["next_recommendation"]
    assert nr.startswith("Direction v68 / FAST MVP, producer cycle 40284658455 ")
    assert "ACCEPTED via both halves" in nr[:500]
    assert GATE_SHA in nr[:500]
    # the earlier wording is quoted explicitly as superseded, not asserted
    assert '"UNADJUDICATED pending independent audit" wording was correct' in nr[:700]
    assert "pointer advanced by run 46204257753" in nr[:700]
    # the substantive ordered-work status and fail-closed tail are preserved
    assert "P0 rejection/incumbent leg LANDED" in nr
    assert "MEASURED DO_NOT_CLOSE" in nr
    assert "continue_recommended stays TRUE" in nr


# --------------------------------------------------------------------------- #
# 3. no claim drift, no self-minted gate, no shadow state
# --------------------------------------------------------------------------- #

def test_fail_closed_posture_and_claim_tier_are_unchanged():
    s = _load(STATE)
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session"):
        assert s[flag] is False, f"{flag} must stay FALSE (both frozen bars unmet)"
    assert s["continue_recommended"] is True
    assert s["evidence_tier"] == "REPRODUCED"
    b = s["cycle_40284658455_acceptance"]
    assert any(
        "evidence_tier (stays REPRODUCED" in item
        for item in b["what_did_not_change"]
    )
    assert "posture flag" in s["accepted_run_supersession"]


def test_frozen_rule_hashes_are_unchanged():
    for rel, expected in FROZEN_RULE_SHAS.items():
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == expected


def test_this_producer_run_minted_no_gate_and_wrote_no_shadow_state():
    assert not (ROOT / "results" / "audit" / "product"
                / "CYCLE_46204257753_GATE.json").exists()
    assert not (ROOT / "product" / "state" / "product.json").exists()
    # the only gate for the accepted run is the auditor/integrator-authored one
    who = _git("log", "-1", "--format=%an", "--", GATE_REL)
    assert who == "lex-integrator"


# --------------------------------------------------------------------------- #
# 4. the machine artifact mirrors the state and the committed gate
# --------------------------------------------------------------------------- #

def test_machine_artifact_matches_state_and_gate():
    a = _load(ARTIFACT)
    s = _load(STATE)
    assert a["schema"] == "product-state-pointer-acceptance/1"
    assert a["run_id"] == str(EXECUTING_RUN)
    assert a["direction_version"] == 68
    assert a["requirement_4_both_halves"]["verified"] is True
    assert a["requirement_4_both_halves"]["first_half_gate"]["sha256"] == GATE_SHA
    assert a["requirement_4_both_halves"]["second_half_accept_commit"][
        "sha256"
    ] == ACCEPTED_COMMIT
    assert a["pointer_after"]["accepted_run_id"] == s["accepted_run_id"]
    assert a["pointer_after"]["accepted_commit"] == s["accepted_commit"]
    assert a["pointer_before"]["accepted_run_id"] == PRIOR_CYCLE
    assert a["posture_after"]["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session"):
        assert a["posture_after"][flag] is False
    assert a["frozen_rules_sha256_unchanged"] == FROZEN_RULE_SHAS
