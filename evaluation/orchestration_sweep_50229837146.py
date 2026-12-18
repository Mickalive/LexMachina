#!/usr/bin/env python3
"""Build the cross-lane audit-leg control sweep for run 50229837146.

Reads ONLY the committed descriptive captures under
results/evaluation/orchestration/50229837146_github_api/ (plus prior committed
captures for annotation reuse, copied byte-identically with provenance) and
writes audit_leg_control_sweep.json in that directory, updating MANIFEST.json
with the reused annotation files. No network call, no claim-bearing verdict.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = 50229837146
RESUMED = 50226896931
OUT = REPO / f"results/evaluation/orchestration/{RUN_ID}_github_api"
PRIOR_API_DIRS = [
    REPO / "results/evaluation/orchestration/50226896931_github_api",
    REPO / "results/evaluation/orchestration/50223369084_github_api",
]
ALL_PRIOR_API_DIRS = sorted(
    p for p in (REPO / "results/evaluation/orchestration").glob("*_github_api")
    if p.name != f"{RUN_ID}_github_api"
)
SNAPSHOT_HEAD = "7a20fb1e3d44ff771122056fc06b789d537c8a91"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def dur(j: dict):
    try:
        from datetime import datetime as dt
        a = dt.fromisoformat(j["started_at"].replace("Z", "+00:00"))
        b = dt.fromisoformat(j["completed_at"].replace("Z", "+00:00"))
        return int((b - a).total_seconds())
    except Exception:
        return -1


def ann_list(files: list[Path]) -> list[dict]:
    out = []
    for p in sorted(files):
        data = json.loads(p.read_text(encoding="utf-8"))
        for a in data:
            out.append({
                "level": a.get("annotation_level"),
                "message": a.get("message", ""),
                "start_line": a.get("start_line"),
            })
    return out


def classify(team, audit, t_anns, a_anns):
    asteps = [s["name"] for s in audit.get("steps", []) if s.get("conclusion") == "failure"]
    tsteps = [s["name"] for s in team.get("steps", []) if s.get("conclusion") == "failure"]
    a_msgs = [a["message"] for a in a_anns]
    t_msgs = [a["message"] for a in t_anns]
    if (audit.get("conclusion") == "failure"
            and asteps == ["Independent audit"]
            and any("Process completed with exit code 1." in m for m in a_msgs)):
        return "AUDIT_LEG_FAILURE_EXIT_1"
    if team.get("conclusion") == "failure":
        if (any("LEX_ZERO_DELTA_REPAIR" in m for m in t_msgs)
                or any("Process completed with exit code 67." in m for m in t_msgs)):
            return "ZERO_DELTA_REPAIR_EXIT_67"
        if any("LEX_WORK_QUANTUM_EXPIRED seconds=2700" in m for m in t_msgs):
            return "WORK_QUANTUM_EXPIRED_EXIT_78"
        if any(m.strip() == "Process completed with exit code 78." for m in t_msgs):
            return "WORK_QUANTUM_EXPIRED_EXIT_78"
        if "Run lane cycle" in tsteps and dur(team) >= 2500:
            return "WORK_QUANTUM_EXPIRED_EXIT_78"
    return "OTHER_OR_UNCLASSIFIED"


def main() -> int:
    manifest_path = OUT / "MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files = manifest.setdefault("files", {})

    ids = manifest["sweep_run_ids"]

    def copy_prior_annotations(rid: str, name: str, jid: int | None) -> None:
        if not jid:
            return
        if list(OUT.glob(f"annotations_sweep_{name}_{rid}_*.json")):
            return
        jid_s = str(jid)
        for d in ALL_PRIOR_API_DIRS:
            for f in sorted(d.glob(f"annotations_*{jid_s}*.json")):
                b = f.read_bytes()
                out_name = f"annotations_sweep_{name}_{rid}_{jid}.json"
                (OUT / out_name).write_bytes(b)
                files[out_name] = {
                    "url": f"prior capture {f.relative_to(REPO)}",
                    "http_status": 200, "bytes": len(b), "sha256": sha(b),
                    "reused_from": str(f.relative_to(REPO)),
                }
                return

    rows = []
    for rid in ids:
        run = json.loads((OUT / f"sweep_run_{rid}.json").read_text(encoding="utf-8"))
        jobs_doc = json.loads((OUT / f"sweep_jobs_{rid}.json").read_text(encoding="utf-8"))
        by = {j["name"]: j for j in jobs_doc.get("jobs", [])}
        team = by.get("team", {})
        audit = by.get("audit", {})
        copy_prior_annotations(rid, "team", team.get("id"))
        copy_prior_annotations(rid, "audit", audit.get("id"))
        integrate = by.get("integrate", {})
        resilience = by.get("resilience", {})
        t_anns = ann_list(sorted(OUT.glob(f"annotations_sweep_team_{rid}_*.json")))
        a_anns = ann_list(sorted(OUT.glob(f"annotations_sweep_audit_{rid}_*.json")))
        lane = "evaluation" if "evaluation" in str(run.get("name", "")).lower() else (
            "product" if "product" in str(run.get("name", "")).lower() else "other")
        row = {
            "run_id": rid,
            "name": run.get("name"),
            "lane": lane,
            "head_sha": run.get("head_sha"),
            "run_conclusion": run.get("conclusion"),
            "created_at": run.get("created_at"),
            "team": {
                "id": team.get("id"),
                "conclusion": team.get("conclusion"),
                "duration_s": dur(team) if team else -1,
                "failed_steps": [s["name"] for s in team.get("steps", [])
                                 if s.get("conclusion") == "failure"],
                "skipped_steps": [s["name"] for s in team.get("steps", [])
                                  if s.get("conclusion") == "skipped"],
            },
            "team_annotations": t_anns,
            "audit": {
                "id": audit.get("id"),
                "conclusion": audit.get("conclusion"),
                "duration_s": dur(audit) if audit else -1,
                "failed_steps": [s["name"] for s in audit.get("steps", [])
                                 if s.get("conclusion") == "failure"],
                "annotations": a_anns,
            },
            "integrate": {"conclusion": integrate.get("conclusion")},
            "resilience": {"conclusion": resilience.get("conclusion")},
        }
        row["failure_class"] = classify(team, audit, t_anns, a_anns)
        rows.append(row)

    class_counts: dict[str, int] = {}
    for r in rows:
        class_counts[r["failure_class"]] = class_counts.get(r["failure_class"], 0) + 1
    audit_rows = [r["run_id"] for r in rows if r["failure_class"] == "AUDIT_LEG_FAILURE_EXIT_1"]
    wq_rows = [r["run_id"] for r in rows if r["failure_class"] == "WORK_QUANTUM_EXPIRED_EXIT_78"]
    zd_rows = [r["run_id"] for r in rows if r["failure_class"] == "ZERO_DELTA_REPAIR_EXIT_67"]

    def lanes(rows_ids):
        out = []
        for r in rows:
            if r["run_id"] in rows_ids and r["lane"] not in out:
                out.append(r["lane"])
        return out

    primary = next(r for r in rows if r["run_id"] == str(RESUMED))
    sweep = {
        "schema": "lex-evaluation-audit-leg-control-sweep/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": str(RUN_ID),
        "resumed_run_id": str(RESUMED),
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": (f"results/evaluation/orchestration/{RUN_ID}_github_api/ "
                   "public GitHub REST captures (unauthenticated); prior committed "
                   "captures reused byte-identically where present"),
        "scope": ("12 most recent completed core-lane workflow runs listed by the public "
                  f"API at capture time, including the resumed run {RESUMED}; public API "
                  "sample, NOT a complete census"),
        "n_rows": len(rows),
        "class_counts": class_counts,
        "n_audit_leg": len(audit_rows),
        "audit_leg_rows": audit_rows,
        "n_work_quantum": len(wq_rows),
        "work_quantum_rows": wq_rows,
        "zero_delta_rows": zd_rows,
        "write_scope_rows": [],
        "lanes_covered": sorted({r["lane"] for r in rows}),
        "lanes_with_audit_leg_failure": lanes(audit_rows),
        "lanes_with_work_quantum": lanes(wq_rows),
        "primary_run_detail": primary,
        "capture_limitation": manifest.get("capture_limitations", []),
        "why": ("Distinguish the audit-leg exit-1 orchestration failure class of the "
                "resumed run from work-quantum expiry (exit 78) and zero-delta repair "
                "(exit 67) classes; sample, not a census."),
        "rows": rows,
    }
    (OUT / "audit_leg_control_sweep.json").write_text(
        json.dumps(sweep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest["n_files"] = len(files) + 1
    manifest["manifest_completed_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                             encoding="utf-8")
    print(json.dumps({"n_rows": len(rows), "class_counts": class_counts,
                      "audit_leg_rows": audit_rows,
                      "work_quantum_rows": wq_rows,
                      "zero_delta_rows": zd_rows,
                      "lanes_with_audit_leg_failure": sweep["lanes_with_audit_leg_failure"],
                      "lanes_with_work_quantum": sweep["lanes_with_work_quantum"],
                      "n_files": manifest["n_files"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
