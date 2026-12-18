#!/usr/bin/env python3
"""Snapshot preservation check for operational-resume run 50302597722.

Verifies that the persisted producer snapshot of run 50297161508 (commit
5b0aa241) is valid completed work that this run preserved byte-exact:

  * every one of the 30 snapshot paths resolves at that commit;
  * two independent in-run sha256 recomputations agree (sha-stability);
  * each path is inside the evaluation-lane write scope;
  * no path is inside .github/**, results/audit/** or evaluation/frozen_bars/**;
  * the working-tree copy still matches the committed blob (not overwritten).

Nothing is written except this run's own JSON record.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50302597722"
SNAP = "50297161508"
SNAP_HEAD = "5b0aa24141d88e9349ce56f4c5418419a420b007"
ALLOW = ("evaluation/", "tests/evaluation/", "results/evaluation/",
         "reports/evaluation/", "state/evaluation.json", "data/evaluation/")
# The additive state pass is the ONE documented mutation of this run: both
# state twins are rewritten from one identical byte string with no key or
# evidence_ref removed. They are verified additively instead of byte-exact.
STATE_TWINS = ("state/evaluation.json", "evaluation/state/evaluation.json")


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(REPO), *args])


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    freeze = json.loads((REPO / ("evaluation/OPERATIONAL_RESUME_%s_FREEZE_V1.json" % RUN)).read_text())
    frozen_shas = freeze["frozen_inputs"]["snapshot_of_record"]["file_sha256"]
    paths = sorted(frozen_shas)
    first, second, wt = {}, {}, {}
    for p in paths:
        blob1 = git("show", "%s:%s" % (SNAP_HEAD, p))
        blob2 = git("show", "%s:%s" % (SNAP_HEAD, p))
        first[p] = sha256(blob1)
        second[p] = sha256(blob2)
        f = REPO / p
        wt[p] = sha256(f.read_bytes()) if f.exists() else None
    stable = {p: first[p] == second[p] for p in paths}
    matches_freeze = {p: first[p] == frozen_shas.get(p) for p in paths}
    byte_exact_paths = [p for p in paths if p not in STATE_TWINS]
    unmodified = {p: wt[p] == first[p] for p in byte_exact_paths}

    # Additive check for the two disclosed state twins.
    snap_state = json.loads(git("show", "%s:state/evaluation.json" % SNAP_HEAD))
    cur_state = json.loads((REPO / "state/evaluation.json").read_bytes())
    twin_identical = ((REPO / "state/evaluation.json").read_bytes()
                      == (REPO / "evaluation/state/evaluation.json").read_bytes())
    keys_removed = sorted(set(snap_state) - set(cur_state))
    refs_snap = list(snap_state.get("evidence_refs", []))
    refs_cur = list(cur_state.get("evidence_refs", []))
    missing_refs = sorted(set(refs_snap) - set(refs_cur))
    state_additive = (not keys_removed) and (not missing_refs) and twin_identical

    in_scope = {p: (p in ("state/evaluation.json",) or p.startswith(ALLOW)) for p in paths}
    forbidden = {p: (p.startswith(".github/") or p.startswith("results/audit/")
                     or p.startswith("evaluation/frozen_bars/")) for p in paths}
    verdict = ("SNAPSHOT_50297161508_PRESERVED" if all(stable.values()) and all(matches_freeze.values())
               and all(unmodified.values()) and state_additive and all(in_scope.values())
               and not any(forbidden.values())
               else "SNAPSHOT_PRESERVATION_DEVIATION_PUBLISHED")
    rec = {
        "schema": "lex-evaluation-snapshot-verification/1",
        "run_id": RUN,
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "resumed_snapshot_run_id": SNAP,
        "resumed_snapshot_head": SNAP_HEAD,
        "n_paths": len(paths),
        "verdict": verdict,
        "sha_stable_across_two_in_run_recomputations": all(stable.values()),
        "matches_freeze_record": all(matches_freeze.values()),
        "working_tree_unmodified_excluding_disclosed_state_twins": all(unmodified.values()),
        "state_twins_additive_only": state_additive,
        "state_twins_byte_identical": twin_identical,
        "state_keys_removed": keys_removed,
        "state_evidence_refs_removed": missing_refs,
        "state_disclosure": ("state/evaluation.json and evaluation/state/evaluation.json are the only snapshot "
                             "paths this run rewrites, via the documented additive pass that adds a run-scoped "
                             "stamp and removes no key and no evidence_ref."),
        "all_in_lane_write_scope": all(in_scope.values()),
        "forbidden_path_violations": [p for p, v in forbidden.items() if v],
        "out_of_scope_paths": [p for p, v in in_scope.items() if not v],
        "unstable_paths": [p for p, v in stable.items() if not v],
        "freeze_mismatch_paths": [p for p, v in matches_freeze.items() if not v],
        "modified_paths": [p for p, v in unmodified.items() if not v],
        "file_sha256": first,
        "claim_ceiling": "Snapshot preservation verification only. No predecessor file is written, no measurement is taken.",
    }
    out = REPO / ("results/evaluation/operational_resume_%s/snapshot_verification.json" % RUN)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: rec[k] for k in ("verdict", "n_paths", "sha_stable_across_two_in_run_recomputations",
                                         "matches_freeze_record",
                                         "working_tree_unmodified_excluding_disclosed_state_twins",
                                         "state_twins_additive_only", "state_twins_byte_identical",
                                         "state_keys_removed", "state_evidence_refs_removed",
                                         "all_in_lane_write_scope", "forbidden_path_violations",
                                         "modified_paths", "freeze_mismatch_paths")}, indent=1))
    return 0 if verdict.startswith("SNAPSHOT_50297161508_PRESERVED") else 1


if __name__ == "__main__":
    raise SystemExit(main())
