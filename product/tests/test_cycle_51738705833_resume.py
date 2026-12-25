"""Operational resume of persisted producer snapshot run 51738705833.

Pins the resume diagnosis, the re-verification of the preserved v68 P0
rejection/incumbent leg and the fail-closed state contract.  Writes no gate,
moves no frozen bar and claims no adjudication.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(rel):
    return json.loads((ROOT / rel).read_text())


def test_51738705833_resume_diagnosis_unobserved_audit_failure_no_gate():
    d = _load('results/product/orchestration/CYCLE_51738705833_resume_diagnosis.json')
    assert d['schema'] == 'product-resume-snapshot-diagnosis/1'
    assert d['run_id'] == '51738705833'
    assert d['predecessor_run_id'] == '51736281332'
    o = d['orchestration']
    assert o['classification'] == 'AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE'
    assert o['team']['conclusion'] == 'success'
    assert o['team']['team_snapshot_persisted'] is True
    assert o['audit']['conclusion'] == 'failure'
    assert o['audit']['failed_step'] == 'Independent audit'
    assert o['audit']['failed_step_exit_code'] == 1
    assert o['audit']['gate_step'] == 'skipped'
    assert o['audit']['persist_step'] == 'skipped'
    assert o['audit']['audit_ref_present'] is False
    assert o['audit']['gate_file_written'] is False
    assert o['audit']['job_logs_status'] == 403
    assert o['integrate']['conclusion'] == 'skipped'
    assert o['mechanism_unobserved'] is True
    a = d['adjudication']
    assert a['audit']['audit_ref_present'] is False
    assert a['audit']['gate_file_present'] is False
    assert a['accepted'] is False
    assert a['status'] == 'UNADJUDICATED'
    assert a['product_defect'] is False
    assert a['verdict_written'] is False


def test_51738705833_delta_is_cache_artifact_noise_only():
    d = _load('results/product/orchestration/CYCLE_51738705833_resume_diagnosis.json')
    dd = d['durable_delta']
    assert dd['classification'] == 'COMMITTED_DELTA_CACHE_ARTIFACT_ONLY'
    assert dd['changed_files'] == 62
    assert dd['non_cache_changed_files'] == []
    assert dd['snapshot_head'] == '43763ced22bffb015a85d54cf5546bab4b906ce5'
    assert dd['predecessor_head'] == '4dc88217756b3f0d9abe7cba76349bcd6d3142c1'
    assert all(p.startswith('results/product/query_cache/') for p in dd['changed_paths_sample'])


def test_51738705833_reverified_v68_p0_still_green():
    d = _load('results/product/orchestration/CYCLE_51738705833_resume_diagnosis.json')
    v = d['verification']
    t = v['v68_p0_content_rejection_tests']
    assert t['passed'] == 31
    assert t['failed'] == 0
    ff = v['fixed_family_totals']
    assert ff['n_verified_defective'] == 0
    assert ff['n_bundles'] == 56
    assert ff['n_decisions'] == 5600
    assert ff['n_verified'] == 73
    assert ff['defect_histogram'] == {
        'D1_empty_evidence': 0,
        'D2_letterhead_zone': 0,
        'D3_markup_residue': 0,
        'D4_language_marker_mismatch': 0,
    }
    assert v['false_reject_count'] == 0
    assert v['confirmed_sound_row_still_verified'] is True
    assert v['ordered_work_2_success_rule_met'] is True
    sl = v['v68p0_offline_slice']
    assert sl['n_bundles'] == 4
    assert sl['n_verified'] == 9
    assert sl['n_defective'] == 0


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


def test_report_and_artifacts_exist():
    assert (ROOT / 'reports/product/CYCLE_51738705833.md').is_file()
    assert (ROOT / 'results/product/counter_content_family/CYCLE_51738705833_verify.json').is_file()
    assert (ROOT / 'results/product/counter_content_family/CYCLE_51717444652_verify.json').is_file()
    assert (ROOT / 'results/product/offline_slice/20261225T032426Z_v68p0/summary.json').is_file()


def test_state_fail_closed_after_51738705833_resume():
    st = _load('state/product.json')
    assert st['direction_version'] == 68
    # current_cycle_run_id names the executing cycle and advances later; the
    # resuming snapshot is recorded in operational_resume_51738705833 below.
    assert isinstance(st['current_cycle_run_id'], int)
    assert st['current_cycle_run_id'] >= 51738705833
    assert st['cycle_status'] == 'OPERATIONAL_RESUME_AUDIT_READY'
    assert st['continue_recommended'] is True
    assert st['human_gate_ready'] is False
    assert st['machine_gate_ready'] is False
    assert st['packet_admitted'] is False
    assert st['ready_for_owner_session'] is False
    assert st['v68_delivery']['status'] == 'LANDED_NOT_ADMITTED'
    assert st['evidence_tier'] == 'REPRODUCED_CONFIRMED'
    # accepted pointer must not advance without requirement 4
    assert st['accepted_run_id'] == 'CYCLE_40284658455'
    assert st['accepted_commit'] == '7be4480ed3ca623b77ea082404ca3b5b7ac5ee83'
    r = st['operational_resume_51738705833']
    assert r['run_id'] == '51738705833'
    assert r['predecessor_run_id'] == '51736281332'
    assert r['snapshot_head'] == '43763ced22bffb015a85d54cf5546bab4b906ce5'
    assert r['adjudication_status'] == 'UNADJUDICATED'
    assert r['accepted'] is False
    assert r['product_defect'] is False
    assert r['verdict_written'] is False
    assert r['audit_ref_present'] is False
    assert r['gate_file_written'] is False
    assert r['mechanism_unobserved'] is True
    assert r['durable_delta_classification'] == 'COMMITTED_DELTA_CACHE_ARTIFACT_ONLY'
    assert r['durable_delta_changed_files'] == 62
    assert r['verification']['v68_p0_content_rejection_tests_passed'] == 31
    assert r['verification']['false_reject_count'] == 0
    records = {entry['run_id']: entry for entry in st['run_history']}
    assert 51738705833 in records
    assert records[51738705833]['audit_gate'] == 'NONE_YET'
    assert records[51738705833]['status'] == 'OPERATIONAL_RESUME_AUDIT_READY'
    for ref in [
        'results/product/orchestration/CYCLE_51738705833_resume_diagnosis.json',
        'reports/product/CYCLE_51738705833.md',
        'product/tests/test_cycle_51738705833_resume.py',
    ]:
        assert ref in st['evidence_refs'], ref


def test_no_audit_gate_or_accept_artifact_written_for_run():
    assert not (ROOT / 'results/audit/product/CYCLE_51738705833_GATE.json').exists()
    # the branch snapshot must not carry a producer-minted gate for this run
    out = subprocess.run(
        ['git', 'log', '--all', '--format=%H', '--', 'results/audit/product/CYCLE_51738705833_GATE.json'],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert out.returncode == 0
    assert out.stdout.strip() == ''
