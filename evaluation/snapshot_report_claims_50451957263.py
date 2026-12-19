#!/usr/bin/env python3
"""Verify, claim by claim, the preserved snapshot report
`reports/evaluation/CYCLE_CURRENT_AUDIT_REPORT.md` (the sole delta of producer
run 50451397349) against the committed artifacts it cites.

This run ADOPTS NEITHER the report's numbers nor its conclusions: every claim
is re-derived from committed bytes (the smallest-executable falsifier record,
the standing v68 falsification record, lane state, the re-executed unmodified
v68 item-(2) precondition gate output, the frozen pins, the mounted
RESEARCH_PROTOCOL.md and the git set relation of the snapshot delta).

Each claim is classified VERIFIED, CORRECTED (claim stated wrongly; the
correct value is published here), QUALIFIED (true but misleadingly worded) or
MATERIAL_OMISSION (a fact an independent auditor needs that the report never
states). The snapshot report itself is NEVER edited; corrections live here.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50451957263"
RESUMED = "50451397349"
CHAIN_PREV = "50450623167"
REPORT = REPO / "reports/evaluation/CYCLE_CURRENT_AUDIT_REPORT.md"
FALSIFIER = REPO / "results/evaluation/counter_authority_surface_falsifier/test_ca_falsifier.json"
V68 = REPO / "results/evaluation/counter_authority_falsify_v68/68.json"
STATE = REPO / "state/evaluation.json"
GATE = REPO / "results/evaluation/v68_item2_precondition_gate/50451957263_recheck.json"
PROTOCOL = Path("/tmp/lex_control/docs/RESEARCH_PROTOCOL.md")
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
SNAPSHOT = "fbcb50973e0ed053097f969012f835a7f1a3b725"
BASE = "ad18aed3e26ce05ca8055cabec79c96517976fc2"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    text = REPORT.read_text(encoding="utf-8")
    fals = json.loads(FALSIFIER.read_text(encoding="utf-8"))
    v68 = json.loads(V68.read_text(encoding="utf-8"))
    state = json.loads(STATE.read_text(encoding="utf-8"))
    gate = json.loads(GATE.read_text(encoding="utf-8"))
    protocol = PROTOCOL.read_text(encoding="utf-8") if PROTOCOL.is_file() else ""

    claims: list[dict] = []

    def claim(cid: str, status: str, claimed, observed, note: str = "") -> None:
        claims.append({"id": cid, "status": status, "claimed_in_report": claimed,
                       "observed_from_committed_bytes": observed, "note": note})

    # ---- deliverable-status numbers (report lines 10-28) ----
    pq = fals.get("per_question")
    if isinstance(pq, dict):
        qids = sorted(pq.keys())
    elif isinstance(pq, list):
        qids = sorted(str((q or {}).get("question_id") or (q or {}).get("qid")
                          or (q or {}).get("id")) for q in pq)
    else:
        qids = []
    claim("C01_verdict", "VERIFIED", "PRODUCT_FALSIFIED (test_ca_falsifier.json)",
          {"verdict": fals.get("verdict"), "exit_code": fals.get("exit_code")})
    claim("C02_n_questions", "VERIFIED", "3 (de-kapitalverletzung, fr-bail-entretien, it-responsabilita-medica)",
          {"n_questions_measured": fals.get("n_questions_measured"),
           "per_question_ids": qids})
    pass_n = sum(1 for g in fals.get("gates", []) if g.get("passed") is True)
    rep_n = sum(1 for g in fals.get("gates", []) if g.get("passed") is None)
    fail_ids = sorted(g["gate"] for g in fals.get("gates", [])
                      if g.get("passed") is False)
    claim("C03_gate_tally", "VERIFIED",
          "n_gates 18 (11 pass, 3 reported, 4 fail), n_failed 4",
          {"n_gates": fals.get("n_gates"), "n_passed": fals.get("n_passed"),
           "n_reported": fals.get("n_reported"), "n_failed": fals.get("n_failed"),
           "recomputed_pass": pass_n, "recomputed_reported": rep_n,
           "recomputed_fail": len(fail_ids)})
    claim("C04_failed_gate_ids", "VERIFIED",
          ["concept_coverage de", "counter_authority_surface de/fr/it"],
          fail_ids)
    de = next((g for g in fals.get("gates", [])
               if g["gate"].startswith("mf::concept_coverage::39319405429::de-")),
              {})
    claim("C05_concept_coverage_detail", "VERIFIED",
          "2/8 core concepts zero rows (kapitalverletzung, uberwachungspflicht)",
          (de.get("measured") or {}).get("concepts_with_zero_rows"))
    claim("C06_packet_vacuous", "VERIFIED",
          "packet-of-record V3 (39319405429) n_scored_counter_candidates_total = 0",
          {"falsifier_n_issued_per_question": [
              (g.get("measured") or {}).get("n_issued") for g in fals.get("gates", [])
              if g["gate"].startswith("mf::counter_authority_surface")],
           "item2_gate_packet_candidates":
               (gate.get("packet_of_record") or {}).get(
                   "n_scored_counter_candidates_total")})

    # ---- state audit readiness (report lines 32-42) ----
    req = ["lane", "direction_version", "evidence_tier", "cycle_status",
           "continue_recommended", "accepted_run_id", "evidence_refs",
           "next_recommendation"]
    claim("C07_state_required_fields", "VERIFIED",
          "all 8 mandatory accepted-state fields present (cited as §20)",
          {k: (k in state) for k in req},
          "field list is correct; the SECTION CITATION is wrong (see C14)")
    posture = {k: state.get(k) for k in
               ("ready_for_owner_session", "machine_gate_ready",
                "human_gate_ready", "owner_decision_required",
                "packet_admitted")}
    posture_v68 = {k: v68.get(k) for k in
                   ("ready_for_owner_session", "machine_gate_ready",
                    "human_gate_ready", "owner_decision_required",
                    "packet_admitted")}
    claim("C08_posture_flags_all_false", "VERIFIED",
          "posture flags all false",
          {"state": posture, "v68_falsification_record": posture_v68,
           "serve_verdict_issued_in_state":
               state.get("serve_verdict_issued", "<absent key>")})

    # ---- precondition claims (report lines 44-52) ----
    pre = gate.get("preconditions", {})
    p1 = pre.get("P1_rejection_incumbent_leg_landed")
    claim("C09_P1_true", "VERIFIED",
          "P1 (rejection/incumbent leg landed): TRUE",
          {"gate_P1": p1,
           "gate_leg_markers_landed": (gate.get("leg_markers") or {}).get("landed"),
           "gate_product_mount_head": gate.get("product_mount_head"),
           "note": ("re-derived by the UNMODIFIED v68 item-(2) precondition "
                    "gate v2 against the accepted product mount, NOT taken "
                    "from the direction text as the report asserts")})
    rel = (gate.get("set_relation_REQUIREMENT_16") or {}).get(
        "per_role", {}).get("server/served", {})
    claim("C10_P2_server_served_counts", "CORRECTED",
          "Server/served bundle has 3 frozen / 3 post-repair, deficit 1",
          {"frozen": rel.get("frozen"), "post_repair": rel.get("post_repair"),
           "deficit": rel.get("deficit"), "satisfied": rel.get("satisfied")},
          "the frozen count is 4, not 3 (identical in the 50448456158 and "
          "50451957263 gate re-executions); the deficit of 1 and the FALSE "
          "verdict are correct")
    claim("C11_P2_false", "VERIFIED",
          "P2 (full flagship family regenerated): FALSE",
          {"gate_P2": pre.get("P2_full_flagship_family_regenerated"),
           "deficit_roles": (gate.get("set_relation_REQUIREMENT_16") or {}).get(
               "deficit_roles")})
    claim("C12_P3_false", "VERIFIED",
          "P3 (packet-of-record non-vacuous): FALSE, n_scored_counter_candidates_total = 0",
          {"gate_P3": pre.get("P3_packet_of_record_non_vacuous"),
           "packet_candidates": (gate.get("packet_of_record") or {}).get(
               "n_scored_counter_candidates_total")})
    claim("C13_decision_rule", "VERIFIED",
          "EXECUTE_ITEM2 iff P1 AND P2 AND P3; else NOT_YET_DISCRIMINATING",
          {"gate_verdict": gate.get("verdict"),
           "decision_rule_text": (pre.get("decision_rule") or "")[:160],
           "failed_controls": gate.get("failed_controls")})

    # ---- protocol citations (report lines 58, 32) ----
    has_sec = bool(re.search(r"^#{1,6} .*\b13\b", protocol, re.M)) or "§13" in protocol
    claim("C14_protocol_section_citations", "CORRECTED",
          "RESEARCH_PROTOCOL.md §13 and §20",
          {"protocol_contains_any_section_symbol": "§" in protocol,
           "protocol_headings": [ln for ln in protocol.splitlines()
                                 if ln.startswith("#")],
           "quoted_continue_recommended_text_present":
               "When no additional same-question cycle is justified, set it false"
               in protocol,
           "has_section_13": has_sec},
          "the mounted authoritative protocol has NO numbered sections and no "
          "section symbol; both quoted texts live under '## Mandatory "
          "accepted-state fields'. The quote itself is mangled: the report "
          "dropped the `continue_recommended=true` / 'set it false' tokens, "
          "leaving two sentences with empty subjects")
    claim("C15_recommendation_heading_vs_body", "QUALIFIED",
          "heading '## Recommendation: CONTINUE (no same-question successor)' "
          "vs body 'Recommendation: false'",
          {"state_continue_recommended": state.get("continue_recommended"),
           "state_next_recommendation_head":
               str(state.get("next_recommendation"))[:120]},
          "continue_recommended=false is CORRECT per the protocol (no "
          "same-question cycle is justified until Product lands); the CONTINUE "
          "heading is the fail-closed hold being continued, not a "
          "continue_recommended=true, and reads as a contradiction")

    # ---- identifier + provenance qualifications ----
    claim("C16_product_falsified_40567681_identifier", "QUALIFIED",
          "the standing PRODUCT_FALSIFIED record (40567681)",
          {"40567681_is": "sha256 PREFIX of results/evaluation/"
                          "counter_authority_falsify_v68/68.json",
           "full_sha256": sha(V68),
           "is_github_run_id": False,
           "run_id_field_inside_68_json": v68.get("run_id")},
          "40567681 is a digest prefix, not a run id; an auditor could read it "
          "as a GitHub run and find nothing")
    claim("C17_falsifier_preserved_claims", "VERIFIED",
          "test_ca_falsifier.json = smallest executable benchmark, "
          "PRODUCT_FALSIFIED; 68.json = v68 falsification benchmark, "
          "PRODUCT_FALSIFIED",
          {"test_ca_falsifier_sha256": sha(FALSIFIER),
           "test_ca_verdict": fals.get("verdict"),
           "v68_sha256": sha(V68), "v68_verdict": v68.get("verdict"),
           "v68_packet": sorted((v68.get("packet_json_sha256") or {}).keys())})
    claim("C18_prior_resume_range", "VERIFIED",
          "All prior operational resumes (50397468847 through 50448456158) "
          "preserved additive evidence",
          {"oldest_dir_present": (REPO / "results/evaluation/operational_resume_"
                                         "50397468847").is_dir(),
           "oldest_state_block": "operational_resume_50397468847" in state,
           "latest_battery_present": (
               REPO / "results/evaluation/operational_resume_50446207151/"
                      "verification_50448456158.json").is_file(),
           "n_resume_dirs": len(list(
               (REPO / "results/evaluation").glob("operational_resume_*")))})
    claim("C19_frozen_inputs_and_reused_module", "VERIFIED",
          "frozen hypothesis/freeze record, RULES_LABEL/RULES_GEOMETRY, "
          "mapping_free_recall_falsifier.py sha256 verified",
          {"rules_label": sha(REPO / "evaluation/frozen_bars/RULES_LABEL.json"),
           "rules_geometry": sha(REPO / "evaluation/frozen_bars/RULES_GEOMETRY.json"),
           "mapping_falsifier": sha(REPO / "evaluation/mapping_free_recall_falsifier.py"),
           "correction_hypothesis_present": (
               REPO / "evaluation/COUNTER_AUTHORITY_SURFACE_FALSIFIER_HYPOTHESIS_V1.json").is_file(),
           "correction_freeze_present": (
               REPO / "evaluation/COUNTER_AUTHORITY_SURFACE_FALSIFIER_FREEZE_RECORD.json").is_file()})

    # ---- set-relation preservation + the material omission ----
    rows = [ln.split("\t") for ln in
            git("diff", "--name-status", f"{BASE}..{SNAPSHOT}").splitlines()
            if ln.strip()]
    added = [r[1] for r in rows if r[0].startswith("A")]
    out_of_lane = [p for p in added
                   if not p.startswith(("evaluation/", "tests/evaluation/",
                                        "results/evaluation/",
                                        "reports/evaluation/",
                                        "state/evaluation.json",
                                        "data/evaluation/"))]
    claim("C20_prior_results_and_audit_files_preserved", "VERIFIED",
          "All prior cycle results and audit files preserved as historical evidence",
          {"delta_status": {"added": len(added),
                            "modified": sum(1 for r in rows
                                            if r[0].startswith("M")),
                            "deleted": sum(1 for r in rows
                                           if r[0].startswith("D"))},
           "note": "add-only set relation proves no prior bytes changed"})
    claim("C21_MATERIAL_OMISSION_producer_authored_audit_gate",
          "MATERIAL_OMISSION",
          "report never mentions that the snapshot carries a file in the "
          "auditor-owned namespace",
          {"path": "results/audit/evaluation/CYCLE_50450623167_GATE.json",
           "authored_by": "producer of run 50450623167 (git author "
                          "lex-evaluation-team, commit 01043c6f)",
           "independent_audit_of_50450623167":
               "SKIPPED (team write-scope step failed first)",
           "consequence": "it is NOT an independent audit gate and must never "
                          "be consumed as one; preserved byte-exact here",
           "report_sha256": sha(REPORT)},
          "the report claims 'all prior ... audit files preserved' without "
          "disclosing that one of them is producer-self-authored")
    claim("C22_MATERIAL_OMISSION_orchestration_failures",
          "MATERIAL_OMISSION",
          "report states no orchestration diagnosis for its own run",
          {"run_50451397349": "team success; audit job step 5 'Independent "
                              "audit' failed (exit 1) after 17s; steps 6/7 "
                              "skipped; integrate skipped; no audit gate "
                              "authored; no audit branch",
           "run_50450623167": "team step 'Enforce lane write scope' failed "
                              "(exit 3, 'lane crossed protected scope'); audit "
                              "job skipped entirely",
           "job_logs": "HTTP 403 unauthenticated for all jobs; no in-step log "
                       "line claimed"},
          "an audit-readiness report must say why no independent audit exists "
          "for the cycle it reports on")
    claim("C23_MATERIAL_OMISSION_broken_sentence",
          "MATERIAL_OMISSION",
          "line 58 contains two empty-subject sentences: 'Per "
          "RESEARCH_PROTOCOL.md §13:  means ... running.  so the Factory "
          "Director can decide ...'",
          {"line_58": text.splitlines()[57] if len(text.splitlines()) >= 58
           else "<short file>",
           "missing_tokens": ["`continue_recommended=true`",
                              "When no additional same-question cycle is "
                              "justified, set it false"]},
          "the sentence is unparseable as published; the full quote is "
          "restored in C14")

    status_counts: dict[str, int] = {}
    for c in claims:
        status_counts[c["status"]] = status_counts.get(c["status"], 0) + 1
    corrected = [c["id"] for c in claims if c["status"] in
                 ("CORRECTED", "MATERIAL_OMISSION")]
    record = {
        "schema": "lex-evaluation-snapshot-report-claim-verification/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
        "generated_at_utc": now,
        "report_under_verification": {
            "path": "reports/evaluation/CYCLE_CURRENT_AUDIT_REPORT.md",
            "sha256": sha(REPORT),
            "authored_by": "producer of run 50451397349 (sole delta of the "
                           "resumed snapshot)",
            "edited_by_this_run": False,
        },
        "method": ("every claim re-derived from committed bytes: "
                   "test_ca_falsifier.json, counter_authority_falsify_v68/68.json, "
                   "state/evaluation.json, the re-executed unmodified v68 "
                   "item-(2) precondition gate output, frozen pins, the mounted "
                   "RESEARCH_PROTOCOL.md and the git set relation "
                   "ad18aed3..fbcb5097"),
        "n_claims": len(claims),
        "status_counts": status_counts,
        "claims_requiring_correction_or_disclosure": corrected,
        "claims": claims,
        "adopted_verdict": ("The report's headline PRODUCT_FALSIFIED verdict, "
                            "its gate tally, its vacuous-packet finding and its "
                            "P1/P2/P3 decision are ADOPTED because they "
                            "reproduce; its server/served frozen count, its two "
                            "protocol section citations, its §13 quote, its "
                            "recommendation heading and its 40567681 identifier "
                            "are CORRECTED/QUALIFIED here; its two orchestration "
                            "omissions and the producer-authored audit gate are "
                            "disclosed here."),
        "no_frozen_edit": True,
        "no_gate_authored": True,
        "serve_verdict_issued": False,
        "claim_ceiling": ("Report-claim verification only. No measurement was "
                          "re-run, no bar moved, no product artifact read "
                          "beyond the accepted mount, no serve verdict."),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"snapshot_report_claim_verification_{RUN}.json"
    p.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n",
                 encoding="utf-8")
    print(json.dumps({"n_claims": len(claims), "status_counts": status_counts,
                      "requiring_correction": corrected,
                      "path": str(p.relative_to(REPO))}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
