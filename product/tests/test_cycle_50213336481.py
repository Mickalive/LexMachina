"""Cycle 50213336481 - operational resume of persisted producer snapshot 50213336481.

Pinned facts (see reports/product/CYCLE_50213336481.md):

1. Snapshot 7b6b97ef ("product cycle 50213336481 repair 0") carries an 80-file
   delta over predecessor 50209752502 (dcb1404d): 79 query-cache envelopes plus
   state/product.json.  origin/cycle/core/product/50213336481/team and
   /team-attempt-1 both point at 7b6b97ef.
2. No /audit ref, no CYCLE_50213336481_GATE.json in any ref and no accept commit
   on origin/lab/product (head fe3e1030): run 50213336481 is UNADJUDICATED.
   Jobs/annotations/logs are unavailable (403), so the mechanism is UNOBSERVED
   and no provider/model/auth/timeout cause is asserted.
3. The reproducible validation failure ON the snapshot was a reintroduced claim
   defect set: top-level human_gate_ready was flipped false -> true while both
   frozen bars are unmet (guard test 1 failed / 12 passed), and the top-level
   live_clickable_slice_this_cycle block published values that do not reproduce
   from the artifact it cites.  Executing run 50215773229 preserved the original
   block byte-exactly, published a corrected block from the artifact's own
   fields, restored the fail-closed flag and registered a bounded dossier
   profile.  No gate, serve verdict, acceptance or frozen-bar claim is made.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_readiness as ar  # noqa: E402

RUN_ID = "50213336481"
PREDECESSOR = "50209752502"
EXECRUN = "50215773229"
SNAPSHOT_HEAD = "7b6b97efa15d8071a499ec765276a1e47f23526c"
PREDECESSOR_HEAD = "dcb1404d5acf3cd5bd1a76556f76aba109d62266"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{RUN_ID}_resume_diagnosis.json"
INCIDENT = (ROOT / "results" / "product" / "incidents"
            / f"CYCLE_{RUN_ID}_unreproducible_state_block.json")
MANIFEST = (ROOT / "results" / "product" / "incidents"
            / f"CYCLE_{RUN_ID}_MANIFEST.json")
ARTIFACT = (ROOT / "results" / "product" / "vertical_slice"
            / "cycle_vertical_slice_20261024T232419Z.json")
CONTENT_FAMILY = (ROOT / "results" / "product" / "counter_content_family"
                  / f"CYCLE_{PREDECESSOR}.json")
ABSTENTION = (ROOT / "results" / "product" / "abstention_invariant"
              / f"CYCLE_{PREDECESSOR}.json")
BEFORE = (ROOT / "results" / "product" / "offline_slice" / "20261024T142517Z"
          / "rent-default.bundle.json")
AFTER = (ROOT / "results" / "product" / "offline_slice" / "20261025T070356Z"
         / "rent-default.bundle.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
STATE = ROOT / "state" / "product.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --- 1. orchestration failure, from refs -------------------------------- #

def test_raw_ref_snapshot_is_unobserved_no_gate():
    raw = _load(RAW)
    assert raw["schema"] == "product-run-ref-snapshot/1"
    assert raw["run_id"] == RUN_ID
    assert raw["team_snapshot_ref_present"] is True
    assert raw["team_snapshot_head"] == SNAPSHOT_HEAD
    assert raw["team_attempt_1_head"] == SNAPSHOT_HEAD
    assert raw["audit_ref_present"] is False
    assert raw["gate_file_in_any_ref"] is False
    assert raw["accept_commit_on_lab_product"] is False
    assert raw["jobs_api_available"] is False
    assert raw["annotations_available"] is False
    assert raw["logs_available"] is False


def test_diagnosis_classification_and_unobserved_mechanism():
    diag = _load(DIAG)
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR
    orch = diag["orchestration"]
    assert orch["classification"] == "TEAM_JOB_CLAIM_DEFECT_NO_GATE"
    assert orch["mechanism"]["status"] == "UNOBSERVED"
    assert orch["mechanism"]["cause_observed"] is False
    assert orch["mechanism"]["quantum_expired"] is False
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["audit_ref_present"] is False
    assert orch["team"]["team_snapshot_present"] is True
    assert diag["durable_delta"]["changed_files"] == 80
    assert diag["durable_delta"]["snapshot_head"] == SNAPSHOT_HEAD
    assert diag["durable_delta"]["predecessor_head"] == PREDECESSOR_HEAD
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    assert diag["product_defect"] is False


# --- 2. the preserved defective claim block ---------------------------- #

def test_defective_block_preserved_byte_exactly():
    inc = _load(INCIDENT)
    original = inc["live_clickable_slice_this_cycle"]
    assert original["run_id"] == "855751f542e3"
    assert original["phase_2_enrich"]["answer_status"] == "ready"
    assert original["phase_2_enrich"]["method"] == "generative_audit_llm_v2"
    assert original["phase_1_start"]["fixture_mode"] is True
    assert original["phase_1_start"]["decisions"] == 104
    raw_bytes = INCIDENT.read_text(encoding="utf-8")
    # the preserved file is the original key/value bytes wrapped in braces
    assert json.loads(raw_bytes)["live_clickable_slice_this_cycle"] == original
    manifest = _load(MANIFEST)
    assert manifest["run_id"] == RUN_ID
    assert manifest["incident"] == (
        "UNREPRODUCIBLE_CLAIM_BLOCK_AND_FORBIDDEN_POSTURE_FLAG")
    # hash the exact value-object bytes (brace-balanced from the key's opening
    # brace), the same slice the manifest sha was computed from in the source
    # state file
    key_pos = raw_bytes.index('"live_clickable_slice_this_cycle"')
    brace = raw_bytes.index("{", key_pos)
    depth = 0
    in_str = False
    esc = False
    end = None
    for i in range(brace, len(raw_bytes)):
        c = raw_bytes[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    assert end is not None
    value_text = raw_bytes[brace:end]
    assert hashlib.sha256(value_text.encode()).hexdigest() == (
        manifest["preserved_value_bytes_sha256"])


def test_corrected_block_reproduces_from_cited_artifact():
    art = _load(ARTIFACT)
    st = _load(STATE)
    block = st["live_clickable_slice_this_cycle"]
    assert block["status"] == "SUPERSEDED_CORRECTED"
    assert block["supersedes"] == str(INCIDENT.relative_to(ROOT))
    assert block["superseded_value_bytes_sha256"] == _load(
        MANIFEST)["preserved_value_bytes_sha256"]
    got = block["from_artifact"]
    assert got["verdict"] == art["verdict"] == "PASS_MAP_ONLY"
    assert got["answer_method"] == art["answer_method"] == "extractive_tfidf_v1"
    assert got["n_decisions"] == art["n_decisions"] == 150
    assert got["n_cited_decisions"] == art["n_cited_decisions"] == 8
    assert got["checks_passed"] == art["checks_passed"] == 9
    assert got["checks_total"] == art["checks_total"] == 10
    assert got["stages"]["answer"] is False
    assert got["stages"]["map"] is True
    assert got["stages"]["counter_authority"] is True
    assert got["fixture_mode"] is False
    assert got["request_summary"]["network_calls"] == 0
    assert got["request_summary"]["cache_hits"] == 9
    assert got["request_summary"]["writes"] == 0


# --- 3. fail-closed posture restored ----------------------------------- #

def test_posture_is_fail_closed():
    st = _load(STATE)
    assert st["human_gate_ready"] is False
    assert st["machine_gate_ready"] is False
    assert st["packet_admitted"] is False
    assert st["ready_for_owner_session"] is False
    assert st["continue_recommended"] is True
    assert st["direction_version"] == 68


def test_resume_state_block_pinned():
    st = _load(STATE)
    blk = st["cycle_50213336481_operational_resume"]
    assert blk["mode"] == "operational_resume"
    assert blk["run_id"] == RUN_ID
    assert blk["resumed_run_id"] == RUN_ID
    assert blk["predecessor_run_id"] == PREDECESSOR
    assert blk["executing_run_id"] == EXECRUN
    assert blk["status"] == (
        "COMPLETE_OPERATIONAL_RESUME_CLAIM_DEFECT_REPAIR_AUDIT_READY")
    assert blk["durable_delta"]["changed_files"] == 80
    assert blk["orchestration_failure_of_record"]["adjudication"] == "UNADJUDICATED"
    assert blk["orchestration_failure_of_record"]["verdict_written"] is False


# --- 4. audit readiness + no self-minted gate ------------------------- #

def test_profile_registered_with_alias():
    assert "50213336481" in ar.PROFILES
    assert ar.PROFILES["50215773229"]["alias_of"] == "50213336481"
    prof = ar.select_profile(EXECRUN)
    assert prof["resumed_run_id"] == RUN_ID
    assert prof["mechanism_kind"] == "unobserved_no_gate"
    assert prof["state_block"] == "cycle_50213336481_operational_resume"
    assert prof["cycle_test"] == "product/tests/test_cycle_50213336481.py"


def test_no_gate_minted_for_resumed_or_executing_run():
    for run in (RUN_ID, EXECRUN):
        gate = ROOT / "results" / "audit" / "product" / f"CYCLE_{run}_GATE.json"
        assert not gate.exists()


def test_claim_artifacts_intact():
    cf = _load(CONTENT_FAMILY)
    totals = cf["fixed_path_family"]["totals"]
    assert totals["n_bundles"] == 58
    assert totals["n_decisions"] == 5800
    assert totals["n_verified"] == 76
    assert totals["n_verified_defective"] == 0
    assert cf["false_reject_count"] == 0
    assert ABSTENTION.is_file()
    before = _load(BEFORE)
    after = _load(AFTER)
    d2 = "gr_gerichte_ERZ 2010 25"
    brow = next(r for r in before["decisions"] if r["decision_id"] == d2)
    arow = next(r for r in after["decisions"] if r["decision_id"] == d2)
    assert brow["counter_evidence_verified"] is True
    assert arow["counter_evidence_verified"] is False
    assert arow["counter_evidence_unevidenced_reason"] == "pivot_absent"


def test_report_exists():
    assert REPORT.is_file()
    assert RUN_ID in REPORT.read_text(encoding="utf-8")
