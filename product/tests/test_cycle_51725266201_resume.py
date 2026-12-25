import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(rel):
    return json.loads((ROOT / rel).read_text())


def test_51725266201_resume_diagnosis_is_unobserved_no_gate():
    d = _load('results/product/orchestration/CYCLE_51725266201_resume_diagnosis.json')
    assert d['run_id'] == '51725266201'
    assert d['resumed_from_run_id'] == '51721531872'
    o = d['orchestration']
    assert o['classification'] == 'OPERATIONAL_RESUME_OF_ORCHESTRATION_VALIDATION_FAILURE_RAW_SNAPSHOT_UNAVAILABLE'
    rr = o['resumed_run']
    assert rr['run_id'] == '51725266201'
    assert rr['gate_file_written'] is False
    assert rr['product_defect'] is False
    assert rr['verdict_written'] is False
    assert rr['mechanism']['status'] == 'UNOBSERVED'
    assert rr['mechanism']['jobs_api_status'] == 404
    assert d['adjudication']['status'] == 'UNADJUDICATED'
    assert d['adjudication']['accepted'] is False
    assert d['adjudication']['product_defect'] is False


def test_51725266201_delta_is_posture_correction_only():
    d = _load('results/product/orchestration/CYCLE_51725266201_resume_diagnosis.json')
    dd = d['durable_delta']
    assert dd['classification'] == 'COMMITTED_DELTA_POSTURE_CORRECTION_ONLY'
    assert dd['changed_files'] == ['state/product.json']
    assert dd['snapshot_head'] == 'daea6b81f9148f9f318a3c5e844c569113eee12e'


def test_51725266201_reverified_v68_p0_still_green():
    d = _load('results/product/orchestration/CYCLE_51725266201_resume_diagnosis.json')
    v = d['verification']
    assert v['v68_p0_content_rejection_tests']['passed'] == 31
    assert v['v68_p0_content_rejection_tests']['failed'] == 0
    assert v['false_reject_count'] == 0
    assert v['fixed_family_totals']['n_verified_defective'] == 0
    assert v['fixed_family_totals']['defect_histogram'] == {
        'D1_empty_evidence': 0,
        'D2_letterhead_zone': 0,
        'D3_markup_residue': 0,
        'D4_language_marker_mismatch': 0,
    }


def test_state_fail_closed_after_51725266201_resume():
    st = _load('state/product.json')
    assert st['continue_recommended'] is True
    assert st['human_gate_ready'] is False
    assert st['machine_gate_ready'] is False
    assert st['packet_admitted'] is False
    assert st['ready_for_owner_session'] is False
    assert st['v68_delivery']['status'] == 'LANDED_NOT_ADMITTED'
    r = st['operational_resume_51725266201']
    assert r['resumed_from_run_id'] == '51721531872'
    assert r['product_defect'] is False
    assert r['verdict_written'] is False
    assert r['audit_ref_present'] is False
    assert r['gate_file_written'] is False
    assert r['posture_corrections']['packet_admitted'] == {'from': True, 'to': False}
    assert r['posture_corrections']['ready_for_owner_session'] == {'from': True, 'to': False}
    # accepted pointer must not advance without req 4
    assert st['accepted_run_id'] == 'CYCLE_40284658455'
