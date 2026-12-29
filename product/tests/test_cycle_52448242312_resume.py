"""Operational resume 52448242312 of persisted snapshot 52444860968.

Snapshot ``4927be64`` (producer run ``52444860968``) carried two real deltas
but no report, state block, test or audit-ready manifest:

* ``product/query/counter_evidence_span.py`` removed the
  ``if d.get("counter_evidence_span"): continue`` guard from
  ``_content_rejection_sweep`` so every verified row is content-checked,
  including rows whose span record was written by an earlier stage;
* 131 tracked ``results/product/query_cache`` entries were refreshed from the
  live OpenCaseLaw API (92 added, 39 rewritten; fetched 2026-12-29T03:59Z..04:13Z)
  with no superseding cache-manifest snapshot, so
  ``cache_rewrite_attribution.py --check`` failed closed with 39 mismatches.

This resume keeps both valid deltas, finishes the interrupted live retrieval
from its own committed cache, re-freezes the cache manifest with measured
provenance, and pins the attribution/state/artifact contract fail-closed.
"""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
for _p in (str(ROOT), str(PRODUCT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from product import cache_rewrite_attribution as cra  # noqa: E402
from product.query import counter_evidence_span as ces  # noqa: E402
from product.state_contract import accepted_pointer_evidence  # noqa: E402

RUN_ID = "52448242312"
SNAPSHOT_RUN = "52444860968"
SNAPSHOT_COMMIT = "4927be649f16fb56e469525409d1aeeead57f8ee"
PREDECESSOR_SNAPSHOT = "52435642216"
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"
DIAG = (ROOT / "results" / "product" / "orchestration"
        / f"CYCLE_{RUN_ID}_resume_diagnosis.json")
AUDIT_READINESS = (ROOT / "results" / "product" / "audit_readiness"
                   / f"CYCLE_{RUN_ID}_audit_readiness.json")
REPLAY = ROOT / "results" / "product" / "live_cache_replay" / f"CYCLE_{RUN_ID}"
REPLAY_SUMMARY = REPLAY / "summary.json"
REPLAY_BUNDLE = REPLAY / "rent-default-live-cache.bundle.json"
SNAPSHOT = ROOT / "results" / "product" / f"CYCLE_{RUN_ID}_cache_manifest.json"
ATTRIBUTION = (ROOT / "results" / "product" / "cache_attribution"
               / f"CYCLE_{RUN_ID}_manifest_rewrite_attribution.json")
PREWARM = (ROOT / "results" / "product" / "regression"
           / f"CYCLE_{SNAPSHOT_RUN}_query_cache_prewarm.json")

PETTY_BUNDLE = (ROOT / "results" / "product" / "offline_slice"
                / "20261023T121518Z" / "petty-theft-dismissal.bundle.json")

SOUND_QUOTE = (
    "Subsidiairement, les 4 versements suivants pour un montant total sur le "
    "compte no; cf. art. 102 CP ; la responsabilite penale de l'entreprise "
    "selon l'art. 102 CP est subsidiaire."
)


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(ROOT), capture_output=True, text=True,
        check=True,
    ).stdout


def _synthetic_rows() -> list[dict]:
    """Two verified rows that both already carry a ``counter_evidence_span``.

    The defective row's pre-existing span record used to make
    ``_content_rejection_sweep`` skip it entirely (the removed guard).  The
    sound row must stay verified.
    """
    return [
        {
            "decision_id": "SYN_DEFECTIVE_WITH_SPAN",
            "language": "de",
            "snippet": "<mark>Selon</mark> l'art. 337 CO",
            "full_text": "",
            "regeste": "",
            "counter_status": "none",
            "counter_evidence": "<mark>Selon</mark> l'art. 337 CO",
            "counter_evidence_verified": True,
            "counter_evidence_span": {
                "selected": True, "verified": True, "stage": 2,
                "reason_code": "supported_verbatim_span",
            },
        },
        {
            "decision_id": "SYN_SOUND_WITH_SPAN",
            "language": "fr",
            "snippet": SOUND_QUOTE,
            "full_text": "",
            "regeste": "",
            "counter_status": "none",
            "counter_evidence": SOUND_QUOTE,
            "counter_evidence_verified": True,
            "counter_evidence_span": {
                "selected": True, "verified": True, "stage": 2,
                "reason_code": "supported_verbatim_span",
            },
        },
    ]


def test_snapshot_commit_contains_the_carried_work():
    files = _git("diff", "--name-only", "0d2cd3dc", SNAPSHOT_COMMIT).split()
    assert "product/query/counter_evidence_span.py" in files
    cache_files = [f for f in files
                   if f.startswith("results/product/query_cache/")]
    assert len(cache_files) == 131, len(cache_files)
    assert len(files) == 132, len(files)
    # 39 files already existed and were rewritten; 92 keys are new.
    existing = 0
    for path in cache_files:
        proc = subprocess.run(
            ["git", "cat-file", "-e", f"0d2cd3dc:{path}"],
            cwd=str(ROOT), capture_output=True,
        )
        existing += proc.returncode == 0
    assert existing == 39, existing


def test_content_sweep_no_longer_skips_rows_with_a_span_record():
    rows = _synthetic_rows()
    defective, sound = rows
    assert ces.passes_content_filter(
        defective["counter_evidence"], defective) == (False, "d3_markup_residue")
    assert ces.passes_content_filter(
        sound["counter_evidence"], sound) == (True, "")

    out = {"decisions": copy.deepcopy(rows)}
    downgrades = ces._content_rejection_sweep(out)
    assert [d["decision_id"] for d in downgrades] == [
        "SYN_DEFECTIVE_WITH_SPAN"]
    rec = downgrades[0]
    assert rec["leg"] == "incumbent_sweep"
    assert rec["reason_code"] == "d3_markup_residue"
    assert rec["defects"] == ["D3_markup_residue"]
    assert rec["before"]["counter_evidence_verified"] is True
    assert rec["after"]["counter_evidence_verified"] is False
    after_def, after_sound = out["decisions"]
    assert after_def["counter_evidence_verified"] is False
    assert after_def["counter_evidence_unevidenced"] is True
    assert after_def["counter_evidence_unevidenced_reason"] == "d3_markup_residue"
    # The row is not dropped and its map geometry is untouched.
    assert after_def["decision_id"] == "SYN_DEFECTIVE_WITH_SPAN"
    # The sound row with a span record stays verified/sound.
    assert after_sound["counter_evidence_verified"] is True
    assert after_sound.get("counter_evidence_unevidenced") is None
    # Idempotence: a second sweep changes nothing and reports no new downgrade.
    snapshot = copy.deepcopy(out)
    assert ces._content_rejection_sweep(out) == []
    assert out == snapshot


def test_shipped_no_profile_path_checks_a_span_recorded_defective_row():
    petty = _load(PETTY_BUNDLE)
    bundle = {
        "query": petty["query"],
        "provenance": {},
        "decisions": copy.deepcopy(_synthetic_rows()),
    }
    out = ces.apply_verified_span_selection(bundle)
    prov = out["provenance"]["counter_evidence_span"]
    assert prov["applied"] is False
    assert prov["reason"] == "no_frozen_anchor_profile_for_query"
    assert prov["content_filter_leg"] == "content_only_no_anchor_profile"
    by_id = {d["decision_id"]: d for d in out["decisions"]}
    assert by_id["SYN_DEFECTIVE_WITH_SPAN"]["counter_evidence_verified"] is False
    assert by_id["SYN_DEFECTIVE_WITH_SPAN"]["counter_evidence_unevidenced"] is True
    assert by_id["SYN_SOUND_WITH_SPAN"]["counter_evidence_verified"] is True
    assert "SYN_DEFECTIVE_WITH_SPAN" in prov["downgraded_ids"]
    assert "SYN_SOUND_WITH_SPAN" not in prov["downgraded_ids"]


def test_cache_manifest_refreeze_supersedes_with_measured_provenance():
    assert SNAPSHOT.is_file()
    payload = _load(SNAPSHOT)
    assert payload["schema"] == "product-cache-manifest/2"
    assert payload["run_id"] == int(RUN_ID)
    assert payload["n_entries"] == 1110
    assert payload["supersedes"]["path"] == (
        f"results/product/CYCLE_{PREDECESSOR_SNAPSHOT}_cache_manifest.json")
    assert payload["supersedes"]["n_entries"] == 1018
    drift = payload["drift_since_superseded"]
    assert len(drift) == 131
    kinds = {}
    for entry in drift:
        kinds[entry["kind"]] = kinds.get(entry["kind"], 0) + 1
        assert entry["attributed"] is True, entry
        assert entry["last_changed_commit"].startswith("4927be64"), entry
        assert "52444860968" in str(entry["last_changed_subject"])
    assert kinds == {"added_since_superseded": 92,
                     "rewritten_since_superseded": 39}
    # The snapshot in force describes the current tree byte for byte.
    tree = cra.current_tree_integrity(
        {e["path"]: e["sha256"] for e in payload["entries"]})
    assert tree["intact"], tree
    # Attribution artifact of record exists and check_all is green.
    assert ATTRIBUTION.is_file()
    code, problems = cra.check_all()
    assert code == 0 and problems == [], problems


def test_interrupted_live_retrieval_is_finished_from_its_own_committed_cache():
    assert REPLAY_SUMMARY.is_file() and REPLAY_BUNDLE.is_file()
    summary = _load(REPLAY_SUMMARY)
    assert summary["run_id"] == RUN_ID
    assert summary["resumed_interrupted_run_id"] == SNAPSHOT_RUN
    assert summary["verdict"] == "PASS"
    assert summary["n_failed_checks"] == []
    assert len(summary["checks"]) == 16
    assert all(summary["checks"].values())
    # Every retrieval byte came from the interrupted run's committed cache; no
    # network call, no cache write, and the before/after fingerprint is equal.
    net = summary["network"]
    assert net["adapter_cache_misses"] == 0
    assert net["adapter_cache_hits"] > 0
    assert net["adapter_cache_writes"] == 0
    assert net["adapter_network_calls"] == 0
    assert net["independent_cache_probe"]["n_files_touched"] == 0
    assert net["trap_probe"] == "blocked before any packet left the machine"
    # The inventory resolves all 131 cache files committed by 4927be64.
    inv = summary["interrupted_run_cache_inventory"]
    assert inv["commit"] == "4927be64"
    assert inv["n_cache_files"] == 131
    assert inv["n_search"] + inv["n_decision"] + inv["n_other"] == 131
    assert inv["missing_cache_files"] == []
    assert inv["all_status_200"] is True
    fork = summary["interrupted_run_artifact_gap"]
    assert fork["all_absent"] is True
    # Source-linked clickable output, sourced answer, clean frozen content.
    bundle = summary["bundle"]
    assert bundle["n_decisions"] == 100
    assert bundle["rows_with_xy"] == 100
    assert bundle["rows_with_source_link"] == 100
    assert bundle["n_clusters"] > 0
    assert bundle["validate_errors"] == []
    assert summary["answer"]["status"] == "ready"
    assert summary["answer"]["n_cited"] > 0
    span = summary["counter_evidence_span"]
    assert span["applied"] is True
    assert span["n_verified_defective"] == 0
    assert span["defect_histogram"] == {
        "D1_empty_evidence": 0, "D2_letterhead_zone": 0,
        "D3_markup_residue": 0, "D4_language_marker_mismatch": 0,
    }
    assert span["downgraded_ids"] == ["bger_4A_747_2012"]
    assert span["verified_ids"] == [
        "bger_4A_442_2025", "bge_121 III 156", "bge_117 II 415"]
    assert summary["page_contract"]["ok"] is True
    # The bundle on disk is the one the summary hashes.
    digest = hashlib.sha256(REPLAY_BUNDLE.read_bytes()).hexdigest()
    assert digest == bundle["sha256"]


def test_added_cache_entries_are_measured_and_live_checked():
    assert PREWARM.is_file(), PREWARM
    payload = _load(PREWARM)
    assert payload["schema"] == "product-query-cache-prewarm/1"
    assert payload["run_id"] == int(SNAPSHOT_RUN)
    assert payload["base_commit"] == "0d2cd3dc"
    assert payload["head_commit"] == "4927be64"
    assert payload["n_added"] == 92
    assert payload["n_cache_after"] == 1110
    assert len(payload["entries"]) == 92
    assert all(e["status"] == 200 for e in payload["entries"])
    assert sum(payload["partition_by_api_path"].values()) == 92
    live = payload["live_verification"]
    assert live["requested"] is True
    assert (live["n_byte_identical"] + live["n_drifted"]
            + live["n_unreachable"] == 92)


def test_state_attribution_and_posture_stay_fail_closed():
    st = _load(STATE)
    assert st["direction_version"] == 68
    assert isinstance(st["current_cycle_run_id"], int)
    assert st["current_cycle_run_id"] == int(RUN_ID)
    for key, expected in (
        ("continue_recommended", True),
        ("human_gate_ready", False),
        ("machine_gate_ready", False),
        ("packet_admitted", False),
        ("ready_for_owner_session", False),
    ):
        assert st[key] is expected, (key, st[key])
    assert st.get("owner_decision_required", False) is False

    blk = st[f"cycle_{RUN_ID}_operational_resume"]
    assert blk["run_id"] == int(RUN_ID)
    assert blk["resumed_snapshot"]["run_id"] == int(SNAPSHOT_RUN)
    assert blk["resumed_snapshot"]["commit"].startswith("4927be64")
    assert "UNADJUDICATED" in blk["adjudication"]
    assert blk["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session", "owner_decision_required"):
        assert blk[flag] is False
    assert blk["report"] == f"reports/product/CYCLE_{RUN_ID}.md"
    assert blk["audit_readiness"] == (
        f"results/product/audit_readiness/CYCLE_{RUN_ID}_audit_readiness.json")
    assert blk["orchestration_diagnosis"] == (
        f"results/product/orchestration/CYCLE_{RUN_ID}_resume_diagnosis.json")
    for rel in (blk["report"], blk["audit_readiness"],
                blk["orchestration_diagnosis"], blk["cycle_test"]):
        assert (ROOT / rel).is_file(), rel

    carried = st[f"cycle_{SNAPSHOT_RUN}_counter_sweep_cache_refresh"]
    assert carried["run_id"] == int(SNAPSHOT_RUN)
    assert carried["commit"].startswith("4927be64")
    assert carried["adjudication"].startswith("UNADJUDICATED")
    assert carried["report"] == f"reports/product/CYCLE_{RUN_ID}.md"
    assert carried["superseding_cache_manifest"] == (
        f"results/product/CYCLE_{RUN_ID}_cache_manifest.json")

    hist = {str(r.get("run_id")): r for r in st.get("run_history") or []}
    for run in (SNAPSHOT_RUN, RUN_ID):
        assert run in hist, run
        assert "PASS" not in str(hist[run].get("audit_gate") or "").upper()

    # Accepted pointer unchanged and valid on both halves.
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"].startswith("7be4480e")
    ev = accepted_pointer_evidence(st, ROOT)
    assert ev["problems"] == []


def test_report_dossier_and_no_self_minted_audit_artifacts():
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    assert RUN_ID in text and SNAPSHOT_RUN in text
    assert "UNADJUDICATED" in text
    assert "human_gate_ready=false" in text
    assert "continue_recommended=true" in text

    diag = _load(DIAG)
    assert diag["run_id"] == RUN_ID
    assert diag["resumed_run_id"] == SNAPSHOT_RUN
    assert diag["direction_version"] == 68
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["adjudication"]["gate_file_present"] is False
    assert diag["orchestration"]["mechanism"]["mechanism_unobserved"] is True
    assert diag["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert diag["durable_delta"]["changed_files"] == 132

    art = _load(AUDIT_READINESS)
    assert art["run_id"] == RUN_ID
    assert art["resumed_run_id"] == SNAPSHOT_RUN
    assert art["direction_version"] == 68
    assert art["overall_status"] == "PASS"
    assert art["failed_checks"] == []
    checks = {c["id"]: c for c in art["checks"]}
    for required in ("state_contract", "posture", "resumed_diagnosis",
                     "historical_integrity", "cache_provenance",
                     "live_cache_replay", "verification", "cycle_test",
                     "audit_artifact_ownership"):
        assert required in checks, required
        assert checks[required]["status"] == "PASS", (required, checks[required])

    for run in (SNAPSHOT_RUN, RUN_ID):
        assert not (ROOT / "results" / "audit" / "product"
                    / f"CYCLE_{run}_GATE.json").exists()
        assert not (ROOT / "reports" / "audit" / "product"
                    / f"CYCLE_{run}.md").exists()
