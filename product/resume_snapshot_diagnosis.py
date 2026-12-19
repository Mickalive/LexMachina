#!/usr/bin/env python3
"""Audit-ready diagnosis of an operational-resume snapshot.

An operational resume starts from a *persisted producer snapshot* after a
failed workflow.  Two independent questions must be answered before the
snapshot can be handed to an auditor:

1. **Why did the run stop before a gate?** - answered from the committed
   public run/jobs snapshot by :mod:`product.audit_step_diagnosis` (no token,
   no job logs, no invented mechanism).
2. **Does the persisted snapshot carry a durable delta at all?** - answered
   from git refs alone.  A snapshot equal to its predecessor's commit is
   ``ZERO_DURABLE_DELTA``: the workflow's ``if: always()`` persist step
   published the unchanged tree after the failed producer step, so the ref
   exists but proves no work.

The module also records, read-only, whether this run has either half of
factory-wide requirement 4 (an independent audit gate and an accept commit),
and whether the producer wrote anything into the auditor namespace.  It never
writes ``results/audit/**``, never mints a gate, and never labels a run
accepted or rejected.

Usage
-----
    python3 product/resume_snapshot_diagnosis.py \\
        --run-id 40193974025 --predecessor-run-id 40188639817 \\
        --raw results/product/orchestration/CYCLE_40193974025_team_step_raw.json \\
        --out results/product/orchestration/CYCLE_40193974025_resume_diagnosis.json

When no public run/jobs snapshot was captured for the resumed run (for example
an operational resume dispatched straight from a failed run whose logs are not
reachable from the producer environment), omit ``--raw``: the instrument then
records ``RAW_SNAPSHOT_UNAVAILABLE`` / ``mechanism_unobserved`` instead of
inventing a cause, while still proving the durable-delta fact from git refs.
``--predecessor-ref`` (default ``origin/lab/product``) compares the snapshot
against the accepted head the failed run was dispatched from, which is the
right delta baseline for a resume run: comparing against the previous *team*
ref would count the accepted audit commit as if the failed run had produced it.

Refs must already be available locally (the workflow fetches ``main``,
``lab/<lane>`` and the team ref).  The instrument never fetches, so an
offline reproduction is honest about a missing ref instead of silently
reaching the network.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import audit_step_diagnosis as asd  # noqa: E402
from product import query_env  # noqa: E402
from product import resume_chain_diagnosis as rcd  # noqa: E402

SCHEMA = "product-resume-snapshot-diagnosis/1"
ACCEPTED_REF = "origin/lab/product"


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(REPO_ROOT),
                          capture_output=True, text=True)


def _rev(ref: str) -> str | None:
    p = _git("rev-parse", "--verify", "--quiet", ref)
    if p.returncode != 0:
        return None
    return p.stdout.strip() or None


def _delta(snapshot_ref: str, predecessor_ref: str) -> dict[str, Any]:
    head = _rev(snapshot_ref)
    pred = _rev(predecessor_ref)
    out: dict[str, Any] = {
        "snapshot_ref": snapshot_ref,
        "snapshot_head": head,
        "predecessor_ref": predecessor_ref,
        "predecessor_head": pred,
    }
    if head is None or pred is None:
        out["classification"] = "REF_ABSENT"
        out["meaning"] = (
            "at least one ref is not available in this checkout, so the delta "
            "cannot be proven locally; this is UNREPRODUCED, never ZERO_DELTA "
            "and never a durable delta"
        )
        return out
    if head == pred:
        out["classification"] = "ZERO_DURABLE_DELTA"
        out["changed_files"] = 0
        out["changed_paths_sample"] = []
        out["meaning"] = (
            "the team ref points at the predecessor's exact commit: the "
            "producer added and changed nothing, and the always-run persist "
            "step published that unchanged tree. This is an orchestration "
            "outcome, NOT a product defect and NOT a verdict; refs alone cannot "
            "distinguish rc-67 zero-delta from a producer death."
        )
        return out
    paths = _git("diff", "--name-only", pred, head).stdout.splitlines()
    out["classification"] = "COMMITTED_DELTA"
    out["changed_files"] = len(paths)
    out["changed_paths_sample"] = paths[:20]
    out["meaning"] = (
        "the team ref carries a committed delta over its predecessor; the "
        "snapshot can be resumed and audited on its own bytes"
    )
    return out


def _accept_commit(run_id: str) -> dict[str, Any]:
    if _rev(ACCEPTED_REF) is None:
        return {"accepted_ref_present": False, "accept_commit": None}
    log = _git("log", ACCEPTED_REF, "--format=%H%x09%s").stdout.splitlines()
    needle = f"accept product cycle {run_id}"
    for line in log:
        sha, _, subject = line.partition("\t")
        if subject.strip() == needle:
            return {"accepted_ref_present": True, "accept_commit": sha,
                    "accept_subject": subject.strip()}
    return {"accepted_ref_present": True, "accept_commit": None}


def _audit_half(run_id: str) -> dict[str, Any]:
    audit_ref = f"origin/cycle/core/product/{run_id}/audit"
    audit_head = _rev(audit_ref)
    gate_rel = f"results/audit/product/CYCLE_{run_id}_GATE.json"
    if audit_head is None:
        return {
            "audit_ref": audit_ref,
            "audit_ref_present": False,
            "gate_file_present": (REPO_ROOT / gate_rel).exists(),
            "gate_verdict": None,
        }
    raw = _git("show", f"{audit_ref}:{gate_rel}")
    gate = None
    if raw.returncode == 0:
        try:
            gate = json.loads(raw.stdout)
        except json.JSONDecodeError:
            gate = {"unparseable": True}
    return {
        "audit_ref": audit_ref,
        "audit_ref_present": True,
        "audit_head": audit_head,
        "gate_file_present": gate is not None,
        "gate_verdict": (gate or {}).get("gate"),
        "safe_to_integrate": (gate or {}).get("safe_to_integrate"),
        "required_fixes": (gate or {}).get("required_fixes"),
    }


def _audit_namespace() -> dict[str, Any]:
    try:
        inv = rcd.audit_namespace_inventory()
    except Exception as exc:  # noqa: BLE001 - recorded, never invented
        return {"error": f"{type(exc).__name__}: {exc}"}
    return {
        "accepted_ref_present": _rev(ACCEPTED_REF) is not None,
        "producer_minted_unadjudicated_chain": inv[
            "producer_minted_unadjudicated_chain"
        ],
        "producer_minted_accepted_baseline_count": len(
            inv["producer_minted_accepted_baseline"]
        ),
    }


def _repo_relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


CYCLE_TEST_RE = re.compile(r"product/tests/test_cycle_[A-Za-z0-9_]+\.py")


def _fresh_runner_probe() -> dict[str, Any]:
    """Probe the query runtime with ``-S`` to reproduce a fresh runner.

    The core-lane team job installs nothing, so a fresh runner has neither
    numpy nor scikit-learn.  ``python -S`` skips the user site where the
    bootstrap installs them, which makes that validation gap reproducible
    without touching the current environment.
    """
    code = (
        "import json,sys;"
        "sys.path.insert(0, '.');"
        "from product import query_env;"
        "print(json.dumps(query_env.probe()))"
    )
    try:
        proc = subprocess.run(
            [sys.executable, "-S", "-c", code], cwd=str(REPO_ROOT),
            capture_output=True, text=True, timeout=60, check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:  # pragma: no cover
        return {"ok": None, "error": f"{type(exc).__name__}: {exc}"}
    probe: dict[str, Any] = {}
    if proc.stdout.strip():
        try:
            probe = json.loads(proc.stdout)
        except json.JSONDecodeError:
            probe = {}
    return {
        "ok": probe.get("ok"),
        "missing": probe.get("missing"),
        "exit_code": proc.returncode,
        "stderr_tail": (proc.stderr or "").strip().splitlines()[-3:],
        "meaning": (
            "python -S skips the user site used by bootstrap_query_env.sh; "
            "missing modules here are the fresh-runner validation gap, not a "
            "product defect"
        ),
    }


def _validation_findings(run_id: str, predecessor_run_id: str) -> dict[str, Any]:
    """Reproduce the validation gaps that can stop a snapshot before its gate.

    This is deliberately narrow and offline.  It does not infer a provider
    mechanism; it records three checkable things a resume must repair:

    * a ``product/tests/test_cycle_*.py`` path the snapshot's own report claims
      but the snapshot did not commit;
    * an audit-readiness dossier produced with its mandatory re-runs skipped;
    * the pinned query runtime's presence on the machine that consumes the
      snapshot (the core-lane team job installs nothing, so a fresh runner
      fails with ModuleNotFoundError before any product claim can be tested).
    """
    candidates = [
        REPO_ROOT / "reports" / "product" / f"CYCLE_{run_id}.md",
        REPO_ROOT / "reports" / "product" / f"CYCLE_{predecessor_run_id}.md",
    ]
    claimed_tests: list[dict[str, Any]] = []
    seen: set[str] = set()
    for report in candidates:
        if not report.is_file():
            continue
        for rel in sorted(set(CYCLE_TEST_RE.findall(
                report.read_text(encoding="utf-8", errors="replace")))):
            if rel in seen:
                continue
            seen.add(rel)
            claimed_tests.append({
                "path": rel,
                "claimed_by_report": _repo_relative(report),
                "present": (REPO_ROOT / rel).is_file(),
            })

    dossiers = [
        REPO_ROOT / "results" / "product" / "audit_readiness"
        / f"CYCLE_{rid}_audit_readiness.json"
        for rid in (run_id, predecessor_run_id) if rid
    ]
    dossier_summary = []
    for dossier in dossiers:
        if not dossier.is_file():
            continue
        try:
            data = json.loads(dossier.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        dossier_summary.append({
            "path": _repo_relative(dossier),
            "overall_status": data.get("overall_status"),
            "skipped_checks": data.get("skipped_checks") or [],
            "failed_checks": data.get("failed_checks") or [],
        })

    fresh = _fresh_runner_probe()

    historical = sorted(
        _repo_relative(path)
        for path in (REPO_ROOT / "results" / "product" / "reality_check").glob(
            "*missing-deps*.json")
    )
    probe = query_env.probe()
    return {
        "claimed_cycle_tests": claimed_tests,
        "missing_claimed_cycle_tests": [
            row["path"] for row in claimed_tests if not row["present"]
        ],
        "audit_readiness_dossiers": dossier_summary,
        "dossiers_with_skipped_mandatory_reruns": [
            row["path"] for row in dossier_summary if row["skipped_checks"]
        ],
        "runtime_preflight": {
            "ok": probe["ok"],
            "missing": probe["missing"],
            "installed": probe["installed"],
            "pinned": probe["pinned"],
            "remedy": probe["remedy"],
            "workflow_gap": probe["workflow_gap"],
            "fresh_runner_no_site_probe": fresh,
        },
        "historical_missing_dependency_artifacts": historical[:5],
        "meaning": (
            "These are reproducible validation gaps, not a provider/auth "
            "mechanism and not a product verdict. Missing deps and a missing "
            "claimed test make a green snapshot fail its own self-check on a "
            "fresh runner; they are repaired by the resuming cycle, never by "
            "weakening a frozen bar."
        ),
    }


def _orchestration_without_raw(raw_path: Path | None) -> dict[str, Any]:
    """Honest placeholder when no public run/jobs snapshot was captured.

    The missing artefact is recorded as such.  A git-ref delta and the absence
    of an audit half still prove a great deal, but they cannot name a provider,
    auth or quantum mechanism, so none is invented.
    """
    return {
        "schema": asd.SCHEMA,
        "classification": "RAW_SNAPSHOT_UNAVAILABLE",
        "mechanism_unobserved": True,
        "raw_snapshot": _repo_relative(raw_path) if raw_path else None,
        "meaning": (
            "No committed run/jobs snapshot exists for this failed run in the "
            "producer checkout (job logs require admin rights). The durable "
            "delta and the absent audit half are still proven from git refs; "
            "the provider/auth/timeout mechanism is NOT claimed."
        ),
    }


def promote_zero_delta(orchestration: dict[str, Any],
                       raw_doc: dict[str, Any]) -> dict[str, Any]:
    """Elevate the mechanism block when a public annotation names rc 67's
    ``LEX_ZERO_DELTA_REPAIR`` marker.

    The shared classifier (``audit_step_diagnosis.classify``) deliberately
    reports ``UNOBSERVED`` whenever job logs are 403, because its ``status``
    field is about log-level cause observability.  That is correct in general,
    but it under-reports a repair round whose *public check-run annotation*
    explicitly names the zero-delta guard: the annotation is observed without
    any admin log access.  This optional, additive promotion records that
    fact without touching the classifier's default behaviour (so every
    historical snapshot and its pinned tests re-classify byte-identically).

    It is flag-gated by ``--promote-zero-delta`` and only fires when BOTH the
    annotation marker and exit code 67 are present in the committed snapshot.
    """
    messages = [
        str(a.get("message") or "")
        for rows in (raw_doc.get("annotations") or {}).values()
        for a in rows
    ]
    if "LEX_ZERO_DELTA_REPAIR" not in messages:
        return orchestration
    if (orchestration.get("mechanism") or {}).get("exit_code") != 67:
        return orchestration
    mech = dict(orchestration.get("mechanism") or {})
    # The note used to hard-code "HTTP 403", which is what the job-logs
    # endpoint answers for an unauthenticated caller on a normal run.  Run
    # 50459013489 answered HTTP 404 instead (the run had no readable job to
    # fetch), so a fixed string would have published a status the committed
    # snapshot contradicts.  Derive it from the snapshot; for every historical
    # 403 snapshot the rendered text is byte-identical to the old wording.
    logs_status = mech.get("logs_endpoint_status")
    logs_txt = (f"HTTP {logs_status}" if logs_status is not None
                else "job-logs endpoint status unavailable")
    mech.update({
        "status": "OBSERVED_ZERO_DELTA_REPAIR",
        "quantum_expired": False,
        "exit_code": 67,
        "annotations_available": True,
        "annotation_messages": messages,
        "control_plane_source": (
            "factory-wide requirement 4 / run-ox-with-retry.sh rc 67: fires "
            "only on repair rounds when HEAD is unchanged and git status "
            "--porcelain is empty; means the producer found nothing to do, "
            "NOT a product/evidence/human-gate problem"
        ),
        "note": (
            "Observed from the public run/jobs snapshot and check-run "
            f"annotations; log body not fetched (unauthenticated, {logs_txt}). "
            "The rc-67 annotation LEX_ZERO_DELTA_REPAIR is explicit. No "
            "product/evidence/human-gate defect is inferred."
        ),
        "claim": (
            "The lane-cycle agent exited rc 67 on a repair round with HEAD "
            "unchanged and a clean worktree: the workflow's own zero-delta "
            "guard (LEX_ZERO_DELTA_REPAIR, public check-run annotation) fired "
            "because the producer found nothing to do. No work quantum was "
            "reached and no gate was written. This is an explicit control-plane "
            "outcome, NOT a product, evidence or human-gate defect; no "
            "provider/auth/token cause is claimed."
        ),
    })
    out = dict(orchestration)
    out["mechanism"] = mech
    return out


def run(
    run_id: str,
    predecessor_run_id: str = "",
    raw_path: Path | None = None,
    *,
    predecessor_ref: str | None = None,
    promote_zero_delta_mechanism: bool = False,
) -> dict[str, Any]:
    raw_doc = (json.loads(Path(raw_path).read_text(encoding="utf-8"))
               if raw_path is not None else None)
    orchestration = (
        asd.classify(raw_doc) if raw_doc is not None
        else _orchestration_without_raw(None)
    )
    if promote_zero_delta_mechanism and raw_doc is not None:
        orchestration = promote_zero_delta(orchestration, raw_doc)
    if predecessor_ref:
        delta = _delta(f"origin/cycle/core/product/{run_id}/team", predecessor_ref)
    elif predecessor_run_id:
        delta = _delta(
            f"origin/cycle/core/product/{run_id}/team",
            f"origin/cycle/core/product/{predecessor_run_id}/team",
        )
    else:
        delta = _delta(f"origin/cycle/core/product/{run_id}/team", ACCEPTED_REF)
    accept = _accept_commit(run_id)
    audit = _audit_half(run_id)
    accepted = bool(accept.get("accept_commit")) and bool(
        audit.get("gate_verdict") == "PASS"
        and audit.get("safe_to_integrate") is True
    )
    record: dict[str, Any] = {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "run_id": run_id,
        "predecessor_run_id": predecessor_run_id,
        "raw_snapshot": _repo_relative(Path(raw_path)) if raw_path else None,
        "orchestration": orchestration,
        "durable_delta": delta,
        "adjudication": {
            "audit": audit,
            "accept": accept,
            "accepted": accepted,
            "status": "ACCEPTED" if accepted else "UNADJUDICATED",
            "product_defect": False,
            "verdict_written": False,
            "why_not_accepted": (
                None if accepted else
                "requirement 4 needs BOTH an independent PASS gate on the "
                "audit ref AND an accept commit on lab/product; at least one "
                "half is absent for this run"
            ),
        },
        "audit_namespace": _audit_namespace(),
        "validation_findings": _validation_findings(run_id, predecessor_run_id),
        "claim_ceiling": (
            "This artifact classifies an orchestration outcome and a git-ref "
            "delta. It writes no gate, labels no run accepted or rejected, "
            "asserts no cause the committed run/jobs snapshot cannot show, and "
            "makes no product, legal or serve claim."
        ),
    }
    if raw_path is None:
        # Only the raw-free mode needs to name the delta baseline; preserving
        # the historical raw-mode record byte shape keeps accepted cycle tests
        # reproducible.
        record["predecessor_ref"] = predecessor_ref or ACCEPTED_REF
    return record


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--predecessor-run-id", default="",
                    help="previous cycle's team ref (optional when --predecessor-ref is given)")
    ap.add_argument("--predecessor-ref", default="",
                    help="explicit git ref for the durable-delta baseline (default origin/lab/product)")
    ap.add_argument("--raw", default=None,
                    help="committed run/jobs snapshot for --run-id; omit when unavailable")
    ap.add_argument("--promote-zero-delta", action="store_true",
                    help="elevate the mechanism to OBSERVED_ZERO_DELTA_REPAIR "
                         "when a public annotation names LEX_ZERO_DELTA_REPAIR "
                         "with exit 67 (additive; default behaviour unchanged)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if not args.predecessor_run_id and not args.predecessor_ref:
        args.predecessor_ref = ACCEPTED_REF
    rec = run(
        args.run_id,
        args.predecessor_run_id,
        Path(args.raw) if args.raw else None,
        predecessor_ref=args.predecessor_ref or None,
        promote_zero_delta_mechanism=args.promote_zero_delta,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "orchestration": rec["orchestration"]["classification"],
        "durable_delta": rec["durable_delta"]["classification"],
        "adjudication": rec["adjudication"]["status"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
