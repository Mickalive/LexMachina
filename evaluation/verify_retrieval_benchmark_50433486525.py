#!/usr/bin/env python3
"""Integrity + outcome-equivalence verification of the retrieval/counter-authority
benchmark artifacts left in snapshot e643cf9b by run 50432451181.

VERIFY ONLY: does not execute the benchmark, does not touch frozen bars, does
not re-score anything.  Writes
results/evaluation/operational_resume_50432451181/retrieval_benchmark_verification_50433486525.json.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50433486525"
RESUMED = "50432451181"
OUT_DIR = REPO / f"results/evaluation/operational_resume_{RESUMED}"
BENCH_DIR = REPO / "results/evaluation/retrieval_counter_authority_benchmark"
COMBINED = BENCH_DIR / f"{RESUMED}.json"
PRIOR_ACCEPTED = BENCH_DIR / "40175266143.json"
REPORT = REPO / f"reports/evaluation/RETRIEVAL_CA_BENCHMARK_{RESUMED}.md"
FREEZE = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"

LEGS = [
    ("served_baseline", 0, "PASS_NO_REGRESSION", "served_lineage",
     f"{RESUMED}_leg1_served_baseline.json"),
    ("geometry_falsification_hostile", 1, "FAIL_REGRESSION", "adjudicate",
     f"{RESUMED}_leg2_hostile_geometry.json"),
    ("label_falsification_blanked_evidence", 1, "FAIL_REGRESSION", "adjudicate",
     f"{RESUMED}_leg3_blanked_evidence.json"),
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def fingerprint(d: dict) -> dict:
    out = {
        "verdict": d.get("verdict"),
        "exit_code": d.get("exit_code"),
        "falsification_proven": d.get("falsification_proven"),
        "served_packet_dir": d.get("served_packet_dir"),
        "served_bundle_sha256": d.get("served_bundle_sha256"),
        "label_restate": d.get("incumbent_pins_restatement_only"),
        "legs": [],
    }
    for l in d.get("legs", []):
        out["legs"].append({
            k: l.get(k) for k in
            ["leg", "exit_code", "expected_exit_code",
             "exit_code_matches_expectation", "verdict", "mode",
             "negative_controls_all_proven", "absolute_status_summary"]
        } | {
            "label": {k: l.get("label", {}).get(k) for k in
                      ["n_scored", "n_supported", "support_rate", "classes",
                       "regression_verdict", "gate_blocks_build",
                       "absolute_status"]},
            "geometry": {k: l.get("geometry", {}).get(k) for k in
                         ["per_bundle_counts", "regression_verdict",
                          "regressed_qids", "gate_blocks_build",
                          "absolute_status", "n_bundles_pass_all_11"]},
        })
    return out


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    freeze = load(FREEZE)
    pins = freeze["pins"]
    combined = load(COMBINED)
    prior = load(PRIOR_ACCEPTED)
    report_txt = REPORT.read_text(encoding="utf-8")

    checks = []

    def chk(cid: str, ok: bool, detail) -> None:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    # freeze-pin byte identity (pre-relocation snapshot bytes untouched)
    pin_paths = [
        f"results/evaluation/retrieval_counter_authority_benchmark/{RESUMED}.json",
        f"results/evaluation/retrieval_counter_authority_benchmark/{RESUMED}_leg1_served_baseline.json",
        f"results/evaluation/retrieval_counter_authority_benchmark/{RESUMED}_leg2_hostile_geometry.json",
        f"results/evaluation/retrieval_counter_authority_benchmark/{RESUMED}_leg3_blanked_evidence.json",
        f"reports/evaluation/RETRIEVAL_CA_BENCHMARK_{RESUMED}.md",
    ]
    pin_match = {p: sha(REPO / p) == pins[p]["sha256"] for p in pin_paths}
    chk("benchmark_artifacts_byte_match_freeze", all(pin_match.values()), pin_match)

    chk("combined_schema_and_identity",
        combined.get("schema") == "lex-evaluation-retrieval-ca-benchmark/1"
        and combined.get("run_id") == RESUMED
        and combined.get("direction_version") == 68
        and combined.get("reuses_entry_point") == "evaluation.frozen_bars.run_bar_gates",
        {k: combined.get(k) for k in
         ["schema", "run_id", "direction_version", "reuses_entry_point",
          "generated_at_utc"]})

    chk("combined_verdict_and_exit",
        combined.get("verdict") == "BENCHMARK_VALID_NO_FALSIFICATION"
        and combined.get("exit_code") == 0
        and combined.get("falsification_proven") is True,
        {k: combined.get(k) for k in
         ["verdict", "exit_code", "falsification_proven", "elapsed_s"]})

    # legs in combined record
    legs = combined.get("legs", [])
    leg_ok = len(legs) == 3
    leg_details = []
    for i, (name, ecode, verdict, mode, fname) in enumerate(LEGS):
        l = legs[i] if i < len(legs) else {}
        ok = (l.get("leg") == name and l.get("exit_code") == ecode
              and l.get("expected_exit_code") == ecode
              and l.get("exit_code_matches_expectation") is True
              and l.get("verdict") == verdict and l.get("mode") == mode
              and l.get("negative_controls_all_proven") is True)
        leg_ok = leg_ok and ok
        leg_details.append({"leg": name, "ok": ok,
                            "exit_code": l.get("exit_code"),
                            "verdict": l.get("verdict")})
    chk("combined_three_legs_expectations", leg_ok, leg_details)

    # leg files: schema, frozen rules shas, consistent with combined summary
    frozen_label = pins["evaluation/frozen_bars/RULES_LABEL.json"]["sha256"]
    frozen_geom = pins["evaluation/frozen_bars/RULES_GEOMETRY.json"]["sha256"]
    legfile_ok = True
    legfile_details = {}
    for i, (name, ecode, verdict, mode, fname) in enumerate(LEGS):
        d = load(BENCH_DIR / fname)
        l = legs[i] if i < len(legs) else {}
        matched = (
            d.get("schema") == "lex-evaluation-frozen-bar-gates/1"
            and d.get("rules_label_sha256") == frozen_label
            and d.get("rules_geometry_sha256") == frozen_geom
            and d.get("verdict") == verdict
            and d.get("negative_controls_all_proven") is True
            and (d.get("label_gate") or {}).get("n_scored")
                == (l.get("label") or {}).get("n_scored")
            and (d.get("label_gate") or {}).get("n_supported")
                == (l.get("label") or {}).get("n_supported")
            and (d.get("geometry_gate") or {}).get("per_bundle_counts")
                == (l.get("geometry") or {}).get("per_bundle_counts")
        )
        legfile_ok = legfile_ok and matched
        legfile_details[fname] = {"matches_combined": matched,
                                  "verdict": d.get("verdict"),
                                  "packet_dir": d.get("packet_dir")}
    chk("leg_files_schema_pins_and_combined_consistency", legfile_ok,
        legfile_details)

    # exact outcome fingerprint equality with prior accepted run
    fp_cur = fingerprint(combined)
    fp_prior = fingerprint(prior)
    chk("outcome_fingerprint_equals_prior_accepted_40175266143",
        fp_cur == fp_prior,
        {"prior_run": "40175266143",
         "prior_sha256": sha(PRIOR_ACCEPTED),
         "current_run": RESUMED,
         "combined_sha256": sha(COMBINED),
         "true": fp_cur == fp_prior})

    # absolute bar values preserved exactly (honest negative, reported only)
    l1 = legs[0] if legs else {}
    chk("absolute_negatives_reported_not_hidden",
        (l1.get("label") or {}).get("n_supported") == 5
        and (l1.get("label") or {}).get("n_scored") == 65
        and abs((l1.get("label") or {}).get("support_rate", 0) - 5 / 65) < 1e-12
        and (l1.get("label") or {}).get("absolute_status") == "LABEL_UNSOUND"
        and (l1.get("geometry") or {}).get("per_bundle_counts")
            == {"de-kapitalverletzung": 6, "fr-bail-entretien": 5,
                "it-responsabilita-medica": 5}
        and (l1.get("geometry") or {}).get("absolute_status") == "GEOMETRY_UNSOUND",
        {"label": l1.get("label"), "geometry": l1.get("geometry")})

    # falsifier legs actually regress
    l2 = legs[1] if len(legs) > 1 else {}
    l3 = legs[2] if len(legs) > 2 else {}
    chk("hostile_geometry_leg_regresses_de_fr",
        (l2.get("geometry") or {}).get("regression_verdict") == "FAIL_REGRESSION"
        and (l2.get("geometry") or {}).get("regressed_qids")
            == ["de-kapitalverletzung", "fr-bail-entretien"],
        (l2.get("geometry") or {}))
    chk("blanked_evidence_leg_zero_supported",
        (l3.get("label") or {}).get("n_supported") == 0
        and (l3.get("label") or {}).get("regression_verdict") == "FAIL_REGRESSION",
        {"label": l3.get("label"), "verdict": l3.get("verdict")})

    # report consistency
    chk("report_consistent_with_combined",
        "BENCHMARK_VALID_NO_FALSIFICATION" in report_txt
        and "Falsification proven: **True**" in report_txt
        and "14.625" in report_txt
        and f"results/evaluation/retrieval_counter_authority_benchmark/{RESUMED}.json"
            in report_txt
        and "771" not in report_txt.split("## Claim ceiling")[0]
        and "served_baseline — OK" in report_txt,
        {"report_sha256": sha(REPORT)})

    failed = [c["id"] for c in checks if not c["ok"]]
    rec = {
        "schema": "lex-evaluation-retrieval-ca-benchmark-verification/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now,
        "verification_only": True,
        "benchmark_rerun": False,
        "frozen_edits": False,
        "n_checks": len(checks),
        "n_passed": len(checks) - len(failed),
        "n_failed": len(failed),
        "failed_checks": failed,
        "checks": checks,
        "artifact_sha256": {p: sha(REPO / p) for p in pin_paths},
        "prior_accepted_comparison": {
            "prior_run_id": "40175266143",
            "prior_json_sha256": sha(PRIOR_ACCEPTED),
            "outcome_fingerprint_equal": fp_cur == fp_prior,
        },
        "outcome": {
            "verdict": combined.get("verdict"),
            "exit_code": combined.get("exit_code"),
            "falsification_proven": combined.get("falsification_proven"),
            "label": "5/65 = 0.076923 LABEL_UNSOUND",
            "geometry": "de 6 / fr 5 / it 5 GEOMETRY_UNSOUND",
            "hostile_geometry_regression": "FAIL_REGRESSION de+fr",
            "blanked_evidence": "FAIL_REGRESSION 0 supported",
            "elapsed_s": combined.get("elapsed_s"),
        },
        "claim_ceiling": (
            "Verification of the persisted benchmark artifacts only: their bytes "
            "match freeze pins, their schema/leg summaries are internally "
            "consistent and their outcome fingerprint equals prior accepted run "
            "40175266143. No rerun, no fresh measurement, no move of frozen bars, "
            "no serve verdict, no human gate."),
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"retrieval_benchmark_verification_{RUN}.json"
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({"n_checks": rec["n_checks"], "n_failed": len(failed),
                      "failed_checks": failed,
                      "outcome_fingerprint_equal": rec[
                          "prior_accepted_comparison"]["outcome_fingerprint_equal"]},
                     indent=1))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
