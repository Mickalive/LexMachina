#!/usr/bin/env python3
"""Independent re-verification of the v68 ordered item-(1) correction-of-record
claims for operational-resume run 50457330560.

The correction of record (report-only, already published and accepted) is NOT
edited or re-derived; this script only re-checks its factual claims against:
  (a) the frozen correction report bytes (re-hash),
  (b) the accepted product mount head and the accepted bundle
      results/product/offline_slice/20261024T142517Z/rent-default.bundle.json,
  (c) the product source tree at mount head (file:line of the span seam),
  (d) the fresh public GitHub commit API capture for 51d306c captured by this
      run (results/evaluation/orchestration/50456253190_github_api_recheck/
      commit_51d306c.json).

No measurement is re-run: the falsifier and the standing falsification record
are only re-hashed, never executed.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50457330560"
RESUMED = "50456253190"
MOUNT = Path("/tmp/lex_accepted/product")
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
CORRECTION = REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
CORRECTION_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
BUNDLE_REL = "results/product/offline_slice/20261024T142517Z/rent-default.bundle.json"
BUNDLE_SHA = "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9"
MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
RULES_LABEL_SHA = "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
PIPELINE_REL = "product/query/pipeline.py"
COMMIT_API = (REPO / "results/evaluation/orchestration/"
                     "50451957263_github_api_recheck_50457330560/commit_51d306c.json")
FALSIFIER = REPO / "results/evaluation/counter_authority_surface_falsifier/test_ca_falsifier.json"
V68 = REPO / "results/evaluation/counter_authority_falsify_v68/68.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True,
                          text=True).stdout


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    checks: list[dict] = []

    def chk(cid: str, ok: bool, detail) -> None:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    chk("correction_report_present_and_byte_stable",
        CORRECTION.is_file() and sha(CORRECTION) == CORRECTION_SHA,
        {"sha256": sha(CORRECTION) if CORRECTION.is_file() else None,
         "expected": CORRECTION_SHA,
         "edited_by_this_run": False})

    head = git(MOUNT, "rev-parse", "HEAD").strip()
    chk("product_mount_head_is_accepted_head", head == MOUNT_HEAD,
        {"mount_head": head, "expected": MOUNT_HEAD})

    bundle = MOUNT / BUNDLE_REL
    bsha = sha(bundle) if bundle.is_file() else None
    chk("bundle_sha_matches_correction_note", bsha == BUNDLE_SHA,
        {"path": BUNDLE_REL, "sha256": bsha, "expected": BUNDLE_SHA})

    prov = {}
    if bundle.is_file():
        doc = json.loads(bundle.read_text(encoding="utf-8"))
        prov = (doc.get("provenance") or {}).get("counter_evidence_span") or {}
    expected_prov = {"applied": True, "n_candidates": 1, "n_selected": 0,
                     "n_abstained": 1,
                     "abstained_ids": ["gr_gerichte_ERZ 2010 25"],
                     "abstention_reasons": {"pivot_absent": 1},
                     "frozen_rules_sha256": RULES_LABEL_SHA}
    observed_prov = {k: prov.get(k) for k in expected_prov}
    chk("bundle_provenance_counter_evidence_span_matches_note",
        observed_prov == expected_prov,
        {"actual": observed_prov, "expected": expected_prov})

    # incumbent row still verified with the defective letterhead (flag read only)
    row_detail = {}
    if bundle.is_file():
        doc = json.loads(bundle.read_text(encoding="utf-8"))
        rows = doc.get("rows") or doc.get("decisions") or []
        for r in rows:
            if isinstance(r, dict) and r.get("decision_id") == "gr_gerichte_ERZ 2010 25":
                ev = r.get("counter_evidence")
                text = ev if isinstance(ev, str) else str((ev or {}).get("text", ""))
                row_detail = {
                    "present": True,
                    "counter_evidence_verified": r.get("counter_evidence_verified"),
                    "counter_status": r.get("counter_status"),
                    "counter_uncertainty": r.get("counter_uncertainty"),
                    "evidence_head": text[:60],
                    "evidence_starts_with_letterhead":
                        text.startswith("Kantonsgericht von Graubünden"),
                }
    chk("defective_row_still_verified_with_letterhead_incumbent",
        row_detail.get("present") is True
        and row_detail.get("counter_evidence_verified") is True
        and row_detail.get("evidence_starts_with_letterhead") is True,
        row_detail)

    # file:line of the span seam at mount head (the v68 item-(1) requirement)
    pipeline = MOUNT / PIPELINE_REL
    psha = sha(pipeline) if pipeline.is_file() else None
    lines = pipeline.read_text(encoding="utf-8").splitlines() if pipeline.is_file() else []
    call_lines = [i for i, ln in enumerate(lines, 1)
                  if "apply_verified_span_selection(" in ln and not ln.lstrip().startswith("#")]
    guard_lines = [i for i, ln in enumerate(lines, 1)
                   if ln.strip().startswith("if adversarial_retrieval:")]
    old_gate = [i for i, ln in enumerate(lines, 1)
                if "if not fixture_generation and adversarial_retrieval" in ln]
    chk("span_seam_call_unguarded_on_fixture_mode_at_mount_head",
        len(call_lines) >= 1 and not old_gate
        and any(g < call_lines[0] for g in guard_lines),
        {"pipeline_sha256": psha, "call_lines": call_lines,
         "guard_lines": guard_lines, "old_fixture_gate_lines": old_gate,
         "file:line": f"{PIPELINE_REL}:{call_lines[0] if call_lines else None}"})
    excerpt = [{"line": i, "text": lines[i - 1]}
               for i in range(max(1, (call_lines[0] if call_lines else 1) - 6),
                              min(len(lines), (call_lines[0] if call_lines else 1) + 4) + 1)]

    # fresh public commit-API capture for 51d306c
    api = json.loads(COMMIT_API.read_text(encoding="utf-8")) if COMMIT_API.is_file() else {}
    sha_ok = api.get("sha", "").startswith("51d306c")
    msg = (api.get("commit") or {}).get("message", "")
    files = api.get("files") or []
    pipe_file = next((f for f in files if f.get("filename") == PIPELINE_REL), {})
    patch = pipe_file.get("patch") or ""
    chk("commit_51d306c_removes_fixture_generation_guard",
        sha_ok and "product cycle 40093776552" in msg
        and "if not fixture_generation and adversarial_retrieval" in patch
        and "+    if adversarial_retrieval:" in patch
        and "-    if not fixture_generation and adversarial_retrieval:" in patch,
        {"capture_path": str(COMMIT_API.relative_to(REPO)),
         "capture_sha256": sha(COMMIT_API) if COMMIT_API.is_file() else None,
         "api_sha": api.get("sha"), "message_head": msg[:80],
         "patch_has_removed_line": "-    if not fixture_generation and adversarial_retrieval:" in patch,
         "patch_has_added_line": "+    if adversarial_retrieval:" in patch})

    # measurement artifacts only re-hashed, never executed
    fals_sha, v68_sha = sha(FALSIFIER), sha(V68)
    fals = json.loads(FALSIFIER.read_text(encoding="utf-8"))
    v68 = json.loads(V68.read_text(encoding="utf-8"))
    chk("measurement_artifacts_rehashed_not_rerun",
        fals.get("verdict") == "PRODUCT_FALSIFIED"
        and v68.get("verdict") == "PRODUCT_FALSIFIED"
        and fals.get("exit_code") == 1,
        {"test_ca_falsifier_sha256": fals_sha,
         "test_ca_verdict": fals.get("verdict"),
         "v68_68_json_sha256": v68_sha, "v68_verdict": v68.get("verdict"),
         "executed_by_this_run": False})

    failed = [c["id"] for c in checks if not c["ok"]]
    rec = {
        "schema": "lex-evaluation-item1-claim-reverification/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now,
        "item": "v68 ordered item (1): report-only correction of the "
                "superseded bypass clause",
        "correction_report": "reports/evaluation/"
                             "BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
        "correction_report_edited_by_this_run": False,
        "verdict": ("ITEM1_CORRECTION_CLAIMS_REPRODUCED" if not failed
                    else "ITEM1_CLAIMS_NOT_REPRODUCED"),
        "all_checks_ok": not failed,
        "n_checks": len(checks),
        "n_failed": len(failed),
        "failed_checks": failed,
        "checks": checks,
        "pipeline_excerpt_at_mount_head": excerpt,
        "known_prior_defect_not_resolved_here": (
            "the instrument record results/evaluation/bypass_clause_correction/"
            "40113448025.json carries failed claims CC6 (file:line inventory) "
            "and CC7 (51d306c diff provenance) because 51d306c was not "
            "resolvable in the product ref at that time; this run re-verifies "
            "both through a fresh public commit-API capture and the mount tree "
            "and reports them separately rather than editing that record"),
        "falsifier_rerun": False,
        "no_174k_benchmark_rerun": True,
        "frozen_bar_moved": False,
        "serve_verdict_issued": False,
        "claim_ceiling": ("Re-verification of the already-published report-only "
                          "correction of record's factual claims against the "
                          "accepted product mount and a fresh public commit-API "
                          "capture. Adds no quality measurement, moves no bar, "
                          "issues no serve verdict."),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"item1_claim_reverification_{RUN}.json"
    p.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                 encoding="utf-8")
    print(json.dumps({"verdict": rec["verdict"], "n_checks": len(checks),
                      "failed": failed, "path": str(p.relative_to(REPO))},
                     indent=1))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
