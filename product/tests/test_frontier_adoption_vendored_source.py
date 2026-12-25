"""The adoption decision must stay reachable after the workflow mount leaves.

Factory-wide requirement 18 says the mount ``/tmp/lex_accepted/frontier`` is
populated only for teams whose portfolio ``status`` is ``RUN`` at dispatch
time, while requirements 13/15/22 require an ACCEPTED charter to move off
``RUN`` in the same cycle that records the outcome.  A ledger that can only
read the mount therefore goes red for complying with the stop contract: the
three handoff claims in ``product/cycle_verify.py`` were FAILing on this tree
with no product defect behind them (run 51697308060 diagnosis,
``results/product/orchestration/CYCLE_51697308060_resume_diagnosis.json``).

These tests pin the fix and its fail-closed edges:

* the mirror is the ACCEPTED branch's own bytes, sha256-verified per file;
* an absent workflow mount still reaches a real decision on those bytes;
* an explicit non-workflow mount path still fails closed (unchanged);
* a tampered mirror fails closed to ``DECISION_NOT_REACHABLE``;
* the decision numbers stay copied from the team's contract, never typed.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import frontier_recall_adoption as a  # noqa: E402
from product import vendor_frontier_accepted_source as v  # noqa: E402

MIRROR = REPO_ROOT / "results" / "product" / "frontier_verdicts" / \
    "frontier_query_concept_recall_accepted_source"


def test_the_vendored_accepted_source_verifies_against_its_own_manifest():
    res = v.verify(MIRROR)
    assert res["ok"], res["failures"]
    assert res["n_files"] >= 4, "contract, contract check, harness and state at minimum"
    man = json.loads((MIRROR / "MANIFEST.json").read_text(encoding="utf-8"))
    assert man["accepted_ref"] == f"origin/lab/frontier/{a.TEAM}"
    assert len(man["accepted_commit"]) == 40
    for rel, meta in man["files"].items():
        data = (MIRROR / rel).read_bytes()
        assert hashlib.sha256(data).hexdigest() == meta["sha256"], rel
        assert len(data) == meta["bytes"], rel


def test_an_absent_workflow_mount_still_reaches_a_real_decision(monkeypatch, tmp_path):
    monkeypatch.setattr(a, "DEFAULT_MOUNT", tmp_path / "never-mounted")
    rec = a.inspect()
    assert rec["mount_present"] is False
    assert rec["decision_source"] == "vendored_accepted_branch"
    assert rec["decision"] in ("ADOPT", "DECLINE")
    assert rec["failures"] == []
    assert rec["vendored_source"]["accepted_commit"]
    # the record never pretends the workflow mount was there
    assert rec["mount_path"] == str(tmp_path / "never-mounted")


def test_an_explicit_non_workflow_mount_path_still_fails_closed(tmp_path):
    """A caller-specified mount is NOT silently upgraded to the mirror."""
    rec = a.inspect(tmp_path / "some-other-path")
    assert rec["mount_present"] is False
    assert rec["decision"] == "DECISION_NOT_REACHABLE"
    assert rec.get("decision_source") is None
    assert rec["reason"]


def test_a_tampered_mirror_fails_closed(tmp_path, monkeypatch):
    """A mirror that does not re-hash is worth nothing: fail closed."""
    bad = tmp_path / "mirror"
    import shutil
    shutil.copytree(MIRROR, bad)
    contract = bad / a.CONTRACT_REL
    contract.write_text(contract.read_text(encoding="utf-8").replace(
        '"item_disposition"', '"item_disposition_tampered'), encoding="utf-8")
    monkeypatch.setattr(v, "MANIFEST", bad / "MANIFEST.json")
    res = v.verify(bad)
    assert res["ok"] is False and any("mismatch" in f for f in res["failures"])

    monkeypatch.setattr(a, "DEFAULT_MOUNT", tmp_path / "never-mounted")
    rec = a.inspect()
    assert rec["decision"] == "DECISION_NOT_REACHABLE"
    assert rec["failures"]


def test_a_missing_manifest_also_fails_closed(tmp_path, monkeypatch):
    (tmp_path / "empty").mkdir()
    monkeypatch.setattr(v, "MANIFEST", tmp_path / "empty" / "MANIFEST.json")
    monkeypatch.setattr(a, "DEFAULT_MOUNT", tmp_path / "never-mounted")
    rec = a.inspect()
    assert rec["decision"] == "DECISION_NOT_REACHABLE"
    assert rec["vendored_source_check"]["failures"]


def test_the_committed_adoption_record_matches_a_fresh_read():
    """The ledger's own claim: committed record == re-derived decision."""
    art = REPO_ROOT / "results" / "product" / "frontier_verdicts" / \
        "frontier-query-concept-recall_adoption_39179862363.json"
    committed = json.loads(art.read_text(encoding="utf-8"))
    live = a.inspect()
    assert live["decision"] == committed["decision"]
    assert live["numbers_from_contract"] == committed["numbers_from_contract"]
    assert live["decline_reasons"] or live["decision"] == "ADOPT"


def test_the_decline_reason_numbers_come_from_the_contract_bytes():
    """Nothing in the reason is typed: re-read the contract itself."""
    live = a.inspect()
    if live["decision"] != "DECLINE":
        pytest.skip("decision not DECLINE in this environment")
    contract = json.loads((Path(live["source_path"]) / a.CONTRACT_REL)
                          .read_text(encoding="utf-8"))
    n = live["numbers_from_contract"]
    assert n["improved_fr_it_cells"] == contract["measured_outcome"]["improved_fr_it_cells"]
    assert n["n_calls_over_per_search_budget"] == \
        contract["runtime_cost"]["retrieval_cost"]["n_calls_over_per_search_budget"]
    assert n["bar_reachable_at_all"] == contract["structural_finding"]["bar_reachable_at_all"]
    assert "0 of" in live["decline_reasons"][0]


def test_the_mirror_carries_the_independent_audit_gates_of_the_accepted_branch():
    gates = sorted((MIRROR / f"results/audit/frontier/{a.TEAM}")
                   .glob("CYCLE_*_GATE.json")) if \
        (MIRROR / f"results/audit/frontier/{a.TEAM}").is_dir() else []
    assert gates, "the accepted branch's gates must be mirrored with the contract"
    live = a.inspect()
    gate = live.get("accepted_audit_gate") or {}
    assert gate.get("gate") in ("PASS", "REVISE", "BLOCKED")
    assert gate.get("file")


def test_the_cli_still_exits_nonzero_on_a_bogus_mount(tmp_path):
    out = subprocess.run(  # noqa: S603
        [sys.executable, "product/frontier_recall_adoption.py",
         "--mount", str(tmp_path / "nope")],
        cwd=REPO_ROOT, capture_output=True, text=True, timeout=300, check=False,
    )
    assert out.returncode != 0
    assert json.loads(out.stdout)["decision"] == "DECISION_NOT_REACHABLE"
