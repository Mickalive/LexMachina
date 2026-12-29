#!/usr/bin/env python3
"""Operational-resume verification for run 52473360388 of snapshot 52466638774.

Run 52466638774's team step 'Run lane cycle' failed after 2705.0 s (quantum
2700 s; exit code unobserved because job logs are 403), so steps 7/9 and the
audit/integrate jobs were skipped and the `if: always()` persist step published
the producer snapshot e6c26c9a. This module pins the observable facts of that
orchestration failure, verifies the durable work preserved in the snapshot,
and pins the two new requirement-39 validation mechanisms shipped in it:

* `product/frontier_recall_adoption.py::_inspect_from_accepted_branch`
  (sha-pinned accepted-branch fallback when the workflow mount is absent);
* `product/cycle_verify.py::check_counter_instability_disclosure`
  (on-demand fetch of a shallow-clone pin object).

Every control is deterministic, offline and writes nothing into tracked paths.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import cycle_verify, frontier_recall_adoption as fra  # noqa: E402
from product.audit_step_diagnosis import classify  # noqa: E402
from product.live_slice_stage_amendment import ARTIFACT, build as build_amendment  # noqa: E402
from product.query.bundle import validate_bundle  # noqa: E402

RESUME_RUN = "52473360388"
FAILED_RUN = "52466638774"
SNAPSHOT_SHA = "e6c26c9af0648ebfd3f88f7a65ad067b7ef0f021"
ACCEPTED_BASE = "35ebf5ccecab69e54f681d18d72d0ea02ed44f26"


def _json(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


# ------------------------------------------------------ orchestration facts --

def test_run_52466638774_failure_is_classified_from_public_job_record():
    raw = _json(f"results/product/orchestration/CYCLE_{FAILED_RUN}_team_step_raw.json")
    diag = classify(raw)
    assert diag["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert diag["team"]["failed_step"] == "Run lane cycle"
    assert diag["team"]["failed_step_seconds"] == 2705.0
    assert diag["team"]["team_snapshot_persisted"] is True
    assert diag["team"]["producer_state_validation_ran"] is False
    assert diag["team"]["write_scope_step_ran"] is False
    assert diag["audit"]["conclusion"] == "skipped"
    assert diag["audit"]["gate_file_written"] is False
    assert diag["integrate"]["conclusion"] == "skipped"
    assert diag["mechanism"]["logs_available"] is False
    assert diag["mechanism"]["exit_code"] is None


def test_resume_diagnosis_proves_committed_delta_and_unadjudicated_status():
    d = _json(f"results/product/orchestration/CYCLE_{FAILED_RUN}_resume_diagnosis.json")
    assert d["orchestration"]["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    delta = d["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_SHA
    assert delta["predecessor_head"] == ACCEPTED_BASE
    assert delta["changed_files"] == 21
    adjud = d["adjudication"]
    assert adjud["status"] == "UNADJUDICATED"
    assert adjud["accepted"] is False
    assert adjud["audit"]["gate_file_present"] is False
    assert adjud["product_defect"] is False


def test_snapshot_added_no_producer_minted_gate_or_report():
    out = subprocess.run(  # noqa: S603
        ["git", "-C", str(ROOT), "diff", "--name-only", ACCEPTED_BASE, SNAPSHOT_SHA],
        capture_output=True, text=True, timeout=60, check=True)
    changed = set(out.stdout.splitlines())
    assert any(p.startswith("results/product/live_slice/52466638774") for p in changed)
    assert not any(p.startswith("results/audit/") for p in changed)
    assert not any(p.startswith("reports/audit/") for p in changed)
    assert f"results/product/live_slice/{FAILED_RUN}.json" in changed
    assert "product/frontier_recall_adoption.py" in changed
    assert "product/cycle_verify.py" in changed


# --------------------------------------------------- preserved slice work ---

def test_preserved_live_slice_52466638774_is_a_valid_full_chain():
    summary = _json(f"results/product/live_slice/{FAILED_RUN}.json")
    bundle = _json(f"results/product/live_slice/{FAILED_RUN}_bundle.json")
    assert summary["verdict"] == "PASS"
    assert summary["mode"] == "full_chain"
    assert all(summary["stages_executed"].values())
    assert summary["answer"]["status"] == "ready"
    assert summary["answer"]["n_cited"] == len(summary["answer"]["cited_ids"]) == 5
    assert summary["counters"]["counter_authorities"] == 14
    assert summary["map"]["n_decisions"] == len(bundle["decisions"]) == 158
    assert summary["page_contract"]["ok"] is True
    assert validate_bundle(bundle) == []
    # Citation-outgoing pointer rows carry canonical_url rather than source_url;
    # every mapped decision still has coordinates and a resolvable source link.
    assert all(row.get("x") is not None and row.get("y") is not None
               and (row.get("source_url") or row.get("canonical_url"))
               for row in bundle["decisions"])


def test_stage_disclosure_amendment_matches_fresh_recomputation():
    live = build_amendment()
    assert live["failures"] == []
    committed = _json(str(ARTIFACT.relative_to(ROOT)))
    assert json.dumps(committed["records"], sort_keys=True) == json.dumps(
        live["records"], sort_keys=True)
    row = next(r for r in live["records"] if r.get("run_id") == FAILED_RUN)
    assert row["effective_verdict"] == "PASS"
    assert row["agrees_with_its_own_bytes"] is True


# ---------------------------- accepted-branch fallback (requirement 39) -----

def test_default_mount_inspect_still_fails_closed_without_fallback(tmp_path):
    """Discrimination control: the fallback must NOT be the default behaviour."""
    rec = fra.inspect(tmp_path / "absent-mount")
    assert rec["decision"] == "DECISION_NOT_REACHABLE"
    assert rec["mount_present"] is False
    assert "source_surface" not in rec


def test_accepted_branch_fallback_refuses_a_contract_pin_mismatch(
        tmp_path, monkeypatch):
    monkeypatch.setattr(fra, "_ensure_accepted_ref", lambda: "origin/lab/frontier/test")
    dest_contract = b'{"mismatched": true}\n'

    def _fake_materialize(ref, dest):
        path = dest / fra.CONTRACT_REL
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(dest_contract)
        return "a" * 40

    monkeypatch.setattr(fra, "_materialize_accepted_branch", _fake_materialize)
    monkeypatch.setattr(fra, "_committed_contract_pin", lambda: "0" * 64)
    rec = fra._inspect_from_accepted_branch(tmp_path / "absent-mount")
    assert rec is not None
    assert rec["decision"] == "DECISION_NOT_REACHABLE"
    assert rec["source_surface"] == "accepted_branch"
    assert rec["contract_sha256_matches_committed_pin"] is False
    assert "does not match" in rec["reason"]


def test_accepted_branch_fallback_uses_identical_decision_logic_when_pin_matches(
        tmp_path, monkeypatch):
    contract_bytes = b'{"pinned-contract": true}\n'
    pin = hashlib.sha256(contract_bytes).hexdigest()
    monkeypatch.setattr(fra, "_ensure_accepted_ref", lambda: "origin/lab/frontier/test")
    monkeypatch.setattr(fra, "_committed_contract_pin", lambda: pin)
    seen: list[bytes] = []

    def _fake_materialize(ref, dest):
        path = dest / fra.CONTRACT_REL
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contract_bytes)
        return "b" * 40

    def _fake_inspect_mount(mount):
        seen.append((Path(mount) / fra.CONTRACT_REL).read_bytes())
        return {"decision": "DECLINE", "decline_reasons": ["measured reason"],
                "numbers_from_contract": {"improved_fr_it_cells": 0}}

    monkeypatch.setattr(fra, "_materialize_accepted_branch", _fake_materialize)
    monkeypatch.setattr(fra, "_inspect_mount", _fake_inspect_mount)
    rec = fra._inspect_from_accepted_branch(tmp_path / "absent-mount")
    assert rec is not None
    assert rec["decision"] == "DECLINE"
    assert rec["decline_reasons"] == ["measured reason"]
    assert rec["source_surface"] == "accepted_branch"
    assert rec["source_commit"] == "b" * 40
    assert rec["mount_present"] is False
    assert rec["mount_git_head"] is None
    assert rec["contract_sha256_matches_committed_pin"] is True
    assert seen == [contract_bytes]


def test_cycle_verify_handoffs_read_the_accepted_branch_surface():
    src = Path(cycle_verify.__file__).read_text(encoding="utf-8")
    assert "inspect(accepted_branch_fallback=True)" in src
    assert "source_surface" in src
    rows = cycle_verify.check_v57_handoffs()
    assert rows and all(r["status"] == "PASS" for r in rows), rows


def test_cycle_verify_pin_fetch_recovery_and_current_guards():
    src = Path(cycle_verify.__file__).read_text(encoding="utf-8")
    assert '"fetch", "--depth=1", "origin",' in src
    assert "fetched_on_demand" in src
    rows = cycle_verify.check_counter_instability_disclosure()
    assert rows and all(r["status"] == "PASS" for r in rows), rows


# ------------------------------------------------------------ state posture --

def test_state_posture_stays_fail_closed_and_accepted_head_unmoved():
    s = _json("state/product.json")
    assert s["direction_version"] == 68
    assert s["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session"):
        assert s[flag] is False
    assert s["accepted_run_id"] == "CYCLE_40284658455"
    assert s["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
