#!/usr/bin/env python3
"""Byte-exact relocation/quarantine of defects persisted in snapshot e643cf9b.

1. resume_report.py (out-of-lane root script that caused run 50432451181's
   workflow step-9 write-scope failure) -> results/evaluation/_scratch_namespaced/
   50432451181/resume_report.py
2. stale/mislabeled report + three verification JSONs -> results/evaluation/
   _quarantine_namespaced/50432451181/ (byte identical; never deleted; never
   overwritten in place)

Uses `git mv` so the working tree stays clean after commit and writes
results/evaluation/operational_resume_50432451181/RELOCATION_RECORD.json.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50433486525"
RESUMED = "50432451181"
SNAPSHOT = "e643cf9b52c90fbaf253242f374564521ba24e89"
SNAPSHOT_PARENT = "b317f438c6c602b6c1b14a1149565605cf297411"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
FREEZE = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"

ITEMS = [
    {
        "source_path": "resume_report.py",
        "preserved_copy": "results/evaluation/_scratch_namespaced/50432451181/resume_report.py",
        "disposition": ("out-of-lane_root_generator_script_relocated_byte_exact_"
                        "into_lane_scratch_namespace; not deleted; not cited as a "
                        "claim or measurement"),
        "reason": ("outside the lane write allow-list; only out-of-lane path in "
                   "snapshot delta b317f438..e643cf9b; caused run 50432451181 "
                   "workflow step 9 'Enforce lane write scope' exit 3"),
        "removed_from_claim_tree": True,
    },
    {
        "source_path": "reports/evaluation/OPERATIONAL_RESUME_50429163967_AUDIT_READY.md",
        "preserved_copy": ("results/evaluation/_quarantine_namespaced/50432451181/"
                           "OPERATIONAL_RESUME_50429163967_AUDIT_READY.md"),
        "disposition": ("stale_mislabeled_report_quarantined_byte_exact; "
                        "superseded by this run's report and true public-REST "
                        "diagnosis; original bytes preserved"),
        "reason": ("false rc-78 quantum diagnosis for 50429163967 (actual failure: "
                   "audit step 5 exit 1); cites wrong snapshot efd859b9 and prior "
                   "final_checks_50424126605 / verification scripts"),
        "removed_from_claim_tree": True,
    },
    {
        "source_path": "results/evaluation/operational_resume_50429163967/snapshot_analysis_50429163967.json",
        "preserved_copy": ("results/evaluation/_quarantine_namespaced/50432451181/"
                           "snapshot_analysis_50429163967.json"),
        "disposition": "stale_mislabeled_json_quarantined_byte_exact; superseded",
        "reason": ("schema /1 copy describing prior-run delta 3dc59e06..efd859b9 "
                   "and produced_by_run_id 50429163967/resumed 50424126605; does "
                   "not describe snapshot e643cf9b"),
        "removed_from_claim_tree": True,
    },
    {
        "source_path": "results/evaluation/operational_resume_50429163967/state_validation_50424126605_final.json",
        "preserved_copy": ("results/evaluation/_quarantine_namespaced/50432451181/"
                           "state_validation_50424126605_final.json"),
        "disposition": "stale_mislabeled_json_quarantined_byte_exact; superseded",
        "reason": ("claims produced_by_run_id 50424126605 / resumed 50422558661 "
                   "phase final at 02:38:50Z; not a validation record of run "
                   "50432451181 or 50429163967"),
        "removed_from_claim_tree": True,
    },
    {
        "source_path": "results/evaluation/operational_resume_50429163967/write_scope_50424126605_final.json",
        "preserved_copy": ("results/evaluation/_quarantine_namespaced/50432451181/"
                           "write_scope_50424126605_final.json"),
        "disposition": "stale_mislabeled_json_quarantined_byte_exact; superseded",
        "reason": ("claims produced_by_run_id 50429163967 / resumed 50424126605 "
                   "and PASS with 1 observed path (state_validation only), while "
                   "resume_report.py was present out of lane at step 9; not a "
                   "genuine final write-scope record"),
        "removed_from_claim_tree": True,
    },
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    records = []
    for item in ITEMS:
        src = REPO / item["source_path"]
        dst = REPO / item["preserved_copy"]
        snapshot_sha = freeze["pins"][item["source_path"]]["sha256"]
        before_sha = sha(src) if src.is_file() else None
        assert before_sha == snapshot_sha, (
            f"{item['source_path']}: pre-relocation bytes {before_sha} != "
            f"freeze snapshot pin {snapshot_sha}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.exists():
            if dst.exists():
                raise RuntimeError(f"destination exists: {dst}")
            subprocess.run(["git", "mv", str(src.relative_to(REPO)),
                            str(dst.relative_to(REPO))], cwd=REPO, check=True)
            action = "git_mv"
        else:
            action = "already_relocated"
        after_sha = sha(dst) if dst.is_file() else None
        records.append({
            "source_path": item["source_path"],
            "preserved_copy": item["preserved_copy"],
            "source_sha256_at_snapshot": snapshot_sha,
            "source_sha256_before_relocation": before_sha,
            "preserved_copy_sha256": after_sha,
            "byte_identical": before_sha == after_sha == snapshot_sha,
            "source_bytes": dst.stat().st_size if dst.is_file() else None,
            "status_at_snapshot": "A",
            "disposition": item["disposition"],
            "reason": item["reason"],
            "removed_from_claim_tree": item["removed_from_claim_tree"],
            "removed_this_invocation": action == "git_mv",
            "relocation_action": action,
            "source_path_present_after": src.exists(),
            "parent_had_path": False,
        })

    # leave a non-claim notice where the stale results directory stood
    notice = REPO / "results/evaluation/operational_resume_50429163967/RELOCATION_NOTICE.md"
    notice.parent.mkdir(parents=True, exist_ok=True)
    notice.write_text(
        "# Relocation notice — results/evaluation/operational_resume_50429163967/\n\n"
        "The three stale/mislabeled JSON verification artifacts that occupied this\n"
        "directory at snapshot e643cf9b (produced by run 50432451181) were\n"
        f"relocated byte-for-byte on {now} by operational-resume run {RUN} into\n"
        "`results/evaluation/_quarantine_namespaced/50432451181/`.\n\n"
        "They carried prior-cycle run ids and a false rc-78 diagnosis for run\n"
        "50429163967; their bytes are preserved unchanged in quarantine and they\n"
        "are superseded by the true public-REST diagnosis in\n"
        "`results/evaluation/operational_resume_50432451181/diagnosis.json` and\n"
        "`reports/evaluation/OPERATIONAL_RESUME_50432451181_AUDIT_READY.md`.\n\n"
        "Full provenance and sha256 checks: "
        "`results/evaluation/operational_resume_50432451181/RELOCATION_RECORD.json`.\n",
        encoding="utf-8")
    notice_sha = sha(notice)

    rec = {
        "schema": "lex-evaluation-operational-resume-relocation/2",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "snapshot_commit": SNAPSHOT,
        "snapshot_parent": SNAPSHOT_PARENT,
        "generated_at_utc": now,
        "why": ("Snapshot e643cf9b persisted one out-of-lane root generator script "
                "(resume_report.py) that caused run 50432451181's workflow step-9 "
                "write-scope failure, plus four stale/mislabeled verification "
                "artifacts generated with prior-cycle constants. Valid retrieval/"
                "counter-authority benchmark artifacts are NOT relocated and are "
                "left byte-exact in place pending verification. Every defective "
                "byte is preserved byte-exact inside the lane namespace; nothing "
                "is deleted."),
        "git_provenance": {
            "snapshot_commit": SNAPSHOT,
            "author": "lex-evaluation-team <lex-team@autonomous.local>",
            "subject": git("log", "-1", "--format=%s", SNAPSHOT),
        },
        "items": records,
        "relocation_notice": {
            "path": str(notice.relative_to(REPO)),
            "sha256": notice_sha,
        },
        "originals_deleted": False,
        "preserved_byte_exact": all(r["byte_identical"] for r in records),
        "frozen_edits": False,
        "benchmark_artifacts_untouched": True,
        "claim_ceiling": ("Relocation/quarantine and disclosure only; quarantined "
                          "files are not evidence for any claim and are superseded "
                          "by this run's corrected records."),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / "RELOCATION_RECORD.json"
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "items": [{"source": r["source_path"], "copy": r["preserved_copy"],
                   "byte_identical": r["byte_identical"],
                   "present_after": r["source_path_present_after"]}
                  for r in records],
        "originals_deleted": False,
        "preserved_byte_exact": rec["preserved_byte_exact"],
    }, indent=1))
    return 0 if rec["preserved_byte_exact"] and not any(
        r["source_path_present_after"] for r in records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
