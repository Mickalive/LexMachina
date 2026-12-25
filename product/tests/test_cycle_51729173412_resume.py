import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_resume_diagnosis_records_unobserved_orchestration_and_no_gate():
    d = json.loads((ROOT / 'results/product/orchestration/CYCLE_51729173412_resume_diagnosis.json').read_text())
    assert d['schema'] == 'product-resume-snapshot-diagnosis/1'
    assert d['run_id'] == '51729173412'
    assert d['orchestration']['classification'] == 'RAW_SNAPSHOT_UNAVAILABLE'
    assert d['adjudication']['status'] == 'UNADJUDICATED'
    assert d['adjudication']['accepted'] is False
    assert d['adjudication']['verdict_written'] is False


def test_v68_p0_rejection_leg_present_in_code():
    src = (ROOT / 'product/query/counter_evidence_span.py').read_text()
    for needle in [
        '_content_rejection_sweep',
        'incumbent_sweep',
        'incumbent_not_grounded_verbatim',
        'passes_content_filter',
        'frozen_content_defects',
        'apply_verified_span_selection',
    ]:
        assert needle in src, needle


def test_posture_remains_fail_closed():
    s = json.loads((ROOT / 'state/product.json').read_text())
    assert s['human_gate_ready'] is False
    assert s['machine_gate_ready'] is False
    assert s['packet_admitted'] is False
    assert s['ready_for_owner_session'] is False
    assert s.get('continue_recommended') is True
