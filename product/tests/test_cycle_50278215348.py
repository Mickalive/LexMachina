"""Cycle 50278215348 - operational resume of persisted producer snapshot 50275528910.

Pinned facts (see reports/product/CYCLE_50275528910.md):

1. Snapshot d00b792d is the TEAM head of run 50275528910: a 97-insertion,
   1-deletion delta in product/query_app.py that added the four
   query_result_bundle adapter routes with no test.  No frozen artifact moved.
2. Run 50275528910's TEAM job succeeded, but the audit FAILED at step 5
   "Independent audit" with AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED on
   opencode/big-pickle (rc=1), observed from the committed audit log fetched
   HTTP 200 with the runner-persisted checkout token.  No /audit ref, gate file
   or accept commit exists -> UNADJUDICATED, not rejected, not a product defect.
3. This resume ships the missing verification: product/query_bundle_adapter_e2e.py
   boots the README entry point over a real socket and pins all four adapter
   views to ONE coherent bundle (26/26 checks), with ten discriminating
   mutation controls in product/tests/test_query_bundle_adapter_e2e.py.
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

RESUMED = '50275528910'
EXECUTING = '50278215348'
ORCH = ROOT / 'results' / 'product' / 'orchestration'
RAW = ORCH / f'CYCLE_{RESUMED}_run_jobs_raw.json'
EV = ORCH / f'CYCLE_{RESUMED}_audit_job_log_evidence.json'
DIAG = ORCH / f'CYCLE_{RESUMED}_resume_diagnosis.json'
LOG = ORCH / f'CYCLE_{RESUMED}_step_logs' / f'{RESUMED}_audit.log'
ARTIFACT = (ROOT / 'results' / 'product' / 'vertical_slice'
            / f'CYCLE_{EXECUTING}_query_bundle_adapter.json')
REPORT = ROOT / 'reports' / 'product' / f'CYCLE_{RESUMED}.md'
PROBE = ROOT / 'product' / 'query_bundle_adapter_e2e.py'
PROBE_TEST = ROOT / 'product' / 'tests' / 'test_query_bundle_adapter_e2e.py'
STATE = ROOT / 'state' / 'product.json'
DOSSIER = (ROOT / 'results' / 'product' / 'audit_readiness'
           / f'CYCLE_{EXECUTING}_audit_readiness.json')


def _load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def test_diagnosis_package_complete():
    for p in (RAW, EV, DIAG, LOG, ARTIFACT, REPORT, PROBE, PROBE_TEST, DOSSIER):
        assert Path(p).is_file(), p
    ev = _load(EV)
    assert ev['classification'] == 'AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED'
    assert 1 in ev['exit_codes']
    assert ev['selected_model'] == 'opencode/big-pickle'
    raw = _load(RAW)
    assert raw['run']['conclusion'] == 'failure'
    conclusions = {j['name']: j['conclusion'] for j in raw['jobs']}
    assert conclusions['team'] == 'success'
    assert conclusions['audit'] == 'failure'
    assert conclusions['integrate'] == 'skipped'


def test_resume_diagnosis_is_unadjudicated_not_a_product_defect():
    d = _load(DIAG)
    assert d['resumed_run_id'] == RESUMED
    assert d['executing_run_id'] == EXECUTING
    assert d['orchestration_failure']['product_defect'] is False
    assert d['adjudication']['status'] == 'UNADJUDICATED'
    assert d['adjudication']['audit_ref_exists'] is False
    assert d['adjudication']['gate_file_exists'] is False
    assert d['producer_snapshot']['preserved'] is True
    assert d['producer_snapshot']['head'].startswith('d00b792d')


def test_evidence_shas_recompute():
    d = _load(DIAG)
    for rel, digest in d['evidence'].items():
        p = ORCH / rel if not rel.endswith('.log') else LOG
        actual = hashlib.sha256(Path(p).read_bytes()).hexdigest()
        assert actual == digest, rel


def test_adapter_seam_artifact_is_pass_and_pins_all_four_routes():
    a = _load(ARTIFACT)
    assert a['schema'] == 'product-query-bundle-adapter-e2e/1'
    assert a['verdict'] == 'PASS'
    assert a['checks_passed'] == a['checks_total'] >= 20
    assert a['bundle_decisions'] >= 10 and a['bundle_clusters'] >= 2
    for route in ('/data/bundle.json', '/data/visualization.json',
                  '/api/overview', '/api/map'):
        assert route in a['adapter_routes']
        assert any(c['check'] == f"cold_{route.strip('/').replace('/', '_')}_no_data"
                   for c in a['checks'])


def test_adapter_test_is_in_frozen_core_list():
    assert 'product/tests/test_query_bundle_adapter_e2e.py' in ar.MVP_CORE_TESTS


def test_dossier_rederives_green_and_scores_nothing():
    d = _load(DOSSIER)
    assert d['schema'] == 'product-audit-readiness-dossier/1'
    assert d['rederived_checks']['state_contract_direction_68_ok'] is True
    assert d['rederived_checks']['cycle_and_adapter_tests_ok'] is True
    assert d['rederived_checks']['adapter_seam_verdict'] == 'PASS'
    assert d['frozen_bar_or_serve_scored'] is False
    assert d['no_gate_minted'] is True


def test_state_block_and_claim_ceiling_recorded():
    state = _load(STATE)
    block = state[f'cycle_{EXECUTING}_operational_resume']
    assert block['resumed_run_id'] == RESUMED
    assert block['orchestration_failure_of_record']['classification'] == \
        'AUDIT_AGENT_FREE_USAGE_LIMIT_REACHED'
    assert state['human_gate_ready'] is False
    assert state['machine_gate_ready'] is False
    assert state['ready_for_owner_session'] is False
    assert state['packet_admitted'] is False
    assert state['continue_recommended'] is True
