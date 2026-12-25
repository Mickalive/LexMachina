"""Operational resume of persisted producer snapshot run 51742522349.

Pins the resume diagnosis, the snapshot's single committed verify artifact,
its independent reproduction on the current bytes, and the fail-closed state
contract.  Writes no gate, moves no frozen bar and claims no adjudication.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(rel):
    return json.loads((ROOT / rel).read_text())


def test_51742522349_resume_diagnosis_unobserved_audit_failure_no_gate():
    d = _load('results/product/orchestration/CYCLE_51742522349_resume_diagnosis.json')
    assert d['schema'] == 'product-resume-snapshot-diagnosis/1'
    assert d['run_id'] == '51742522349'
    assert d['predecessor_run_id'] == '51741093552'
    assert d['executing_run_id'] == '51747746669'
    assert d['raw_snapshot'] == (
        'results/product/orchestration/CYCLE_51742522349_team_step_raw.json')
    o = d['orchestration']
    assert o['classification'] == 'AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE'
    assert o['run_conclusion'] == 'failure'
    assert o['team']['conclusion'] == 'success'
    assert o['team']['team_snapshot_persisted'] is True
    assert o['team']['producer_state_validation_step_conclusion'] == 'success'
    assert o['team']['write_scope_step_conclusion'] == 'success'
    assert o['audit']['conclusion'] == 'failure'
    assert o['audit']['failed_step'] == 'Independent audit'
    assert o['audit']['failed_step_exit_code'] == 1
    assert o['audit']['annotations_message'] == (
        'Process completed with exit code 1.')
    assert o['audit']['annotation_level'] == 'failure'
    assert o['audit']['annotation_path'] == '.github'
    assert o['audit']['annotation_line'] == 83
    assert o['audit']['gate_step'] == 'skipped'
    assert o['audit']['persist_step'] == 'skipped'
    assert o['audit']['audit_ref_present'] is False
    assert o['audit']['gate_file_written'] is False
    assert o['audit']['job_logs_status'] == 403
    assert o['integrate']['conclusion'] == 'skipped'
    assert o['resilience']['conclusion'] == 'success'
    assert o['mechanism_unobserved'] is True
    a = d['adjudication']
    assert a['audit']['audit_ref_present'] is False
    assert a['audit']['gate_file_present'] is False
    assert a['accepted'] is False
    assert a['status'] == 'UNADJUDICATED'
    assert a['product_defect'] is False
    assert a['verdict_written'] is False


def test_51742522349_raw_snapshot_pins_jobs():
    raw = _load('results/product/orchestration/CYCLE_51742522349_team_step_raw.json')
    assert raw['schema'] == 'product-raw-run-jobs-snapshot/1'
    assert raw['run']['id'] == 51742522349
    assert raw['run']['conclusion'] == 'failure'
    by_name = {j['name']: j for j in raw['jobs']}
    assert by_name['team']['conclusion'] == 'success'
    assert by_name['audit']['conclusion'] == 'failure'
    assert by_name['integrate']['conclusion'] == 'skipped'
    assert by_name['resilience']['conclusion'] == 'success'
    audit_steps = {s['name']: s for s in by_name['audit']['steps']}
    assert audit_steps['Independent audit']['conclusion'] == 'failure'
    assert audit_steps['Enforce audit scope and read gate']['conclusion'] == 'skipped'
    assert audit_steps['Persist audit snapshot']['conclusion'] == 'skipped'
    assert raw['annotations']['check_run_id'] == 159972450962
    assert raw['annotations']['items'][0]['message'] == (
        'Process completed with exit code 1.')
    assert raw['annotations']['items'][0]['annotation_level'] == 'failure'


def test_51742522349_delta_is_single_verify_artifact_not_cache_noise():
    d = _load('results/product/orchestration/CYCLE_51742522349_resume_diagnosis.json')
    dd = d['durable_delta']
    assert dd['classification'] == 'COMMITTED_DELTA_VERIFY_ARTIFACT_ONLY'
    assert dd['changed_files'] == 1
    assert dd['changed_paths'] == [
        'results/product/counter_content_family/CYCLE_51741093552_verify.json']
    assert dd['non_cache_changed_files'] == [
        'results/product/counter_content_family/CYCLE_51741093552_verify.json']
    assert dd['diff_stat'] == {'insertions': 7859, 'deletions': 0}
    assert dd['snapshot_head'] == (
        'e1cabdeab021ddacefa56261b01a321350294b44')
    assert dd['predecessor_head'] == (
        '7ab3f1583ebfc2e4e8f7ac8d809ccfffa9def12f')
    assert dd['artifact_schema'] == 'product-content-family-probe/1'
    assert dd['artifact_run_id'] == '51741093552'
    assert dd['artifact_generated_at'] == '20261225T070542Z'


def test_51742522349_fresh_probe_reproduces_snapshot_delta_artifact():
    fresh = _load(
        'results/product/counter_content_family/CYCLE_51742522349_verify.json')
    delta = _load(
        'results/product/counter_content_family/CYCLE_51741093552_verify.json')
    assert fresh['schema'] == 'product-content-family-probe/1'
    assert fresh['direction_version'] == 68
    assert fresh['run_id'] == '51742522349'
    assert delta['run_id'] == '51741093552'

    def _normalized(d):
        out = dict(d)
        out.pop('generated_at', None)
        out.pop('run_id', None)
        return out

    assert _normalized(fresh) == _normalized(delta)


def test_51742522349_v68_p0_verification_green():
    d = _load('results/product/orchestration/CYCLE_51742522349_resume_diagnosis.json')
    v = d['verification']
    t = v['v68_p0_content_rejection_tests']
    assert t['passed'] == 31
    assert t['failed'] == 0
    ff = v['fixed_family_totals']
    assert ff['n_bundles'] == 56
    assert ff['n_decisions'] == 5600
    assert ff['n_verified'] == 73
    assert ff['n_verified_defective'] == 0
    assert ff['defect_histogram'] == {
        'D1_empty_evidence': 0,
        'D2_letterhead_zone': 0,
        'D3_markup_residue': 0,
        'D4_language_marker_mismatch': 0,
    }
    assert v['false_reject_count'] == 0
    assert v['confirmed_sound_row_still_verified'] is True
    assert v['confirmed_set']['decision_id'] == 'bstger_SK.2023.49'
    assert v['confirmed_set']['still_verified'] is True
    assert v['ordered_work_2_success_rule_met'] is True
    assert v['ordered_work_2_full_success_rule_met'] is True
    assert v['snapshot_delta_artifact_reproduced'] is True
    assert v['historical_population_preserved']['n_bundles'] == 98
    assert v['historical_population_preserved']['n_verified'] == 80
    assert v['historical_population_preserved']['n_verified_defective'] == 75
    ba = v['before_after']
    assert ba['all_four_present'] is True
    assert ba['all_four_before_verified'] is True
    assert ba['all_four_after_unevidenced'] is True
    assert ba['false_reject_count'] == 0
    assert ba['sound_row_still_verified'] is True
    assert len(ba['accepted_four_coverage']) == 4
    assert all(row['present'] and row['before_verified']
               and not row['after_verified']
               for row in ba['accepted_four_coverage'])
    pv = v['packet_v3_reemission']
    assert pv['available'] is True
    assert all(pv['checks'].values())
    assert pv['guarded_emitted_ids']['fr-bail-entretien'] == ['bge_136 III 196']
    assert pv['guarded_emitted_ids']['de-kapitalverletzung'] == []
    assert pv['guarded_emitted_ids']['it-responsabilita-medica'] == []
    assert pv['v68_rejection_effect_on_v3']['total_downgrades'] == 0
    sl = v['v68p0_offline_slice']
    assert (sl['n_bundles'], sl['n_decisions'], sl['n_verified'],
            sl['n_defective']) == (4, 400, 9, 0)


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
    for rel in [
        'reports/product/CYCLE_51742522349.md',
        'results/product/orchestration/CYCLE_51742522349_resume_diagnosis.json',
        'results/product/orchestration/CYCLE_51742522349_team_step_raw.json',
        'results/product/counter_content_family/CYCLE_51742522349_verify.json',
        'results/product/counter_content_family/CYCLE_51741093552_verify.json',
        'results/product/offline_slice/20261225T032426Z_v68p0/summary.json',
    ]:
        assert (ROOT / rel).is_file(), rel


def test_state_fail_closed_after_51742522349_resume():
    st = _load('state/product.json')
    assert st['direction_version'] == 68
    assert isinstance(st['current_cycle_run_id'], int)
    assert st['current_cycle_run_id'] >= 51742522349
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
    r = st['operational_resume_51742522349']
    assert r['run_id'] == '51742522349'
    assert r['predecessor_run_id'] == '51741093552'
    assert r['executing_run_id'] == '51747746669'
    assert r['snapshot_head'] == 'e1cabdeab021ddacefa56261b01a321350294b44'
    assert r['predecessor_head'] == (
        '7ab3f1583ebfc2e4e8f7ac8d809ccfffa9def12f')
    assert r['adjudication_status'] == 'UNADJUDICATED'
    assert r['accepted'] is False
    assert r['product_defect'] is False
    assert r['verdict_written'] is False
    assert r['audit_ref_present'] is False
    assert r['gate_file_written'] is False
    assert r['mechanism_unobserved'] is True
    assert r['durable_delta_classification'] == (
        'COMMITTED_DELTA_VERIFY_ARTIFACT_ONLY')
    assert r['durable_delta_changed_files'] == 1
    assert r['snapshot_delta_artifact_reproduced'] is True
    v = r['verification']
    assert v['v68_p0_content_rejection_tests_passed'] == 31
    assert v['false_reject_count'] == 0
    assert v['ordered_work_2_success_rule_met'] is True
    assert v['ordered_work_2_full_success_rule_met'] is True
    records = {entry['run_id']: entry for entry in st['run_history']}
    assert records[51742522349]['audit_gate'] == 'NONE_YET'
    assert records[51742522349]['status'] == 'OPERATIONAL_RESUME_AUDIT_READY'
    for ref in [
        'results/product/orchestration/CYCLE_51742522349_team_step_raw.json',
        'results/product/orchestration/CYCLE_51742522349_resume_diagnosis.json',
        'reports/product/CYCLE_51742522349.md',
        'product/tests/test_cycle_51742522349_resume.py',
        'results/product/counter_content_family/CYCLE_51742522349_verify.json',
        'results/product/counter_content_family/CYCLE_51741093552_verify.json',
    ]:
        assert ref in st['evidence_refs'], ref


def test_no_audit_gate_or_accept_artifact_written_for_run():
    for run_id in ('51742522349', '51741093552'):
        assert not (
            ROOT / f'results/audit/product/CYCLE_{run_id}_GATE.json').exists()
        out = subprocess.run(
            ['git', 'log', '--all', '--format=%H', '--',
             f'results/audit/product/CYCLE_{run_id}_GATE.json'],
            cwd=ROOT, capture_output=True, text=True,
        )
        assert out.returncode == 0
        assert out.stdout.strip() == ''
