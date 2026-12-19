#!/usr/bin/env python3
"""Independent re-verification of the v68 ordered item-(1) correction-of-record
claims for operational-resume run 50448456158.

The correction of record (report-only, already published) is NOT edited or
re-derived; this script only re-checks its factual claims against:
  (a) the frozen correction report bytes (re-hash),
  (b) the accepted product mount head fe3e1030 and the accepted bundle
      results/product/offline_slice/20261024T142517Z/rent-default.bundle.json,
  (c) the product source tree at mount head,
  (d) the fresh public GitHub commit API capture for 51d306c
      (results/evaluation/orchestration/50446207151_github_api_recheck/
      commit_51d306c.json).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50448456158"
RESUMED = "50446207151"
MOUNT = Path("/tmp/lex_accepted/product")
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}/item1_claim_reverification_{RUN}.json"
CORRECTION = REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
CORRECTION_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
BUNDLE_REL = "results/product/offline_slice/20261024T142517Z/rent-default.bundle.json"
BUNDLE_SHA = "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9"
MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
RULES_LABEL_SHA = "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
COMMIT_API = REPO / f"results/evaluation/orchestration/{RESUMED}_github_api_recheck/commit_51d306c.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True,
                          text=True).stdout


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    checks = []

    def chk(cid: str, ok: bool, detail) -> None:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    # (a) correction report bytes
    rep_sha = sha(CORRECTION) if CORRECTION.is_file() else None
    chk("correction_report_present_and_byte_stable",
        rep_sha == CORRECTION_SHA, {"sha256": rep_sha, "expected": CORRECTION_SHA})

    # (b) accepted product mount + bundle
    mount_head = git(MOUNT, "rev-parse", "HEAD").strip()
    chk("product_mount_head_is_fe3e1030", mount_head == MOUNT_HEAD,
        {"mount_head": mount_head, "expected": MOUNT_HEAD})
    bundle_path = MOUNT / BUNDLE_REL
    bsha = sha(bundle_path) if bundle_path.is_file() else None
    chk("bundle_sha_matches_correction_note", bsha == BUNDLE_SHA,
        {"path": BUNDLE_REL, "sha256": bsha, "expected": BUNDLE_SHA})

    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    ces = ((bundle.get("provenance") or {}).get("counter_evidence_span") or {})
    expected_span = {
        "applied": True, "n_candidates": 1, "n_selected": 0, "n_abstained": 1,
        "abstained_ids": ["gr_gerichte_ERZ 2010 25"],
        "abstention_reasons": {"pivot_absent": 1},
        "frozen_rules_sha256": RULES_LABEL_SHA,
    }
    actual_span = {k: ces.get(k) for k in expected_span}
    chk("bundle_provenance_counter_evidence_span_matches_note",
        actual_span == expected_span, {"actual": actual_span,
                                       "expected": expected_span})

    row = next((d for d in bundle.get("decisions", [])
                if d.get("decision_id") == "gr_gerichte_ERZ 2010 25"), None)
    row_ok = (row is not None
              and row.get("counter_evidence_verified") is True
              and row.get("counter_status") == "candidate-limiting"
              and row.get("counter_uncertainty") == 0.2
              and str(row.get("counter_evidence", "")).startswith(
                  "Kantonsgericht von Graub\u00fcnden"))
    full_head = str(row.get("full_text", ""))[:120] if row else None
    row_detail = {
        "present": row is not None,
        "counter_evidence_verified": row.get("counter_evidence_verified") if row else None,
        "counter_status": row.get("counter_status") if row else None,
        "counter_uncertainty": row.get("counter_uncertainty") if row else None,
        "counter_evidence_head": (str(row.get("counter_evidence", ""))[:120]
                                  if row else None),
        "full_text_head": full_head,
        "full_text_starts_with_letterhead": bool(
            full_head and full_head.startswith("Kantonsgericht von Graub\u00fcnden")),
        "span_selected": (row.get("counter_evidence_span") or {}).get("selected")
        if row else None,
        "span_reason_code": (row.get("counter_evidence_span") or {}).get("reason_code")
        if row else None,
    }
    chk("defective_row_still_verified_with_letterhead_incumbent", row_ok, row_detail)

    # (c) product source tree at mount head
    pipe = MOUNT / "product/query/pipeline.py"
    lines = pipe.read_text(encoding="utf-8").splitlines()
    call_lines = [i for i, l in enumerate(lines, 1)
                  if "apply_verified_span_selection(" in l]
    guarded = []
    for i in call_lines:
        window = lines[max(0, i - 12):i]
        guarded.append({
            "call_line": i,
            "preceding_if_lines": [
                {"line": max(0, i - 12) + j + 1, "text": t}
                for j, t in enumerate(window)
                if t.strip().startswith("if ")],
            "any_not_fixture_guard_in_window": any(
                "not fixture_generation" in t and "adversarial_retrieval" in t
                for t in window),
        })
    chk("span_seam_call_unguarded_on_fixture_mode_at_mount_head",
        bool(call_lines) and all(not g["any_not_fixture_guard_in_window"] for g in guarded),
        {"pipeline_sha256": sha(pipe), "call_lines": call_lines,
         "guarded_windows": guarded})
    excerpt = [{"line": i, "text": lines[i - 1]}
               for i in range(max(1, call_lines[0] - 6), min(len(lines), call_lines[0] + 10) + 1)] \
        if call_lines else []

    # (d) commit 51d306c via fresh public API capture
    c51 = json.loads(COMMIT_API.read_text(encoding="utf-8"))
    patch = ""
    for f in c51.get("files", []) or []:
        if f.get("filename") == "product/query/pipeline.py":
            patch = f.get("patch") or ""
    commit_ok = (
        str(c51.get("sha", "")).startswith("51d306c")
        and "if not fixture_generation and adversarial_retrieval" in patch
        and "-    if not fixture_generation" in patch
    )
    chk("commit_51d306c_removes_fixture_generation_guard", commit_ok,
        {"sha": c51.get("sha"),
         "message": (c51.get("commit") or {}).get("message"),
         "patch_excerpt_head": patch[:600],
         "commit_api_capture": str(COMMIT_API.relative_to(REPO)),
         "commit_api_capture_sha256": sha(COMMIT_API)})

    verdict = ("ITEM1_CORRECTION_CLAIMS_REPRODUCED"
               if all(c["ok"] for c in checks) else "ITEM1_CLAIM_MISMATCH")
    rec = {
        "schema": "lex-evaluation-item1-claim-reverification/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now,
        "item": "v68 ordered item (1): report-only correction of the superseded bypass clause",
        "correction_report": str(CORRECTION.relative_to(REPO)),
        "verdict": verdict,
        "all_checks_ok": all(c["ok"] for c in checks),
        "checks": checks,
        "pipeline_excerpt_at_mount_head": excerpt,
        "note_commit_object": (
            "51d306c is not resolvable as a git object in the shallow product ref "
            "available locally; the commit was independently re-verified through "
            "the fresh public GitHub commit API capture committed beside this "
            "record. The current accepted mount tree (head fe3e1030) line evidence "
            "is independent confirmation of the same fact."),
        "no_edit_of_correction_report": rep_sha == CORRECTION_SHA,
        "frozen_bar_moved": False,
        "serve_verdict_issued": False,
        "claim_ceiling": (
            "Re-verification of the already-published report-only correction of "
            "record's factual claims against the accepted product mount and "
            "public commit API. Adds no quality measurement, moves no bar, "
            "issues no serve verdict."),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({"verdict": verdict,
                      "failed": [c["id"] for c in checks if not c["ok"]],
                      "n_checks": len(checks)}, indent=1))
    return 0 if rec["all_checks_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
