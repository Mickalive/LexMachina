#!/usr/bin/env python3
"""Additive state update for run 48929894879.

v68 FAST-MVP PIVOT cycle: multilingual per-language merge-burial benchmark on
the frozen 24-cell cache. Same contract as the prior state-update scripts:

  * appends this run's refs to BOTH state files, each only once its file exists
    on disk, so every evidence_ref resolves; re-derives evidence_refs_n;
  * adds `fast_mvp_multilingual_merge_burial_48929894879`,
    `reused_tests_multiling_prov_48929894879` and
    `state_update_48929894879` blocks to BOTH files;
  * advances cycle_status/audit_status/github_run/proposed_run_id and archives
    the prior next_recommendation;
  * removes no key, no ref, no prior block;
  * does NOT change accepted_run_id (40258497460) or direction_version (68):
    this run is PENDING_INDEPENDENT_AUDIT / accepted_as_evidence=false.

Idempotent. Run twice: the second pass indexes the state-integrity artifact
once the gate has written it (a ref is only added when its file exists).

Run: python evaluation/state_update_48929894879.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT_STATE = REPO / "state" / "evaluation.json"
LANE_STATE = REPO / "evaluation" / "state" / "evaluation.json"
RUN = 48929894879
ACCEPTED_RUN_ID = 40258497460
PRODUCT_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"


def sha256(rel: str) -> str | None:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


HYP_REL = ("evaluation/FAST_MVP_MULTILINGUAL_MERGE_BURIAL_48929894879_"
           "HYPOTHESIS_V1.json")
FRZ_REL = ("evaluation/FAST_MVP_MULTILINGUAL_MERGE_BURIAL_48929894879_"
           "FREEZE_V1.json")
INSTR_REL = "evaluation/fast_mvp_multilingual_merge_burial_benchmark.py"
TEST_REL = ("tests/evaluation/"
            "test_fast_mvp_multilingual_merge_burial_benchmark.py")
RESULT_REL = ("results/evaluation/fast_mvp_multilingual_merge_burial_benchmark/"
              "48929894879.json")
REPORT_REL = ("reports/evaluation/"
              "FAST_MVP_MULTILINGUAL_MERGE_BURIAL_48929894879.md")
REUSE_RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_48929894879.py"
REUSE_REL = ("results/evaluation/orchestration/"
             "48929894879_reused_tests_multiling_prov.json")
ML_SHIM_REL = ("results/evaluation/orchestration/"
               "48929894879_multiling_prov_pytest_shim.json")
FM_SHIM_REL = ("results/evaluation/orchestration/"
               "48929894879_fast_mvp_pytest_shim.json")
REEXEC_REL = ("results/evaluation/disclosure_provenance_crosscheck/"
              "48929894879_local_reexec.json")
STATE_UPDATE_REL = "evaluation/state_update_48929894879.py"
GATE_REL = "results/evaluation/state_integrity_gate/48929894879.json"

NEW_REFS = [HYP_REL, FRZ_REL, INSTR_REL, TEST_REL, RESULT_REL, REPORT_REL,
            REUSE_RUNNER_REL, REUSE_REL, ML_SHIM_REL, FM_SHIM_REL, REEXEC_REL,
            STATE_UPDATE_REL, GATE_REL]

BENCH_BLOCK = {
    "schema": "lex-evaluation-fast-mvp-multilingual-merge-burial-state/1",
    "lane": "evaluation",
    "run_id": RUN,
    "claim_bearing_run": RUN,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "product_mount": "/tmp/lex_accepted/product",
    "product_mount_head": PRODUCT_MOUNT_HEAD,
    "what": (
        "v68 PIVOT_WITHIN_MISSION requested by accepted cycle 48875118218: "
        "move the FR/DE/IT counter-authority coverage claim to the frozen "
        "24-cell retrieval cache and measure, per (question, language), whether "
        "the SHIPPED merged+user-query composition buries known counter "
        "authority that the dedicated counter pass reached in that same "
        "language. The frozen verdict scores ONLY this per-language composition "
        "regression; absolute per-language reach is republished read-only."),
    "hypothesis": {"path": HYP_REL, "sha256": sha256(HYP_REL)},
    "freeze_record": {"path": FRZ_REL, "sha256": sha256(FRZ_REL)},
    "instrument": {"path": INSTR_REL, "sha256": sha256(INSTR_REL)},
    "contract_test": {"path": TEST_REL, "sha256": sha256(TEST_REL)},
    "result": {"path": RESULT_REL, "sha256": sha256(RESULT_REL)},
    "report": {"path": REPORT_REL, "sha256": sha256(REPORT_REL)},
    "verdict": "MERGED_BUNDLE_BURIES_PER_LANGUAGE_COUNTER_AUTHORITY",
    "exit_code": 1,
    "falsification_proven": True,
    "n_controls_passed": 10,
    "n_controls": 10,
    "failed_controls": [],
    "aggregate": {
        "n_pairs": 12,
        "n_measurable_pairs": 8,
        "n_merge_burial_pairs": 1,
        "merge_burial_pairs": ["rent-default:fr"],
        "merge_buried_ids": ["bge_BGE_117_II_415"],
        "distinct_languages_with_any_reach": ["de", "fr", "it"],
        "per_question_merge_burial": {
            "rent-default": ["fr"],
            "corporate-criminal-liability": [],
            "business-judgment-rule": [],
            "petty-theft-dismissal": [],
        },
    },
    "measured_boundary": {
        "rent-default:fr": {
            "dedicated_reach_k20": ["bge_BGE_117_II_415"],
            "merged_reach_k20": [],
            "merge_buried_ids": ["bge_BGE_117_II_415"],
            "merge_burial": True,
        },
        "corporate-criminal-liability:de": {
            "dedicated_reach_k20": [
                "bge_BGE_146_IV_68", "so_gerichte_BKBES.2026.74",
                "so_gerichte_STBER.2011.32"],
            "merged_reach_k20": [
                "bge_BGE_146_IV_68", "so_gerichte_STBER.2011.32"],
            "merge_buried_ids": ["so_gerichte_BKBES.2026.74"],
            "merge_burial": False,
            "note": "partial loss; merged arm still reaches >=1, so not a "
                    "merge-burial falsification under the frozen rule",
        },
    },
    "read_only_reach_note": (
        "Pairs where the dedicated counter pass already reached zero "
        "(e.g. rent-default:it, corporate-criminal-liability:it, "
        "business-judgment-rule:fr/it) are NOT merge-burial falsifications; "
        "they are the search layer's limitation, already measured by "
        "39587184968, and are published read-only here."),
    "relationship_to_prior_cycles": {
        "39587184968": "counter channel per language, INPUT order, no shipped "
                       "reranker, no merged pool; not re-run",
        "47238138383": "counter-plan reach as a UNION over fr/de/it; not re-run",
        "47292473016": "merged-pool burial as a UNION over fr/de/it; cited, not "
                       "re-derived. This cycle's frozen verdict is the "
                       "per-language composition-regression cut that record "
                       "did not decide.",
        "48875118218": "requested PIVOT_WITHIN_MISSION to this population; this "
                       "cycle executes it",
    },
    "environment_disclosure": {
        "pytest": "ABSENT; evaluation.no_pytest_runner shim used for reuse",
        "numpy": "2.5.5 installed for shipped reranker import",
        "scikit_learn": "1.10.0 installed for shipped reranker import",
        "why": "the shipped reranker product.query.relevance imports numpy and "
               "sklearn; both were absent in the producer image",
    },
    "no_universal_174k_benchmarks": True,
    "no_frozen_edits": True,
    "no_network_calls": True,
    "network_calls": 0,
    "serve_verdict_issued": False,
    "claim_ceiling": (
        "One narrow per-language composition claim on a frozen 24-cell offline "
        "cache: the shipped merged+user-query composition buries known counter "
        "authority that the dedicated counter pass reached in rent-default:fr. "
        "It does NOT measure absolute retrieval quality, the live product "
        "pipeline, the product's counter-cell reranking, label soundness, the "
        "absolute LABEL_SOUND/GEOMETRY_SOUND bars, jurist utility, serving "
        "readiness, packet admission or any live network property."),
    "posture": {
        "packet_admitted": False,
        "machine_gate_ready": False,
        "human_gate_ready": False,
        "ready_for_owner_session": False,
        "owner_decision_required": False,
    },
}

REUSE_BLOCK = {
    "schema": "lex-evaluation-reused-tests-multiling-prov-state/1",
    "lane": "evaluation",
    "run_id": RUN,
    "claim_bearing_run": RUN,
    "direction_version": 68,
    "audit_status": "PENDING_INDEPENDENT_AUDIT",
    "pending_independent_audit": True,
    "accepted_as_evidence": False,
    "instrument": REUSE_RUNNER_REL,
    "artifact": REUSE_REL,
    "runner": ("evaluation.no_pytest_runner: pytest is ABSENT in this image, so "
               "counts are an UPPER BOUND and unsupported constructs are "
               "NOT-RUN, never passed"),
    "what": ("dispatch instruction 'reuse existing multilingual/provenance "
             "tests': five committed multilingual/provenance/boilerplate suites "
             "plus FAST-MVP contract suites (incl. the new merge-burial suite) "
             "executed UNCHANGED; replaces nothing"),
    "totals": {"passed": 100, "failed": 3, "skipped": 0, "unsupported": 6},
    "failures": [
        {
            "nodeid": ("tests/evaluation/test_mount_provenance_gate.py::"
                       "test_check_provenance_on_the_committed_tree_does_not_"
                       "re_derive"),
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "why": ("known pre-existing: state/evaluation.json does not carry "
                    "the mapping_free_recall_falsifier.product_mount_head "
                    "pointer; this run touched no PROVENANCE_SOURCES file"),
        },
        {
            "nodeid": ("tests/evaluation/test_multilingual_counter_probe_"
                       "validity.py (1 assertion)"),
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "why": ("input pin drift: the pending probe froze on product head "
                    "de704d48/b8190ef9 and the mount is now fe3e1030; this run "
                    "did not edit that test or its frozen inputs"),
        },
        {
            "nodeid": ("tests/evaluation/test_v68_item2_precondition_gate.py::"
                       "test_hypothesis_family_pins_resolve_on_the_mount_if_"
                       "present"),
            "expected_pre_existing": True,
            "is_regression_of_this_run": False,
            "why": ("mount-advance pin drift: the test pins "
                    "mount:state/product.json to 5638e579... while the current "
                    "mount carries 31100e10...; this run did not edit that test "
                    "or the mount state file"),
        },
    ],
    "disclosure_clobber_restore": {
        "historical_file": ("results/evaluation/disclosure_provenance_"
                            "crosscheck/test_local_reexec.json"),
        "restored_to_committed_bytes": True,
        "restored_sha256": ("07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14b"
                            "af5c9024fbd3ca0"),
        "re_homed_artifact": REEXEC_REL,
        "rule": ("F-3B append-only: the disclosure suite's side-effect "
                 "re-execution is re-homed under this run id, never written in "
                 "place over the committed record"),
    },
    "new_contract_suite": {
        "path": TEST_REL,
        "n_passed": 3,
        "n_failed": 0,
        "status": "PASS",
    },
    "no_frozen_edit": True,
    "no_benchmark_rerun_by_reuse_runner": True,
    "no_174k_benchmark_rerun": True,
    "network_calls": 0,
}

NEXT_RECOMMENDATION = (
    "Cycle 48929894879 executes the PIVOT_WITHIN_MISSION that accepted cycle "
    "48875118218 requested: the FR/DE/IT counter-authority coverage claim is "
    "moved to the frozen 24-cell retrieval cache (which carries Italian queries "
    "and frozen counter ids) and measured on the CURRENT product mount head "
    "fe3e1030 with the SHIPPED reranker. Frozen verdict: "
    "MERGED_BUNDLE_BURIES_PER_LANGUAGE_COUNTER_AUTHORITY (exit 1; 10/10 "
    "controls hold, 8/12 pairs measurable, 1 merge-burial pair). On "
    "rent-default:fr the dedicated counter pass reaches bge_BGE_117_II_415 "
    "at k=20, but the shipped merged+user-query composition reaches ZERO "
    "known counter authority in that language; corporate-criminal-liability:de "
    "partially loses so_gerichte_BKBES.2026.74 while still reaching >=1 (not a "
    "frozen merg-burial under the rule). v68 ordered item (2) remains "
    "NOT_YET_DISCRIMINATING and unchanged (the 15-member flagship family and "
    "packet-of-record legs are not re-run here). NO same-question evaluation "
    "cycle is discriminating until Product either preserves per-language "
    "counter authority under the merged composition (rent-default:fr) or the "
    "search layer's per-language zero-reach for it/fr is explicitly accepted "
    "as a product limitation; both are product decisions, not evaluation "
    "re-measurements. The reused multilingual/provenance suites are 100/3/6 "
    "with the three failures pre-existing mount/pin drift, not regressions.")


def update(path: Path) -> dict:
    d = json.loads(path.read_text(encoding="utf-8"))
    refs = d.setdefault("evidence_refs", [])
    for r in NEW_REFS:
        if (REPO / r).is_file() and r not in refs:
            refs.append(r)
    d["evidence_refs_n"] = len(refs)
    # archive prior recommendation exactly once
    if "prior_next_recommendation_before_48929894879" not in d:
        d["prior_next_recommendation_before_48929894879"] = d.get(
            "next_recommendation")
    d["next_recommendation"] = NEXT_RECOMMENDATION
    d["direction_version"] = 68
    d["cycle_status"] = "COMPLETE"
    d["continue_recommended"] = False
    d["github_run"] = RUN
    d["proposed_run_id"] = RUN
    d["audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    d["current_cycle_audit_status"] = "PENDING_INDEPENDENT_AUDIT"
    d["fast_mvp_multilingual_merge_burial_48929894879"] = BENCH_BLOCK
    d["reused_tests_multiling_prov_48929894879"] = REUSE_BLOCK
    d["state_update_48929894879"] = {
        "schema": "lex-evaluation-state-update/1",
        "run_id": RUN,
        "script": STATE_UPDATE_REL,
        "script_sha256": sha256(STATE_UPDATE_REL),
        "adds_only": True,
        "accepted_run_id_unchanged": ACCEPTED_RUN_ID,
        "direction_version_unchanged": 68,
        "new_refs_added": [r for r in NEW_REFS
                           if (REPO / r).is_file() and r in refs],
    }
    d["open_items"] = d.get("open_items", {})
    if isinstance(d["open_items"], dict):
        d["open_items"]["multilingual_merge_burial_48929894879"] = {
            "status": "PRODUCT_ACTION_PENDING",
            "product_action": (
                "preserve bge_BGE_117_II_415 (rent-default:fr) in the merged "
                "user-query composition, or explicitly accept the per-language "
                "loss; corporate-criminal-liability:de partial loss "
                "so_gerichte_BKBES.2026.74 is reported but not ruled a merge "
                "burial"),
            "evaluation_next": (
                "re-measure the SAME frozen protocol on new product bytes only "
                "after Product changes the composition; do not re-run this "
                "benchmark on unchanged bytes"),
        }
    path.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")
    return {k: d.get(k) for k in
            ("direction_version", "evidence_tier", "cycle_status",
             "continue_recommended", "accepted_run_id", "github_run",
             "proposed_run_id", "audit_status", "evidence_refs_n")}


if __name__ == "__main__":
    for p in (ROOT_STATE, LANE_STATE):
        print(p.relative_to(REPO), json.dumps(update(p), indent=1))
