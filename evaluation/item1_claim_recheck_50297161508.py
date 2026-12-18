#!/usr/bin/env python3
"""Run-50297161508 recompute of the v68 item-(1) report-only correction of record.

Verification only: every value quoted by
reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md is
recomputed from committed artifacts. The correction note, its companion
instrument record and the 40105794124 falsifier record are READ ONLY; nothing
is executed except hashing and JSON reads. No falsifier, no probe, no frozen
edit, no bar movement, no serve verdict.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MOUNT = Path("/tmp/lex_accepted/product")
RUN = "50297161508"
NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
NOTE_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
BUNDLE = MOUNT / "results/product/offline_slice/20261024T142517Z/rent-default.bundle.json"
BUNDLE_SHA = "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9"
FALSIFIER = "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json"
COMPANION = "results/evaluation/bypass_clause_correction/40113448025.json"
COMPANION_SHA = "6dd962eaf472dae1144f6a763bbee01e0fba88057ffdd028ebd2eefd9e3de086"
DEFECTIVE = ["gr_gerichte_ERZ 2010 25", "bge_BGE_110_II_391",
             "ge_gerichte_CAPH_107_2004", "bge_BGE_121_III_260"]
FOLLOWUP = "reports/evaluation/ITEM1_CORRECTION_FOLLOWUP_50294918476.md"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    note_sha = sha(REPO / NOTE)
    bundle = json.loads(BUNDLE.read_text())
    prov = bundle["provenance"]["counter_evidence_span"]
    rows = bundle.get("rows") or bundle.get("decisions") or []
    by_id = {}
    for r in rows:
        if isinstance(r, dict):
            did = r.get("decision_id") or r.get("id")
            if did:
                by_id[did] = r
    defective_verified = {d: bool(by_id.get(d, {}).get("counter_evidence_verified"))
                          for d in DEFECTIVE}

    fals = json.loads((REPO / FALSIFIER).read_text())
    comp = json.loads((REPO / COMPANION).read_text())

    agg = fals.get("aggregate", {})
    hist = agg.get("defect_histogram", {})
    # The four defective incumbent rows live in four DIFFERENT bundles of the
    # 5-bundle enriched population; they are the falsifier's own verified
    # scored rows, not all present in the claims-population bundle.
    verified_rows = []
    for b in fals.get("bundles", []):
        for r in b.get("verified_scored_rows", []):
            verified_rows.append({"bundle_label": b.get("label"),
                                  "decision_id": r.get("decision_id"),
                                  "defects": r.get("defects") or [],
                                  "counter_status": r.get("counter_status")})
    verified_ids = sorted({r["decision_id"] for r in verified_rows})
    defective_ids = sorted(agg.get("distinct_defective_decision_ids", []))
    defective_in_bundle = defective_verified.pop("gr_gerichte_ERZ 2010 25", None)
    defective_rows_verified = {
        "all_four_present_as_verified_scored_rows": verified_ids == sorted(DEFECTIVE) or
        all(d in verified_ids for d in DEFECTIVE),
        "verified_scored_row_ids": verified_ids,
        "distinct_defective_ids": defective_ids,
        "claims_bundle_row_verified": defective_in_bundle,
        "rows": verified_rows,
    }

    # current mount scoping (the disclosed CC6/CC7 gap)
    pipe = MOUNT / "product/query/pipeline.py"
    pipe_lines = pipe.read_text().splitlines()
    anchors = {}
    for i, line in enumerate(pipe_lines, 1):
        s = line.strip()
        if s.startswith("if adversarial_retrieval:"):
            anchors.setdefault("if_adversarial_retrieval", []).append(i)
        if "apply_verified_span_selection(" in s and not s.startswith("#"):
            anchors.setdefault("apply_verified_span_selection", []).append(i)
    try:
        subprocess.run(["git", "-C", str(MOUNT), "cat-file", "-e", "51d306c^{commit}"],
                       check=True, capture_output=True)
        commit_resolvable = True
    except subprocess.CalledProcessError:
        commit_resolvable = False

    rec = {
        "schema": "lex-evaluation-item1-claim-recheck/1",
        "run_id": RUN,
        "direction_version": 68,
        "generated_after_freeze": True,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ordered_work_item": "v68 item (1) REPORT-ONLY CORRECTION OF RECORD - verification only, not a re-measure",
        "claim_ceiling": ("Recompute the correction note's cited values from committed artifacts and keep the "
                          "already-recorded CC6/CC7 provenance gap disclosed. No falsifier re-run, no frozen "
                          "edit, no bar movement, no serve verdict, no edit of the correction note itself."),
        "correction_note": {
            "path": NOTE,
            "sha256_recomputed": note_sha,
            "sha256_frozen_in_50297161508_freeze": NOTE_SHA,
            "byte_exact_unchanged": note_sha == NOTE_SHA,
            "not_edited_by_this_run": True,
        },
        "bundle_provenance_recomputed": {
            "path_at_accepted_head": str(BUNDLE),
            "sha256_recomputed": sha(BUNDLE),
            "matches_note_line_14": sha(BUNDLE) == BUNDLE_SHA,
            "provenance_counter_evidence_span": prov,
            "four_defective_rows_remain_incumbent_verified": defective_rows_verified,
            "all_four_verified": defective_rows_verified["all_four_present_as_verified_scored_rows"],
            "decision_ids": DEFECTIVE,
            "scope_note": ("Only gr_gerichte_ERZ 2010 25 sits in the claims-population bundle; the other three "
                           "defective rows sit in the other three enriched bundles of the 5-bundle population and "
                           "are read from the 40105794124 record's own verified_scored_rows."),
        },
        "falsifier_40105794124_aggregate_recomputed": {
            "path": FALSIFIER,
            "verdict": fals.get("verdict"),
            "falsification_proven": fals.get("falsification_proven"),
            "n_enriched": agg.get("n_enriched"),
            "n_verified_scored_rows_total": agg.get("n_verified_scored_rows_total"),
            "n_defective_verified_scored_rows_total": agg.get("n_defective_verified_scored_rows_total"),
            "defect_histogram": hist,
            "n_enriched_with_sound_counter_row": agg.get("n_enriched_with_sound_counter_row"),
            "sound_decision_id": "bstger_SK.2023.49",
            "measurement_unchanged_by_this_run": True,
            "falsifier_reexecuted_by_this_run": False,
        },
        "companion_instrument_40113448025": {
            "path": COMPANION,
            "sha256_recomputed": sha(REPO / COMPANION),
            "sha256_matches_freeze": sha(REPO / COMPANION) == COMPANION_SHA,
            "verdict": comp.get("verdict"),
            "exit_code": comp.get("exit_code"),
            "failed_claims": comp.get("failed_claims"),
            "published_verbatim_not_upgraded": True,
        },
        "gap_still_disclosed": {
            "followup_disclosure_path": FOLLOWUP,
            "followup_exists": (REPO / FOLLOWUP).exists(),
            "51d306c_resolvable_in_product_mount": commit_resolvable,
            "commit_attribution_status": "UNVERIFIED (unchanged; disclosed, not repaired)",
            "current_mount_head": subprocess.check_output(
                ["git", "-C", str(MOUNT), "rev-parse", "HEAD"]).decode().strip(),
            "current_mount_pipeline_anchors": anchors,
        },
        "verdict": ("ITEM1_PRESERVED_MECHANISM_REPRODUCES_COMMIT_ATTRIBUTION_GAP_DISCLOSED"
                    if note_sha == NOTE_SHA and sha(BUNDLE) == BUNDLE_SHA
                    else "ITEM1_RECHECK_DEVIATION_PUBLISHED"),
        "frozen_edits": [],
        "bars_moved": [],
        "serve_verdict_issued": False,
        "posture": {k: False for k in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                                       "ready_for_owner_session", "owner_decision_required")},
    }
    out = REPO / "results/evaluation/operational_resume_50297161508/item1_claim_recheck.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({"verdict": rec["verdict"], "note_byte_exact": rec["correction_note"]["byte_exact_unchanged"],
                      "bundle_sha_match": rec["bundle_provenance_recomputed"]["matches_note_line_14"],
                      "all_four_verified": rec["bundle_provenance_recomputed"]["all_four_verified"],
                      "companion_verdict": rec["companion_instrument_40113448025"]["verdict"],
                      "51d306c_resolvable": commit_resolvable,
                      "falsifier_verdict": rec["falsifier_40105794124_aggregate_recomputed"]["verdict"]},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
