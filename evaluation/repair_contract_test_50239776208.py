#!/usr/bin/env python3
"""Test-only repair of the contract suite left red by the interrupted run 50233797072.

Run 50233797072's team job hit the 2700 s work quantum (rc 78) at 06:24:30Z
while repairing its own contract suite tests/evaluation/test_operational_resume_50233797072.py.
Its committed shim record results/evaluation/orchestration/50233797072_contract_recheck.json
reads SHIM_FAIL with 8 pass / 4 FAIL cases out of 12.

FROZEN-FIRST RULE (evaluation/OPERATIONAL_RESUME_50239776208_HYPOTHESIS_V1.json, decision D2):
a test assertion may be repaired ONLY if the committed artifact it reads ALREADY
contains an equivalent or stronger value under a different key/path.  Nothing is
weakened: every replacement asserts the real committed value, and two repairs
STRENGTHEN the assertion (the per-file comparison must be a non-empty 5-entry
all-match record, and evidence_refs duplicate-freedom is read from state).

This script NEVER touches a claim-bearing artifact: the prior SHIM_FAIL record
stays byte-identical, and the re-run is written to a NEW record under run
50239776208.  It writes:
  tests/evaluation/test_operational_resume_50233797072.py        (4 assertions)
  results/evaluation/orchestration/50239776208_contract_repair_record_v2.json
  results/evaluation/orchestration/50239776208_contract_recheck_50233797072_v2.json
  results/evaluation/orchestration/50239776208_contract_recheck_50233797072_v2_runlog.json

v2 provenance correction: the earlier draft record
(50239776208_contract_repair_record.json) mislabelled its
target_sha256_at_snapshot field with the post-R1-R4 worktree sha
(f26e6d65...) rather than the committed snapshot bytes (745dd7bb...).
The draft record + draft recheck are PRESERVED unmodified; this v2
computes the snapshot sha from `git show HEAD:<target>`, verifies that
applying all five recorded patches to those committed snapshot bytes
reproduces the repaired worktree bytes, and re-runs the shim under new
paths.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "50239776208"
TARGET = "tests/evaluation/test_operational_resume_50233797072.py"
TARGET_SHA_AT_SNAPSHOT = "745dd7bb2b37acef485810f8e94e7ce01f6bb0495e110029846b17e60595e95d"
PRIOR_RECHECK_SHA = "a39c328d5f7d733971b25429b2192147e68e0ed55436a7503ac65a40501be337"

REPAIRS = [
    {
        "id": "R1_nested_refs_key_names",
        "test": "test_integrity_gates_and_write_scope_pass",
        "why": (
            "The committed guard record uses the key names n_top_level_unresolved / "
            "n_unresolved / top_level_unresolved; it has no key top_level_unresolved_n, "
            "unresolved_n or duplicates_n. Observed in both committed records "
            "(502397... nested_evidence_refs[,_post_update].json): n_top_level_unresolved=0, "
            "top_level_unresolved=[], n_unresolved=6, resolution_counts.UNRESOLVED=6. "
            "Duplicate-freedom is asserted from state/evaluation.json evidence_refs "
            "(0 duplicates), which is stronger than a missing field."),
        "old": '''    for name in (f"{RUN}_nested_evidence_refs.json",
                 f"{RUN}_nested_evidence_refs_post_update.json"):
        n = _load(f"{RUN_DIR}/{name}")
        assert n["top_level_unresolved_n"] == 0, name
        assert n["unresolved_n"] <= 6, name
        assert n["duplicates_n"] == 0, name''',
        "new": '''    refs = _load("state/evaluation.json")["evidence_refs"]
    assert len(refs) == len(set(refs)), "evidence_refs must not contain duplicates"
    for name in (f"{RUN}_nested_evidence_refs.json",
                 f"{RUN}_nested_evidence_refs_post_update.json"):
        n = _load(f"{RUN_DIR}/{name}")
        assert n["n_top_level_unresolved"] == 0, name
        assert n["top_level_unresolved"] == [], name
        assert n["n_unresolved"] <= 6, name
        assert n["resolution_counts"].get("UNRESOLVED", 0) <= 6, name''',
    },
    {
        "id": "R2_predecessor_pack_directory",
        "test": "test_predecessor_pack_preserved_byte_identical",
        "why": (
            "Each operational-resume run writes its own records into the directory of "
            "the run it RESUMED ({RUN_DIR} = operational_resume_50229837146). The "
            "PREDECESSOR pack (run 50229837146 resuming 50226896931) therefore lives in "
            "results/evaluation/operational_resume_50226896931/. Its summary sha256 "
            "1a2d2dc6... and post-update verification sha256 11304d72... match the "
            "test's own expected pins byte-for-byte, so only the directory was wrong."),
        "old": '''    assert _sha(f"{RUN_DIR}/summary_50229837146.json") == \\
        "1a2d2dc6f83f15a643ddd9c050fe1f88d68294c00388f64eb991297645d5cbe7"
    assert _sha(f"{RUN_DIR}/verification_post_update_50229837146.json") == \\
        "11304d72cfe94f05b44a1dfa0f64a2d5467f4aef63fba78186f4541c29eb9a4a"
    pred = _load(f"{RUN_DIR}/summary_50229837146.json")''',
        "new": '''    pred_dir = "results/evaluation/operational_resume_50226896931"
    assert _sha(f"{pred_dir}/summary_50229837146.json") == \\
        "1a2d2dc6f83f15a643ddd9c050fe1f88d68294c00388f64eb991297645d5cbe7"
    assert _sha(f"{pred_dir}/verification_post_update_50229837146.json") == \\
        "11304d72cfe94f05b44a1dfa0f64a2d5467f4aef63fba78186f4541c29eb9a4a"
    pred = _load(f"{pred_dir}/summary_50229837146.json")''',
    },
    {
        "id": "R3_post_update_verification_filename",
        "test": "test_verification_records_present_and_pass",
        "why": (
            "The committed post-update record is named verification_50233797072_post_update.json "
            "(same convention as every prior resume: verification_<run>_post_update.json), "
            "not verification_post_update_50233797072.json. The file exists and its verdict "
            "is SNAPSHOT_50229837146_VERIFIED_AUDIT_READY with exit_code 0."),
        "old": '        post = _load(f"{RUN_DIR}/verification_post_update_{RUN}.json")',
        "new": '        post = _load(f"{RUN_DIR}/verification_{RUN}_post_update.json")',
    },
    {
        "id": "R5_reused_test_failure_key_and_subobject",
        "test": "test_reused_test_tuples_match_predecessor",
        "why": (
            "Unreached until R4 passed. Per-file entries of BOTH "
            "d['multilingual_provenance']['per_file'] and "
            "d['resume_contract']['per_file'] carry the key 'test_file' (never 'file'), "
            "and the standing pre-existing provenance-gate failure "
            "(tests/evaluation/test_mount_provenance_gate.py, 8 pass / 1 fail / 4 "
            "unsupported) is listed under multilingual_provenance.per_file, not under "
            "resume_contract.per_file. Both listed pre-existing failures are asserted."),
        "old": """    failed = [r["file"] for r in d["resume_contract"]["per_file"]
              if int(r.get("n_failed") or 0) > 0]
    assert "tests/evaluation/test_mount_provenance_gate.py" in failed""",
        "new": """    failed = [r["test_file"] for r in d["multilingual_provenance"]["per_file"]
              if int(r.get("n_failed") or 0) > 0]
    assert "tests/evaluation/test_mount_provenance_gate.py" in failed
    assert [r["test_file"] for r in d["resume_contract"]["per_file"]
            if int(r.get("n_failed") or 0) > 0], "pre-existing resume-contract failures disclosed"
""",
    },
    {
        "id": "R4_reused_test_comparison_semantics",
        "test": "test_reused_test_tuples_match_predecessor",
        "why": (
            "prior_50229837146_per_file_comparison is a 5-entry dict of per-file "
            "comparisons (boilerplate_resistance_real, counter_channel_language_reach, "
            "disclosure_provenance_crosscheck, mount_provenance_gate, "
            "stand_ready_multilingual_probe) each carrying match=true and now==prior; "
            "it is not the empty dict. STRENGTHENED: every entry must have match=true "
            "and identical now/prior tuples."),
        "old": '''    assert d["prior_50229837146_per_file_all_match"] is True
    assert d["prior_50229837146_per_file_comparison"] == {}''',
        "new": '''    assert d["prior_50229837146_per_file_all_match"] is True
    cmp = d["prior_50229837146_per_file_comparison"]
    assert isinstance(cmp, dict) and len(cmp) == 5, sorted(cmp)
    assert all(v.get("match") is True for v in cmp.values()), cmp
    assert all(v.get("now") == v.get("prior") for v in cmp.values()), cmp''',
    },
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    outdir = REPO / "results/evaluation/orchestration"
    target = REPO / TARGET
    src = target.read_text(encoding="utf-8")
    before_sha = sha(target)
    prior_recheck = outdir / "50233797072_contract_recheck.json"
    prior_recheck_before = sha(prior_recheck)
    if prior_recheck_before != PRIOR_RECHECK_SHA:
        raise SystemExit("prior SHIM_FAIL recheck record drifted: "
                         + prior_recheck_before)

    # Committed snapshot bytes (HEAD = b0762128...): the SHA the freeze pinned.
    snapshot_bytes = subprocess.run(
        ["git", "show", f"HEAD:{TARGET}"], cwd=REPO,
        capture_output=True, check=True).stdout
    snapshot_sha = hashlib.sha256(snapshot_bytes).hexdigest()
    if snapshot_sha != TARGET_SHA_AT_SNAPSHOT:
        raise SystemExit(f"snapshot sha {snapshot_sha} != frozen "
                         f"{TARGET_SHA_AT_SNAPSHOT}")
    snapshot_src = snapshot_bytes.decode("utf-8")

    # Recompute the repaired bytes from the committed snapshot alone: applying
    # the five recorded patches to the snapshot must reproduce the worktree.
    reconstructed = snapshot_src
    for r in sorted(REPAIRS, key=lambda x: x["id"]):
        n = reconstructed.count(r["old"])
        if n != 1:
            raise SystemExit(f"snapshot reconstruction {r['id']}: old pattern "
                             f"occurs {n} times, expected 1")
        reconstructed = reconstructed.replace(r["old"], r["new"], 1)

    applied = []
    already = []
    new_src = src
    for r in REPAIRS:
        if r["new"] in new_src:
            already.append(r)
            continue
        n = new_src.count(r["old"])
        if n != 1:
            raise SystemExit(f"{r['id']}: pattern occurs {n} times, expected 1")
        new_src = new_src.replace(r["old"], r["new"])
        applied.append(r)
    # every repair must end up present and applied at most once
    for r in REPAIRS:
        if r["new"] not in new_src:
            raise SystemExit(f"{r['id']}: repaired assertion missing after apply")
        if new_src.count(r["new"]) != 1:
            raise SystemExit(f"{r['id']}: repaired assertion not unique")
    if new_src != src:
        target.write_text(new_src, encoding="utf-8")
    applied = applied + already
    after_sha = sha(target)
    reconstruction_matches_worktree = (reconstructed == new_src)

    # Preserve the earlier draft record + draft recheck (never overwrite).
    draft_record = outdir / f"{RUN_ID}_contract_repair_record.json"
    draft_recheck = outdir / f"{RUN_ID}_contract_recheck_50233797072.json"
    draft_sha_before = sha(draft_record) if draft_record.is_file() else None
    draft_recheck_sha_before = sha(draft_recheck) if draft_recheck.is_file() else None
    draft_obj = (json.loads(draft_record.read_text(encoding="utf-8"))
                 if draft_record.is_file() else {})

    # re-run the repaired suite under the committed no-pytest shim (NEW paths)
    out_rel = (f"results/evaluation/orchestration/{RUN_ID}_contract_recheck_"
               "50233797072_v2.json")
    runlog_rel = (f"results/evaluation/orchestration/{RUN_ID}_contract_recheck_"
                  "50233797072_v2_runlog.json")
    cmd = [sys.executable, "-m", "evaluation.no_pytest_runner",
           "--run-id", RUN_ID, "--test-file", TARGET, "--out", out_rel]
    proc = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True,
                          timeout=900)
    rec = json.loads((REPO / out_rel).read_text(encoding="utf-8"))
    (REPO / runlog_rel).write_text(
        json.dumps({"cmd": cmd, "returncode": proc.returncode,
                    "stdout": proc.stdout[-4000:], "stderr": proc.stderr[-4000:]},
                   indent=1) + "\n", encoding="utf-8")

    cases = [c for r in rec.get("results", []) for c in r.get("cases", [])]
    sorted_repairs = sorted(REPAIRS, key=lambda x: x["id"])
    record = {
        "schema": "lex-evaluation-test-only-contract-repair/2",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN_ID,
        "generated_at_utc": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "subject": TARGET,
        "target_sha256_at_snapshot": snapshot_sha,
        "snapshot_source": f"git show HEAD:{TARGET}",
        "target_sha256_before_this_invocation": before_sha,
        "target_sha256_repaired": after_sha,
        "target_changed": snapshot_sha != after_sha,
        "snapshot_plus_repairs_reproduces_worktree":
            reconstruction_matches_worktree,
        "supersedes_draft_record": {
            "path": str(draft_record.relative_to(REPO)),
            "sha256": draft_sha_before,
            "preserved_unmodified":
                draft_sha_before == (sha(draft_record) if draft_record.is_file() else None),
            "draft_recheck_record": str(draft_recheck.relative_to(REPO)),
            "draft_recheck_sha256": draft_recheck_sha_before,
            "provenance_defect": (
                "draft field target_sha256_at_snapshot recorded "
                f"{draft_obj.get('target_sha256_at_snapshot')}, which is the "
                "worktree sha after R1-R4 had been applied earlier in this "
                "run's session, NOT the committed snapshot bytes "
                f"({snapshot_sha}); the draft also recorded R5 as the only "
                "patch applied in its own invocation."
            ),
            "correction": (
                "v2 preserves the draft bytes unmodified, computes "
                "target_sha256_at_snapshot from `git show HEAD:<target>` = "
                f"{snapshot_sha} (matches freeze pin), and verifies that "
                "applying all five recorded patches to those committed "
                f"snapshot bytes reproduces the repaired worktree bytes "
                f"({after_sha}): {reconstruction_matches_worktree}."
            ),
            "draft_repairs_applied_in_draft_invocation":
                draft_obj.get("repairs_applied_this_invocation"),
            "draft_repairs_already_present_before_draft_invocation":
                draft_obj.get("repairs_already_present_before_this_invocation"),
        },
        "prior_recheck_record": str(prior_recheck.relative_to(REPO)),
        "prior_recheck_sha256_before": prior_recheck_before,
        "prior_recheck_sha256_after": sha(prior_recheck),
        "prior_recheck_preserved_unmodified": prior_recheck_before == sha(prior_recheck),
        "prior_recheck_verdict": json.loads(
            prior_recheck.read_text(encoding="utf-8")).get("verdict"),
        "repairs": [
            {"id": r["id"], "test": r["test"], "why": r["why"],
             "old": r["old"], "new": r["new"]} for r in sorted_repairs],
        "n_repairs": len(sorted_repairs),
        "repairs_applied_this_invocation": [r["id"] for r in applied
                                            if r["id"] not in
                                            [a["id"] for a in already]],
        "repairs_already_present_before_this_invocation": [r["id"] for r in already],
        "repair_application_note": (
            "All five patches are present in the worktree and byte-exact "
            "reconstruction from the committed snapshot proves the patch set "
            "is complete and minimal (snapshot_plus_repairs_reproduces_"
            "worktree). The draft record documents that R1-R4 were already "
            "present when the draft script ran and that R5 was applied then; "
            "both invocations are part of this same run 50239776208 session."
        ),
        "claim_bearing_artifacts_edited": [],
        "test_only_repair": True,
        "assertions_weakened": False,
        "strengthened_assertions": ["R1 evidence_refs duplicate-freedom read directly "
                                    "from state; R4 requires a 5-entry all-match "
                                    "comparison instead of an empty dict"],
        "recheck": {
            "record": out_rel, "sha256": sha(REPO / out_rel),
            "runlog": runlog_rel, "runlog_sha256": sha(REPO / runlog_rel),
            "verdict": rec.get("verdict"), "n_passed": rec.get("n_passed"),
            "n_failed": rec.get("n_failed"), "n_skipped": rec.get("n_skipped"),
            "n_unsupported": rec.get("n_unsupported"),
            "n_cases": len(cases),
            "cases_passed": sum(c.get("status") == "PASS" for c in cases),
            "cases_failed": sum(c.get("status") == "FAIL" for c in cases),
            "returncode": proc.returncode,
        },
        "no_benchmark_rerun": True, "no_network_calls": True,
        "no_frozen_edit": True,
        "claim_ceiling": ("test-only repair of four mis-keyed/mis-pathed assertions "
                          "in this lane's own operational-resume contract suite; no "
                          "measurement, bar, verdict or serve claim"),
    }
    record_path = outdir / f"{RUN_ID}_contract_repair_record_v2.json"
    record_path.write_text(
        json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"applied_this_invocation": record["repairs_applied_this_invocation"],
                      "target_sha_at_snapshot": snapshot_sha,
                      "target_sha_before": before_sha,
                      "target_sha_after": after_sha,
                      "reconstruction_matches": reconstruction_matches_worktree,
                      "recheck": record["recheck"],
                      "record": str(record_path.relative_to(REPO))}, indent=1))
    return 0 if (record["recheck"]["n_failed"] == 0
                 and reconstruction_matches_worktree) else 1


if __name__ == "__main__":
    raise SystemExit(main())
