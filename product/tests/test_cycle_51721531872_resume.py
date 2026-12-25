import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(rel):
    return json.loads((ROOT / rel).read_text())


def test_51717444652_resume_diagnosis_is_audit_job_failure_no_gate():
    d = _load('results/product/orchestration/CYCLE_51717444652_resume_diagnosis.json')
    assert d['run_id'] == '51717444652'
    o = d['orchestration']
    assert o['classification'] == 'AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE'
    assert o['team']['conclusion'] == 'success'
    assert o['team']['team_snapshot_persisted'] is True
    assert o['audit']['conclusion'] == 'failure'
    assert o['audit']['failed_step'] == 'Independent audit'
    assert o['audit']['gate_file_written'] is False
    assert o['integrate']['conclusion'] == 'skipped'
    assert o['adjudication']['product_defect'] is False
    assert o['adjudication']['verdict_written'] is False
    assert o['adjudication']['team_work_preserved'] is True
    assert d['adjudication']['status'] == 'UNADJUDICATED'
    assert d['adjudication']['accepted'] is False


def test_51717444652_snapshot_carries_committed_delta_over_51710409436():
    d = _load('results/product/orchestration/CYCLE_51717444652_resume_diagnosis.json')
    dd = d['durable_delta']
    assert dd['classification'] == 'COMMITTED_DELTA'
    assert dd['snapshot_ref'] == 'origin/cycle/core/product/51717444652/team'
    assert dd['snapshot_head'] == '53e0ace7b6c35d2e561cd59103838a7278d2114b'
    assert dd['predecessor_ref'] == 'origin/cycle/core/product/51710409436/team'
    assert dd['predecessor_head'] == '8963733fe42f18c0637e02548a2446c32f54c4ba'


def test_51721531872_operational_resume_records_verification_without_gate():
    d = _load('results/product/orchestration/CYCLE_51721531872_resume_diagnosis.json')
    assert d['run_id'] == '51721531872'
    assert d['resumed_from_run_id'] == '51717444652'
    assert d['resumed_from_snapshot_head'] == '53e0ace7b6c35d2e561cd59103838a7278d2114b'
    assert d['orchestration']['classification'] == 'OPERATIONAL_RESUME_OF_AUDIT_JOB_FAILURE_NO_GATE'
    assert d['orchestration']['resumed_run']['product_defect'] is False
    assert d['orchestration']['resumed_run']['verdict_written'] is False
    assert d['adjudication']['status'] == 'UNADJUDICATED'
    assert d['adjudication']['accepted'] is False
    v = d['verification']
    assert v['v68_p0_content_rejection_tests']['passed'] == 31
    assert v['v68_p0_content_rejection_tests']['failed'] == 0
    assert v['false_reject_count'] == 0
    assert v['fixed_family_totals']['n_verified_defective'] == 0
    assert v['fixed_family_totals']['defect_histogram']['D2_letterhead_zone'] == 0
    assert v['fixed_family_totals']['defect_histogram']['D3_markup_residue'] == 0
    assert v['fixed_family_totals']['defect_histogram']['D4_language_marker_mismatch'] == 0


def test_state_records_operational_resume_and_keeps_gate_closed():
    st = _load('state/product.json')
    # current_cycle_run_id advances with later operational-resume cycles; the
    # cycle-specific block below stays the durable record for this run.
    assert isinstance(st['current_cycle_run_id'], int)
    assert st['current_cycle_run_id'] >= 51721531872
    assert st['continue_recommended'] is True
    assert st['human_gate_ready'] is False
    r = st['operational_resume_51721531872']
    assert r['resumed_from_run_id'] == '51717444652'
    assert r['product_defect'] is False
    assert r['verdict_written'] is False
    assert r['team_work_preserved'] is True
    # accepted pointer must not advance without req 4
    assert st['accepted_run_id'] == 'CYCLE_40284658455'
