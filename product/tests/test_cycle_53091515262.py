import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def test_resume_diagnosis_records_unadjudicated_state_corruption_repair():
    diag = _load(ROOT / "results/product/orchestration/CYCLE_53089556127_resume_diagnosis.json")
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == "53089556127"
    assert diag["predecessor_run_id"] == "53087988074"
    assert diag["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert diag["durable_delta"]["changed_files"] == 101
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False
    assert diag["adjudication"]["audit"]["audit_ref_present"] is False
    assert diag["adjudication"]["accept"]["accept_commit"] is None
    sc = diag["state_corruption_diagnosis"]
    assert sc["detected"] is True
    assert sc["fields"]["accepted_run_id"]["snapshot_value"] == "CYCLE_LIVE_SLICE_20270101"
    assert sc["fields"]["accepted_run_id"]["repaired_to"] == "CYCLE_40284658455"
    assert sc["fields"]["cycle_status"]["snapshot_value"] == "RUN"
    assert sc["fields"]["evidence_tier"]["snapshot_value"] == "EXPLORATORY"
    assert sc["repaired_by_run"] == "53091515262"


def test_state_is_fail_closed_and_pointer_consistent():
    st = _load(ROOT / "state/product.json")
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["cycle_status"] == "COMPLETE"
    assert st["evidence_tier"] == "REPRODUCED"
    assert st["human_gate_ready"] is False
    assert st["machine_gate_ready"] is False
    assert st["packet_admitted"] is False
    assert st["ready_for_owner_session"] is False
    assert st["continue_recommended"] is True
    assert st["direction_version"] == 68
    blk = st["cycle_53091515262_operational_resume"]
    assert blk["run_id"] == 53091515262
    assert blk["resumed_snapshot"]["team_ref_head"] == "c13f2fb378dd4d3c726bb4d3c83f0fea445b641c"
    assert blk["durable_delta"]["corrupted_fields_restored"]["accepted_run_id"]["to"] == "CYCLE_40284658455"
    assert "UNADJUDICATED" in blk["adjudication"]


def test_no_gate_minted_for_resumed_run():
    assert not (ROOT / "results/audit/product/CYCLE_53089556127_GATE.json").exists()
    assert not (ROOT / "reports/audit/product/CYCLE_53089556127.md").exists()
