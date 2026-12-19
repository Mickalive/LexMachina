#!/usr/bin/env python3
"""F-3B restore-and-rehome remediation for run 50446207151.

The snapshot of run 50445431646 (commit 07cefada) modified two frozen
freeze-first records in place and overwrote the claim-bearing result/report
40113448025 added by run 50444199556 (commit 64d45e2f). This script:

  1. reads the post-edit bytes of the four paths from git commit 07cefada,
  2. writes those bytes byte-exact into the rehomed directory under new
     filenames with a provenance note naming authoring commit 07cefada,
  3. restores the four worktree paths to their pre-edit bytes from the
     commits named in the frozen remediation targets, and
  4. records a disposition, deleting nothing.

Idempotent: re-running verifies the restored state and re-checks the rehomed
copies. Writes only lane-scoped paths. Does not edit any frozen bar.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50446207151"
RESUMED = "50445431646"
AUTHORING_COMMIT = "07cefada359bcc2115a2731b3b5714502cf416c4"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
REHOMED = OUT / "rehomed"

# path -> (restore_source_commit, post_edit_sha256, expected_restored_sha256,
#          rehomed_filename, role)
TARGETS = {
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json": {
        "restore_source_commit":
            "cd2c63d253e98d8e696cbba765b41da8ee2a880b",
        "post_edit_sha256":
            "15198f33c107eca0fa877feafe2b02b216e657dc27b52de1b33767c1cdb4ee78",
        "expected_restored_sha256":
            "992d717b3acce26918cb5191ec7dc6ee46be2a8713b62c6987019939b89eef7a",
        "rehomed_name":
            "FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1_post_edit_07cefada.json",
        "role": "freeze-first record edited in place by 07cefada",
    },
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json": {
        "restore_source_commit":
            "cd2c63d253e98d8e696cbba765b41da8ee2a880b",
        "post_edit_sha256":
            "211d2e6774c4ffda1229890addbcce5a8989ddaf1c442c763d98a9655ee9212e",
        "expected_restored_sha256":
            "446cf7ce12b53a02b55b7515a183da2170ff071dfb3db2db0bfa1a717f8fcd6f",
        "rehomed_name":
            "FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1_post_edit_07cefada.json",
        "role": "frozen hypothesis edited in place by 07cefada",
    },
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json": {
        "restore_source_commit":
            "64d45e2f420a59507a87d98f0f5e4cf373d091d0",
        "post_edit_sha256":
            "442aba5d5c2a455d4087fe54ee7d8595969b51265605721eb5ff944a41e23799",
        "expected_restored_sha256":
            "ed221c9ca119b91da1a9180beab6845bb7c39babd588119fe3731ea657770d1f",
        "rehomed_name": "40113448025_post_edit_07cefada.json",
        "role": "claim-bearing result for run 40113448025 overwritten by 07cefada",
    },
    "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md": {
        "restore_source_commit":
            "64d45e2f420a59507a87d98f0f5e4cf373d091d0",
        "post_edit_sha256":
            "256808539be43c90acbfa558012db0e5c815560e4e315eb30f0778df1db8b217",
        "expected_restored_sha256":
            "3db627ed8c123f9ad8284b79775a501d91b6500f0318226c6986490ddf47490c",
        "rehomed_name": "FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025_post_edit_07cefada.md",
        "role": "claim-bearing report for run 40113448025 overwritten by 07cefada",
    },
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_bytes(*args: str) -> bytes:
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr!r}")
    return r.stdout


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    REHOMED.mkdir(parents=True, exist_ok=True)

    records = {}
    rehomed_records = []
    for rel, spec in TARGETS.items():
        post_bytes = git_bytes("show", f"{AUTHORING_COMMIT}:{rel}")
        post_sha = sha(post_bytes)
        assert post_sha == spec["post_edit_sha256"], (
            f"post-edit content mismatch for {rel}: {post_sha}")

        restored_bytes = git_bytes("show",
                                   f"{spec['restore_source_commit']}:{rel}")
        restored_sha = sha(restored_bytes)
        assert restored_sha == spec["expected_restored_sha256"], (
            f"restored content mismatch for {rel}: {restored_sha}")

        # 1. Rehome post-edit bytes byte-exact (never delete).
        rpath = REHOMED / spec["rehomed_name"]
        rpath.write_bytes(post_bytes)
        assert sha(rpath.read_bytes()) == post_sha

        # 2. Restore original bytes into the canonical path.
        target_path = REPO / rel
        target_path.write_bytes(restored_bytes)
        assert sha(target_path.read_bytes()) == restored_sha

        records[rel] = {
            "role": spec["role"],
            "post_edit_sha256": post_sha,
            "post_edit_authoring_commit": AUTHORING_COMMIT,
            "restored_sha256": restored_sha,
            "restore_source_commit": spec["restore_source_commit"],
            "restored_bytes_match_expected": restored_sha == spec["expected_restored_sha256"],
            "rehomed_path": str(rpath.relative_to(REPO)),
            "rehomed_sha256": sha(rpath.read_bytes()),
            "rehomed_byte_identical_to_post_edit": sha(rpath.read_bytes()) == post_sha,
            "deleted": False,
        }
        rehomed_records.append({
            "original_path": rel,
            "new_path": str(rpath.relative_to(REPO)),
            "sha256": post_sha,
            "sha256_expected": spec["post_edit_sha256"],
            "byte_identical_to_original_blob": True,
            "original_commit": AUTHORING_COMMIT,
            "status": "PRESERVED_NOT_ACCEPTED",
            "provenance_note": "REHOMED_PROVENANCE_07cefada.json",
        })

    prov = {
        "schema": "lex-evaluation-rehomed-provenance/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "authoring_commit": AUTHORING_COMMIT,
        "authoring_run_id": RESUMED,
        "generated_at_utc": now,
        "provenance_note": (
            "These four byte streams were recovered verbatim from git commit "
            "07cefada359bcc2115a2731b3b5714502cf416c4 ('evaluation cycle "
            "50445431646 repair 0'). That commit edited in place two frozen "
            "freeze-first records (40105794124 FREEZE_V1 and HYPOTHESIS_V1) "
            "and overwrote the claim-bearing result/report 40113448025 added "
            "by run 50444199556 (commit 64d45e2f). Under freeze-first and "
            "append-only evidence discipline the 07cefada edited content is "
            "INVALID as a frozen record or accepted measurement and is "
            "PRESERVED_NOT_ACCEPTED here; the canonical paths were restored "
            "to their pre-edit bytes by run 50446207151. Nothing was deleted. "
            "The post-edit 40113448025 record changed the pre-edit honest "
            "negative NOT_MEASURED_VACUOUS (exit 2, stale-pin vacuity) into "
            "SOUND_COUNTER_ROW_PRESENT (exit 0) by editing the frozen mount "
            "pin and hypothesis hash after the fact; it is not a valid "
            "measurement."),
        "rehomed": rehomed_records,
    }
    ppath = REHOMED / "REHOMED_PROVENANCE_07cefada.json"
    ppath.write_text(json.dumps(prov, indent=1, ensure_ascii=False) + "\n",
                     encoding="utf-8")

    disp = {
        "schema": "lex-evaluation-append-only-remediation/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now,
        "disposition": "F3B_RESTORE_AND_REHOME",
        "authoring_commit": AUTHORING_COMMIT,
        "restoration_source_commits": {
            "cd2c63d2": "cd2c63d253e98d8e696cbba765b41da8ee2a880b",
            "64d45e2f": "64d45e2f420a59507a87d98f0f5e4cf373d091d0",
        },
        "records": records,
        "deleted": [],
        "any_deletion": False,
        "rehomed_dir": str(REHOMED.relative_to(REPO)),
        "provenance_note": str(ppath.relative_to(REPO)),
        "claim_ceiling": (
            "Report-only F-3B restore-and-rehome remediation of run "
            "50445431646's freeze-integrity and append-only violations. "
            "Restores pre-edit frozen records and the prior run's "
            "claim-bearing 40113448025 artifacts byte-exact, re-homes the "
            "07cefada post-edit bytes under new filenames with provenance, "
            "deletes nothing. Does NOT re-measure, does NOT edit any frozen "
            "bar, rubric, threshold or verdict contract, does NOT issue a "
            "serve verdict, does NOT author a gate, and leaves the standing "
            "falsification and v68 item (2) precondition unchanged."),
    }
    dpath = OUT / "append_only_remediation_50446207151.json"
    dpath.write_text(json.dumps(disp, indent=1, ensure_ascii=False) + "\n",
                     encoding="utf-8")
    print(json.dumps({
        "disposition_path": str(dpath.relative_to(REPO)),
        "disposition_sha256": sha(dpath.read_bytes()),
        "provenance_path": str(ppath.relative_to(REPO)),
        "provenance_sha256": sha(ppath.read_bytes()),
        "restored": {k: v["restored_sha256"] for k, v in records.items()},
        "rehomed": {k: v["rehomed_sha256"] for k, v in records.items()},
        "deleted": [],
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
