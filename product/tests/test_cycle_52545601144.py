"""Operational resume 52545601144: fix the fresh-runner validation failure.

Run 52542061167 preserved a 16-file durable delta over the accepted base
(35ebf5cc) and then failed in the independent-audit step after 16.0 s (exit 1,
logs HTTP 403, no quantum expired, no gate written).  This resume preserves
that snapshot and its counter-authority emphasis deliverable, records the
orchestration facts for 52542061167, and repairs a reproducible *validation*
failure on the same lineage:

    fresh runner, no ~/.local/lib/pythonX.Y/site-packages at startup
    -> core-lane.yml installs nothing
    -> bootstrap_query_env.sh installs pinned wheels into the user site
       (pip --user), but Python had never added that directory to sys.path
    -> in-process query_env.probe() still reports numpy/sklearn/pytest missing
    -> audit_readiness.runtime_preflight FAILs and query_env.ensure() cannot
       self-heal the pytest conftest, so the audit job dies before a gate.

``query_env.refresh_site_paths()`` re-registers the newly created user site
after bootstrap; ``ensure()`` and ``check_runtime_preflight()`` both call it.
The failure class is reproduced offline with an isolated PYTHONUSERBASE and a
discrimination control (without refresh, probe stays missing; with refresh,
probe sees the installed stubs), so the test needs no network or paid API.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "52545601144"
RESUMED_RUN_ID = "52542061167"
SNAPSHOT_HEAD = "032d26764d3192382418d47b3c952b80e42b7141"
ACCEPTED_BASE_HEAD = "35ebf5ccecab69e54f681d18d72d0ea02ed44f26"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_run_jobs_raw.json"
STEP_DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_audit_step_diagnosis.json"
RESUME_DIAG = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_resume_diagnosis.json"
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"
NODE = shutil.which("node")
PROBE = ROOT / "product" / "counter_emphasis_probe.js"
PAGE = ROOT / "product" / "verify_query_page.js"
FIXTURE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
PROBE_ARTIFACT = (ROOT / "results" / "product" / "counter_emphasis"
                  / "CYCLE_52540242012.json")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_fresh_runner_user_site_refresh_reproduces_defect_and_fix():
    """Isolated PYTHONUSERBASE: bootstrap-created user site needs site refresh.

    The control (probe before refresh) MUST fail; the fix (probe after
    refresh_site_paths) MUST pass.  Stub modules stand in for the pinned wheels
    so this is deterministic and offline.
    """
    code = r"""
import json, os, sys
sys.path.insert(0, '.')
from product import query_env
before = query_env.probe()
user = os.path.join(os.environ['PYTHONUSERBASE'], 'lib',
                    'python%d.%d' % sys.version_info[:2], 'site-packages')
assert not os.path.isdir(user), 'fresh-runner user site must start absent'
os.makedirs(user)
for mod, ver in (('numpy', query_env.PINNED['numpy']),
                 ('sklearn', query_env.PINNED['sklearn']),
                 ('pytest', query_env.PINNED['pytest'])):
    d = os.path.join(user, mod)
    os.makedirs(d)
    with open(os.path.join(d, '__init__.py'), 'w') as fh:
        fh.write('__version__ = %r\n' % ver)
control = query_env.probe()
assert not control['ok'] and set(control['missing']) == {'numpy', 'sklearn'}
query_env.refresh_site_paths()
after = query_env.probe()
print(json.dumps({'before': before['missing'],
                  'control': control['missing'],
                  'after': after['missing'],
                  'after_ok': after['ok'],
                  'versions': after['installed'],
                  'pytest': query_env.installed_version('pytest')}))
"""
    with tempfile.TemporaryDirectory(prefix="lex_fresh_user_") as td:
        env = dict(os.environ)
        env["PYTHONUSERBASE"] = td
        env.pop("PYTHONNOUSERSITE", None)
        p = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT),
                           env=env, capture_output=True, text=True, timeout=90)
        assert p.returncode == 0, (p.stdout, p.stderr)
        result = json.loads(p.stdout.strip().splitlines()[-1])
        assert set(result["before"]) == {"numpy", "sklearn"}
        assert set(result["control"]) == {"numpy", "sklearn"}
        assert result["after_ok"] is True
        assert result["after"] == []
        assert result["versions"] == {"numpy": "2.5.4", "sklearn": "1.9.1"}
        assert result["pytest"] == "9.1.1"


def test_runtime_preflight_self_heals_fresh_user_site():
    """End-to-end preflight check with an isolated fresh user site, offline.

    ``_run`` is replaced by a local stub bootstrap that creates the pinned
    modules in the user site (no PyPI call), so this proves the actual
    ``check_runtime_preflight`` path passes after the fix on the exact state
    that failed on the fresh runner: no user-site directory at startup.
    """
    code = r"""
import json, os, sys
sys.path.insert(0, '.')
from product import query_env, audit_readiness
user = os.path.join(os.environ['PYTHONUSERBASE'], 'lib',
                    'python%d.%d' % sys.version_info[:2], 'site-packages')
assert not os.path.isdir(user)
def fake_bootstrap(cmd, timeout=600):
    os.makedirs(user)
    for mod, ver in (('numpy', query_env.PINNED['numpy']),
                     ('sklearn', query_env.PINNED['sklearn']),
                     ('pytest', query_env.PINNED['pytest'])):
        d = os.path.join(user, mod)
        os.makedirs(d)
        with open(os.path.join(d, '__init__.py'), 'w') as fh:
            fh.write('__version__ = %r\n' % ver)
    return {'command': ' '.join(cmd), 'exit_code': 0, 'seconds': 0.0,
            'stdout_tail': '', 'stderr_tail': '', 'timed_out': False}
audit_readiness._run = fake_bootstrap
rec = audit_readiness.check_runtime_preflight(auto_bootstrap=True)
print(json.dumps({'status': rec['status'],
                  'before_ok': rec['detail']['before']['ok'],
                  'after_ok': rec['detail']['after']['ok'],
                  'after_missing': rec['detail']['after']['missing'],
                  'pytest': rec['detail']['after']['pytest']}))
"""
    with tempfile.TemporaryDirectory(prefix="lex_preflight_") as td:
        env = dict(os.environ)
        env["PYTHONUSERBASE"] = td
        env.pop("PYTHONNOUSERSITE", None)
        p = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT),
                           env=env, capture_output=True, text=True, timeout=90)
        assert p.returncode == 0, (p.stdout, p.stderr)
        rec = json.loads(p.stdout.strip().splitlines()[-1])
        assert rec["before_ok"] is False
        assert rec["after_ok"] is True
        assert rec["after_missing"] == []
        assert rec["pytest"] == "9.1.1"
        assert rec["status"] == "PASS"


def test_bootstrap_consumers_invoke_refresh():
    """Both self-heal entry points must re-register site paths after install."""
    qe = (ROOT / "product" / "query_env.py").read_text(encoding="utf-8")
    ar = (ROOT / "product" / "audit_readiness.py").read_text(encoding="utf-8")
    ensure = qe.split("def ensure(", 1)[1].split("def requirements_pins", 1)[0]
    preflight = ar.split("def check_runtime_preflight(", 1)[1].split(
        "def check_cycle_test(", 1)[0]
    assert "refresh_site_paths()" in ensure
    assert "query_env.refresh_site_paths()" in preflight
    # Refresh must happen AFTER the bootstrap command, not before it.
    assert preflight.index('"product/bootstrap_query_env.sh"') < preflight.index(
        "query_env.refresh_site_paths()")


def test_orchestration_of_52542061167_and_durable_delta():
    step = _load(STEP_DIAG)
    assert step["run_id"] == RESUMED_RUN_ID
    assert step["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert step["team"]["conclusion"] == "success"
    assert step["team"]["team_snapshot_persisted"] is True
    assert step["team"]["producer_state_validation_step_conclusion"] == "success"
    assert step["team"]["write_scope_step_conclusion"] == "success"
    assert step["audit"]["failed_step"] == "Independent audit"
    assert step["audit"]["independent_audit_step_seconds"] == 16.0
    assert step["audit"]["gate_file_written"] is False
    assert step["mechanism"]["status"] == "UNOBSERVED"
    assert step["mechanism"]["logs_endpoint_status"] == 403
    assert step["mechanism"]["quantum_expired"] is False
    assert step["mechanism"]["exit_code"] == 1
    raw = _load(RAW)
    assert raw["logs_endpoint_status"] == 403
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    diag = _load(RESUME_DIAG)
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["orchestration"]["classification"] == step["classification"]
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == ACCEPTED_BASE_HEAD
    assert delta["changed_files"] == 16
    assert "product/audit_readiness.py" in delta["changed_paths_sample"]
    assert "product/counter_emphasis_probe.js" in delta["changed_paths_sample"]
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["accepted"] is False


def test_audit_readiness_profile_is_registered_and_fast_dossier_passes():
    from product import audit_readiness

    prof = audit_readiness.select_profile(EXECUTING_RUN_ID)
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["cycle_test"] == "product/tests/test_cycle_52545601144.py"
    assert prof["state_block"] == "cycle_52545601144_operational_resume"
    assert prof["mechanism_kind"] == "unobserved_raw"
    assert prof["changed_files"] == 16
    with tempfile.TemporaryDirectory(prefix="lex_readiness_") as td:
        out = Path(td) / "dossier.json"
        code = (
            "import json,sys; sys.path.insert(0,'.');"
            "from product import audit_readiness as a;"
            "r=a.run(sys.argv[1], include_tests=False, include_smoke=False);"
            "open(sys.argv[2],'w').write(json.dumps(r))"
        )
        p = subprocess.run([sys.executable, "-c", code, EXECUTING_RUN_ID,
                            str(out)], cwd=str(ROOT), capture_output=True,
                           text=True, timeout=180)
        assert p.returncode == 0, (p.stdout, p.stderr)
        rec = _load(out)
        # Fast mode deliberately skips the two slow re-runs; it must report
        # PARTIAL honestly (never PASS) with zero failed checks.
        assert rec["overall_status"] == "PARTIAL", rec["failed_checks"]
        assert rec["failed_checks"] == []
        assert set(rec["skipped_checks"]) == {
            "cycle_test", "progressive_smoke", "mvp_core_tests"}


def test_snapshot_deliverable_reproduces():
    """The preserved emphasis toggle still reproduces on its own bytes."""
    assert NODE is not None
    with tempfile.TemporaryDirectory(prefix="lex_emphasis_") as td:
        out = Path(td) / "probe.json"
        p = subprocess.run(
            [NODE, str(PROBE), str(FIXTURE), "--run-id", "CYCLE_52545601144",
             "--out", str(out)], cwd=str(ROOT), capture_output=True, text=True,
            timeout=120,
        )
        assert p.returncode == 0, (p.stdout, p.stderr)
        fresh = _load(out)
        committed = _load(PROBE_ARTIFACT)
        assert fresh["failed_invariants"] == []
        assert all(fresh["invariants"].values())
        assert {k: v for k, v in fresh["invariants"].items()} == {
            k: v for k, v in committed["invariants"].items()}
        page = subprocess.run([NODE, str(PAGE), str(FIXTURE)], cwd=str(ROOT),
                              capture_output=True, text=True, timeout=120)
        assert page.returncode == 0, (page.stdout, page.stderr)
        assert "PASS" in (page.stdout + page.stderr)


def test_state_and_report_are_audit_ready_fail_closed():
    from product.state_contract import accepted_pointer_evidence

    st = _load(STATE)
    assert st["direction_version"] == 68
    assert st["cycle_status"] not in ("", "INITIALIZED", None)
    assert int(st["current_cycle_run_id"]) == int(EXECUTING_RUN_ID)
    blk = st["cycle_52545601144_operational_resume"]
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["snapshot_run_id"] == int(RESUMED_RUN_ID)
    assert blk["status"] == "COMPLETE"
    assert st["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session"):
        assert st[flag] is False, flag
    for flag in ("owner_decision_required", "frozen_bars_met"):
        assert blk["posture"][flag] is False, flag
    ptr = accepted_pointer_evidence(st, ROOT)
    assert ptr["problems"] == []
    assert ptr["accepted_run_id"] == "CYCLE_40284658455"
    assert ptr["accepted_commit"].startswith("7be4480e")
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert "refresh_site_paths" in text
    assert "UNADJUDICATED" in text
    assert not (ROOT / f"results/audit/product/CYCLE_{EXECUTING_RUN_ID}_GATE.json").exists()
