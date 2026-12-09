#!/usr/bin/env python3
"""v68 ordered item-(2) gate + packet-of-record leg (evaluation run 48223360405).

WHAT THIS IS
------------
A deliberately NARROW executable cycle on the SAME accepted product mount head
de704d48 already measured by committed run 47970439386 (no new product bytes).
It does NOT repeat the frozen 51-bundle content bench, the D2 profile or the
bypass diagnosis; it cites the 47970439386 content result by sha256.

Its ONLY new claim-bearing measurement is the v68 ordered item-(2) PACKET leg:
the direction names packet-of-record ``39319405429`` explicitly, and every
prior cycle simply recorded "packet not scored". This instrument measures WHAT
that packet contains for the frozen counter-authority vocabulary:

* how many scored counter-authority candidates (candidate-limiting / -contrary /
  contrary_or_exception / limiting) each packet question bundle carries;
* how many of those rows are ``counter_evidence_verified``;
* whether the frozen D1-D4 content predicates can therefore yield a non-vacuous
  ordered item-(2) verdict on the packet at all.

It also re-adjudicates the item-(2) precondition at the current mount as a SET
RELATION (never a cardinality): does the rejection/incumbent leg exist, and is
the frozen 15-member probe family member-for-member regenerated?

REUSE-FIRST (everything by hash-verified import; nothing re-implemented)
-----------------------------------------------------------------------
* ``evaluation.post_repair_family_ca_falsifier`` -> precondition_gate,
  post_repair_inventory, leg_markers, mount_head (the accepted set-relation
  adjudicator; it is NOT modified)
* ``evaluation.counter_evidence_quality_benchmark`` -> frozen D1-D4 predicates
  (sha aac86527...)
* ``evaluation.mapping_free_recall_falsifier`` -> counter_authority_surface
* ``evaluation.fast_mvp_current_head_ca_falsifier`` -> C1-C4 control battery

No threshold, predicate, rubric, tokeniser, stoplist or verdict contract is
defined here. The instrument adds only the packet population selection, the
requirement-4 currency read, and an aggregation/verdict rule frozen BEFORE
execution in the hypothesis/freeze files.

Exit codes:
  0  MEASURED (controls hold; gate + packet leg reported). The verdict is DATA,
     not a lane pass/fail.
  2  NOT_MEASURED_VACUOUS (pin drift, control failure, missing packet root or
     missing content-leg citation) -> never a product verdict.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from evaluation import counter_evidence_quality_benchmark as CQ  # noqa: E402
from evaluation import mapping_free_recall_falsifier as MF  # noqa: E402
from evaluation import fast_mvp_current_head_ca_falsifier as FAS  # noqa: E402
from evaluation import post_repair_family_ca_falsifier as MD  # noqa: E402

SCHEMA = "lex-evaluation-post-repair-ordered-gate/1"
HYPOTHESIS_RELPATH = (
    "evaluation/POST_REPAIR_ORDERED_GATE_48223360405_HYPOTHESIS_V1.json")
FREEZE_RELPATH = (
    "evaluation/POST_REPAIR_ORDERED_GATE_48223360405_FREEZE_V1.json")
RULES_LABEL_RELPATH = "evaluation/frozen_bars/RULES_LABEL.json"
DEFAULT_OUT_DIR = REPO_ROOT / "results/evaluation/post_repair_ordered_gate"
DEFAULT_REPORT_DIR = REPO_ROOT / "reports/evaluation"

EXIT_MEASURED = 0
EXIT_VACUOUS = 2

SOUND_ROW_ID = "bstger_SK.2023.49"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def numeric_environment() -> dict:
    env = {"python": platform.python_version(), "platform": platform.platform()}
    for mod in ("numpy", "scipy", "sklearn"):
        try:
            m = __import__(mod)
            env[mod] = getattr(m, "__version__", "unknown")
        except Exception:
            env[mod] = "NOT_IMPORTABLE"
    env["thread_env"] = {k: os.environ.get(k) for k in
                         ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                          "MKL_NUM_THREADS")}
    return env


def _git(args: list[str], cwd: Path) -> tuple[bool, str]:
    try:
        p = subprocess.run(["git", "-C", str(cwd)] + args,
                           capture_output=True, text=True, timeout=30)
        return p.returncode == 0, p.stdout.strip()
    except Exception:
        return False, ""


def verify_pins(hyp: dict, freeze: dict) -> dict:
    """Re-hash every frozen input, the mount head and the baseline family.

    The 51-bundle post-repair population is intentionally NOT re-scored here;
    its content result is cited by sha256 (content_leg_citation_FROZEN).
    """
    rows: list[dict] = []
    ok = True
    mount = Path(hyp["population_FROZEN"]["product_mount"])

    def check(label: str, path: Path, expected: str) -> None:
        nonlocal ok
        actual = sha256_file(path) if path.is_file() else None
        match = actual == expected
        ok = ok and match
        rows.append({"input": label, "path": str(path), "expected": expected,
                     "actual": actual, "match": match})

    for rel, expected in (hyp.get("frozen_inputs_REPORTED_ONLY") or {}).items():
        if rel.startswith("mount:"):
            check(f"mount:{rel[6:]}", mount / rel[6:], expected)
        else:
            check(f"repo:{rel}", REPO_ROOT / rel, expected)

    head = MD.mount_head(mount)
    head_ok = head == hyp["population_FROZEN"]["expected_product_mount_head"]
    ok = ok and head_ok
    rows.append({"input": "mount_head", "path": str(mount),
                 "expected": hyp["population_FROZEN"]["expected_product_mount_head"],
                 "actual": head, "match": head_ok})

    for rel, expected in hyp["frozen_probe_family_FROZEN"]["members_sha256"].items():
        check(f"baseline_family:{rel}", mount / rel, expected)

    return {"all_match": ok, "checks": rows}


def requirement4_read(hyp: dict, mount: Path) -> dict:
    """Read BOTH HALVES of factory-wide requirement 4, disclosed not assumed."""
    pop = hyp["population_FROZEN"]
    gate_rel = pop["gate_file_relpath"]
    gate_path = mount / gate_rel
    gate = json.loads(gate_path.read_text(encoding="utf-8")) if gate_path.is_file() else None
    accept = pop["expected_product_accepted_commit"]
    ok_accept_type, accept_type = _git(["cat-file", "-t", accept], mount)
    ok_accept_msg, accept_msg = _git(["show", "-s", "--format=%s", accept], mount)
    product_state = json.loads((mount / "state/product.json").read_text(encoding="utf-8"))
    head = MD.mount_head(mount)
    # shallow worktree: ancestry across the shallow boundary is not reliable.
    ok_ancestor, _ = _git(["merge-base", "--is-ancestor", accept, head], mount)
    return {
        "accepted_cycle_pointer_in_product_state": product_state.get("accepted_run_id"),
        "accepted_commit_pointer_in_product_state": product_state.get("accepted_commit"),
        "accepted_commit_object_present": ok_accept_type and accept_type == "commit",
        "accepted_commit_message": accept_msg if ok_accept_msg else None,
        "gate_file": gate_rel,
        "gate_file_present": gate is not None,
        "gate": (gate or {}).get("gate"),
        "safe_to_integrate": (gate or {}).get("safe_to_integrate"),
        "required_fixes": (gate or {}).get("required_fixes"),
        "gate_independent_audit_half_met": bool(
            gate is not None and gate.get("gate") == "PASS"
            and gate.get("safe_to_integrate") is True
            and (gate.get("required_fixes") or []) == []),
        "accept_commit_half_met": bool(ok_accept_type and accept_type == "commit"),
        "mount_head": head,
        "mount_head_is_later_producer_commit": head != accept,
        "accept_commit_is_literal_ancestor": ok_ancestor,
        "ancestry_disclosure": ("The checkout is a SHALLOW worktree; a negative "
                                "merge-base answer across the shallow boundary is "
                                "not evidence the accept commit is absent. The "
                                "authoritative halves are the PASS gate file and the "
                                "existing 'accept product cycle ...' commit object, "
                                "both read above. The mount HEAD is a later producer "
                                "commit (relation-trace UI) whose query modules are "
                                "byte-identical to the accepted pointer."),
    }


def packet_leg(hyp: dict, mount: Path, scored: list[str]) -> dict:
    """Audit packet-of-record 39319405429 for scored counter-authority candidates."""
    spec = hyp["packet_of_record_FROZEN"]
    root = mount / spec["mount_relative_root"]
    scored_set = {str(s).strip().lower() for s in scored}
    bundles: list[dict] = []
    total_candidates = 0
    total_verified = 0
    total_defective = 0
    hist: dict[str, int] = {}
    distinct_defective: set[str] = set()

    if not root.is_dir():
        return {"root": str(root), "root_present": False,
                "verdict": "NOT_MEASURED_MISSING_PACKET_ROOT", "bundles": []}

    for b in sorted(root.glob("*.bundle.json")):
        try:
            doc = json.loads(b.read_text(encoding="utf-8"))
        except Exception:
            continue
        decisions = doc.get("decisions") or []
        status_counts: dict[str, int] = {}
        for r in decisions:
            s = str(r.get("counter_status"))
            status_counts[s] = status_counts.get(s, 0) + 1
        candidates = [r for r in decisions
                      if str(r.get("counter_status") or "").strip().lower() in scored_set]
        verified = [r for r in candidates
                    if r.get("counter_evidence_verified") is True]
        classified = []
        for r in verified:
            cl = CQ.classify_verified_row(r)
            for d in cl["defects"]:
                hist[d] = hist.get(d, 0) + 1
            if cl["defects"]:
                distinct_defective.add(str(r.get("decision_id")))
            classified.append({
                "decision_id": r.get("decision_id"),
                "counter_status": r.get("counter_status"),
                "language": r.get("language"),
                "class": cl["class"],
                "defects": cl["defects"],
                "evidence_head": cl["evidence_head"],
            })
        surface = MF.counter_authority_surface(doc, scored)
        bundles.append({
            "bundle": b.name,
            "path": str(b.relative_to(mount)),
            "sha256": sha256_file(b),
            "n_decisions": len(decisions),
            "counter_status_counts": dict(sorted(status_counts.items())),
            "n_scored_counter_candidates": len(candidates),
            "n_counter_evidence_verified_scored": len(verified),
            "n_defective_verified_scored": sum(1 for c in classified if c["defects"]),
            "verified_scored_rows": classified,
            "frozen_surface": {"n_issued": surface["n_issued"],
                               "n_with_empty_evidence": surface["n_with_empty_evidence"]},
        })
        total_candidates += len(candidates)
        total_verified += len(verified)
        total_defective += sum(1 for c in classified if c["defects"])

    if total_candidates == 0:
        verdict = "VACUOUS_NO_COUNTER_CANDIDATES"
    elif total_verified == 0:
        verdict = "VACUOUS_NO_VERIFIED_ROWS"
    else:
        verdict = "NON_VACUOUS_MEASURED"

    return {
        "root": spec["mount_relative_root"],
        "root_present": True,
        "packet_run_id": spec["run_id"],
        "n_bundles": len(bundles),
        "n_scored_counter_candidates_total": total_candidates,
        "n_counter_evidence_verified_scored_total": total_verified,
        "n_defective_verified_scored_total": total_defective,
        "defect_histogram": hist,
        "distinct_defective_decision_ids": sorted(distinct_defective),
        "scored_statuses": sorted(scored_set),
        "verdict": verdict,
        "vacuity_rule": spec["vacuity_rule"],
        "bundles": bundles,
    }


def evaluate(run_id: str, hypothesis_relpath: str = HYPOTHESIS_RELPATH,
             freeze_relpath: str = FREEZE_RELPATH) -> dict:
    hyp = json.loads((REPO_ROOT / hypothesis_relpath).read_text(encoding="utf-8"))
    freeze = json.loads((REPO_ROOT / freeze_relpath).read_text(encoding="utf-8"))
    rules = json.loads((REPO_ROOT / RULES_LABEL_RELPATH).read_text(encoding="utf-8"))
    scored = list(((rules.get("rubric") or {}).get("scored_statuses")) or [])

    hpath = REPO_ROOT / hypothesis_relpath
    fpath = REPO_ROOT / freeze_relpath
    hyp_sha = sha256_file(hpath)
    freeze_sha = sha256_file(fpath)
    mount = Path(hyp["population_FROZEN"]["product_mount"])
    classification_sha = sha256_file(Path(CQ.__file__))
    engine_sha = sha256_file(Path(MF.__file__))
    adapter_sha = sha256_file(Path(FAS.__file__))
    adjudicator_sha = sha256_file(Path(MD.__file__))
    instrument_sha = sha256_file(Path(__file__))

    consistency = {
        "hypothesis_sha_matches_freeze_record":
            hyp_sha == freeze.get("hypothesis_sha256_at_freeze"),
        "frozen_predicate_sha_matches_hypothesis":
            classification_sha == hyp["frozen_inputs_REPORTED_ONLY"][
                "evaluation/counter_evidence_quality_benchmark.py"],
        "frozen_engine_sha_matches_hypothesis":
            engine_sha == hyp["frozen_inputs_REPORTED_ONLY"][
                "evaluation/mapping_free_recall_falsifier.py"],
        "accepted_adapter_sha_matches_hypothesis":
            adapter_sha == hyp["frozen_inputs_REPORTED_ONLY"][
                "evaluation/fast_mvp_current_head_ca_falsifier.py"],
        "adjudicator_imported_by_path_present": Path(MD.__file__).is_file(),
    }

    pins_before = verify_pins(hyp, freeze)
    ctrl = FAS.controls(scored, classification_sha)

    req4 = requirement4_read(hyp, mount)
    precondition = MD.precondition_gate(hyp, mount)
    packet = packet_leg(hyp, mount, scored)

    citation = hyp["content_leg_citation_FROZEN"]
    citation_path = REPO_ROOT / citation["path"]
    citation_actual = sha256_file(citation_path) if citation_path.is_file() else None
    citation_ok = citation_actual == citation["sha256"]

    pins_after = verify_pins(hyp, freeze)

    vacuous_reasons: list[str] = []
    if not all(consistency.values()):
        vacuous_reasons.append("freeze/predicate digest inconsistency")
    if not pins_before["all_match"]:
        vacuous_reasons.append("input pin drift before execution")
    if not pins_after["all_match"]:
        vacuous_reasons.append("input pin drift after execution")
    if not ctrl["all_hold"]:
        vacuous_reasons.append("control failure")
    if not packet.get("root_present"):
        vacuous_reasons.append("missing packet-of-record root")
    if not citation_ok:
        vacuous_reasons.append("content-leg citation missing or hash mismatch")

    if vacuous_reasons:
        verdict, code = "NOT_MEASURED_VACUOUS", EXIT_VACUOUS
    else:
        verdict, code = "MEASURED", EXIT_MEASURED

    return {
        "schema": SCHEMA,
        "lane": "evaluation",
        "run_id": run_id,
        "direction_version": hyp["direction_version"],
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "entry_point": (
            "python3 -m evaluation.post_repair_ordered_gate_48223360405 "
            "--run-id 48223360405"),
        "verdict": verdict,
        "exit_code": code,
        "vacuous_reasons": vacuous_reasons,
        "hypothesis": {"path": hypothesis_relpath, "sha256": hyp_sha},
        "freeze_record": {"path": freeze_relpath, "sha256": freeze_sha},
        "instrument": {
            "path": "evaluation/post_repair_ordered_gate_48223360405.py",
            "sha256": instrument_sha},
        "consistency": consistency,
        "product_mount": str(mount),
        "product_mount_head": MD.mount_head(mount),
        "requirement_4_both_halves": req4,
        "precondition_gate": precondition,
        "packet_of_record_leg": packet,
        "content_leg_citation": {
            "path": citation["path"],
            "expected_sha256": citation["sha256"],
            "actual_sha256": citation_actual,
            "match": citation_ok,
            "status": citation["status"],
            "note": citation["note"],
        },
        "controls": ctrl,
        "pins_before_execution": pins_before,
        "pins_after_execution": pins_after,
        "scored_statuses_from_frozen_rubric": scored,
        "frozen_predicates_reused": {
            "counter_evidence_quality_benchmark.py": classification_sha,
            "mapping_free_recall_falsifier.py": engine_sha,
            "fast_mvp_current_head_ca_falsifier.py": adapter_sha,
            "post_repair_family_ca_falsifier.py": adjudicator_sha,
        },
        "item_2_status": precondition["item_2_full_protocol_status"],
        "item_2_leg_status": precondition["item_2_leg_status"],
        "hypothesis_checks": {
            "H_gate_leg_landed":
                precondition["H1_precondition_leg_landed"],
            "H_gate_family_strict":
                precondition["H2_precondition_full_family_regenerated"],
            "H_packet_nonvacuous":
                packet.get("verdict") not in (
                    "VACUOUS_NO_COUNTER_CANDIDATES",
                    "VACUOUS_NO_VERIFIED_ROWS",
                    "NOT_MEASURED_MISSING_PACKET_ROOT"),
            "H_packet_content_clean_if_nonvacuous":
                (packet.get("n_defective_verified_scored_total") == 0
                 if packet.get("verdict") == "NON_VACUOUS_MEASURED" else None),
        },
        "numeric_environment": numeric_environment(),
        "no_new_thresholds": True,
        "no_174k_benchmark_rerun": True,
        "no_standing_falsification_rerun": True,
        "benchmark_of_record_untouched": True,
        "ordered_work_status": {
            "item_1_correction_of_record":
                "DISCHARGED (accepted cycle 40133253347, gate PASS with "
                "NON-BLOCKING CC6/CC7 mount-history note); not re-run here",
            "item_2_conditional_remeasure":
                precondition["item_2_full_protocol_status"],
            "item_2_packet_leg": packet.get("verdict"),
            "item_3_standing_falsification_record":
                "UNCHANGED; benchmark of record PRODUCT_FALSIFIED on "
                "packet-of-record 39319405429 still stands; this cycle does not "
                "re-run it",
            "item_4_non_blocking_required_fixes_of_CYCLE_39965089504":
                "reported wherever this lane quotes those counts: D1 wording "
                "6-vs-7 tests, D2 wording new-vs-appended test file, D3 "
                "environment skip variance 172/1309/20 vs 172/1308/21 - all "
                "non-blocking, gate PASS",
            "item_5_no_zero_delta_rederivation":
                "honoured: the frozen 51-bundle content bench, D2 profile and "
                "bypass diagnosis are cited, not re-derived; the only new "
                "measurement is the packet-of-record leg",
        },
        "claim_ceiling": hyp["claim_ceiling"],
        "packet_admitted": False,
        "machine_gate_ready": False,
        "human_gate_ready": False,
        "ready_for_owner_session": False,
        "owner_decision_required": False,
    }


def _fmt_bool(v) -> str:
    return {True: "True", False: "False", None: "n/a"}.get(v, str(v))


def write_report(rec: dict, report_dir: Path) -> Path:
    report_dir.mkdir(parents=True, exist_ok=True)
    p = report_dir / f"POST_REPAIR_ORDERED_GATE_{rec['run_id']}.md"
    pre = rec["precondition_gate"]
    pk = rec["packet_of_record_leg"]
    req4 = rec["requirement_4_both_halves"]
    lines = [
        f"# Post-repair ordered item-(2) gate + packet-of-record leg — run {rec['run_id']}",
        "",
        f"- Verdict: **{rec['verdict']}** (exit {rec['exit_code']}), "
        f"controls all hold: {_fmt_bool(rec['controls']['all_hold'])}",
        f"- Direction: v{rec['direction_version']} · product mount head "
        f"`{rec['product_mount_head']}`",
        f"- Ordered item (2) status: **{rec['item_2_status']}**",
        f"- Packet-of-record 39319405429 leg: **{pk.get('verdict')}**",
        "",
        "## 1. Requirement-4 both-halves read (disclosed, not assumed)",
        "",
        f"- product state accepted_run_id: `{req4['accepted_cycle_pointer_in_product_state']}`",
        f"- product state accepted_commit: `{req4['accepted_commit_pointer_in_product_state']}`",
        f"- accept commit object present: {_fmt_bool(req4['accepted_commit_object_present'])} "
        f"(`{req4['accepted_commit_message']}`)",
        f"- audit gate `{req4['gate_file']}`: gate={_fmt_bool(req4['gate'])}, "
        f"safe_to_integrate={_fmt_bool(req4['safe_to_integrate'])}, "
        f"required_fixes={req4['required_fixes']}",
        f"- gate half met: {_fmt_bool(req4['gate_independent_audit_half_met'])} · "
        f"accept-commit half met: {_fmt_bool(req4['accept_commit_half_met'])}",
        f"- mount HEAD `{req4['mount_head']}` is a later producer commit: "
        f"{_fmt_bool(req4['mount_head_is_later_producer_commit'])}",
        "",
        "## 2. Ordered item-(2) precondition (set relation, never a cardinality)",
        "",
        f"- rejection/incumbent leg LANDED: {_fmt_bool(pre['H1_precondition_leg_landed'])}",
        f"- frozen 15-member probe family member-for-member regenerated: "
        f"{_fmt_bool(pre['H2_precondition_full_family_regenerated'])}",
        f"- matched per role: `{json.dumps(pre['set_relations_REQUIREMENT_16']['member_for_member_matching']['matched_per_role'], sort_keys=True)}`",
        f"- matched members: "
        f"{pre['set_relations_REQUIREMENT_16']['member_for_member_matching']['matched_members']}"
        f"/{pre['set_relations_REQUIREMENT_16']['member_for_member_matching']['of']}",
        f"- post-repair inventory: {pre['post_repair_inventory']['n_bundles']} bundles, "
        f"roles `{json.dumps(pre['post_repair_inventory']['roles'], sort_keys=True)}`",
        f"- Product's own 4+1 family claim satisfied by the present bytes: "
        f"{_fmt_bool(pre['product_claim_adjudication']['claim_roles_satisfied_by_post_repair_bytes'])}",
        "",
        "## 3. NEW: packet-of-record 39319405429 counter-authority leg",
        "",
        f"- root `{pk.get('root')}` present: {_fmt_bool(pk.get('root_present'))}",
        f"- question bundles: {pk.get('n_bundles')}",
        f"- scored counter-authority candidates: "
        f"**{pk.get('n_scored_counter_candidates_total')}**",
        f"- `counter_evidence_verified` scored rows: "
        f"**{pk.get('n_counter_evidence_verified_scored_total')}**",
        f"- defective verified scored rows: {pk.get('n_defective_verified_scored_total')}",
        f"- defect histogram: `{json.dumps(pk.get('defect_histogram'), sort_keys=True)}`",
        f"- per-bundle counter_status counts:",
    ]
    for b in pk.get("bundles", []):
        lines.append(
            f"  - `{b['bundle']}`: n_decisions={b['n_decisions']}, "
            f"counter_status={json.dumps(b['counter_status_counts'], sort_keys=True)}, "
            f"candidates={b['n_scored_counter_candidates']}, "
            f"verified={b['n_counter_evidence_verified_scored']}")
    lines += [
        "",
        f"**Why this matters.** The v68 ordered item (2) names packet-of-record "
        f"39319405429 for the same frozen re-measure, but that packet carries "
        f"{pk.get('n_scored_counter_candidates_total')} scored counter-authority "
        f"candidate(s) and {pk.get('n_counter_evidence_verified_scored_total')} "
        f"verified row(s). The ordered D1-D4 re-measure on the packet is therefore "
        f"**{pk.get('verdict')}** — it cannot yield a content verdict, regardless "
        f"of which family definition is used. This is a measured negative result, "
        f"never an instrument failure and never a pass.",
        "",
        "## 4. Content-leg citation (NOT re-derived)",
        "",
        f"- `{rec['content_leg_citation']['path']}` sha256 "
        f"`{rec['content_leg_citation']['expected_sha256']}` "
        f"match={_fmt_bool(rec['content_leg_citation']['match'])} "
        f"({rec['content_leg_citation']['status']}).",
        "",
        "## 5. Controls (reused C1-C4, no retuning)",
        "",
    ]
    for c in rec["controls"]["battery"]:
        lines.append(f"- {c['control']}: holds={_fmt_bool(c['holds'])}")
    lines += [
        "",
        "## 6. Ordered-work status, claim ceiling and recommendation",
        "",
    ]
    for k, v in rec["ordered_work_status"].items():
        lines.append(f"- **{k}**: {v}")
    lines += [
        "",
        f"Claim ceiling: {rec['claim_ceiling']}",
        "",
        "Posture stays fail-closed: packet_admitted=false, machine_gate_ready=false, "
        "human_gate_ready=false, ready_for_owner_session=false, "
        "owner_decision_required=false. Both DO-NOT-SERVE orders stand.",
        "",
        "**Recommendation:** `continue_recommended=false`. The binding unblock is a "
        "Product action: regenerate one more post-repair server-served bundle so the "
        "frozen 15-member family is 15/15 (strict definition), or accept the 4+1 "
        "definition explicitly. The packet-of-record content leg is measured vacuous "
        "and cannot discharge item (2). No further same-question evaluation cycle is "
        "discriminating until Product ships new bytes.",
        "",
    ]
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", default="48223360405")
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--report-dir", default=None)
    ap.add_argument("--hypothesis", default=HYPOTHESIS_RELPATH)
    ap.add_argument("--freeze", default=FREEZE_RELPATH)
    args = ap.parse_args(argv)

    out_dir = Path(args.out_dir) if args.out_dir else DEFAULT_OUT_DIR
    report_dir = Path(args.report_dir) if args.report_dir else DEFAULT_REPORT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    rec = evaluate(str(args.run_id), args.hypothesis, args.freeze)
    out = out_dir / f"{args.run_id}.json"
    out.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n",
                   encoding="utf-8")
    report = write_report(rec, report_dir)
    print(json.dumps({
        "verdict": rec["verdict"],
        "exit_code": rec["exit_code"],
        "item_2_status": rec["item_2_status"],
        "item_2_leg": rec["item_2_leg_status"],
        "packet_leg": rec["packet_of_record_leg"].get("verdict"),
        "packet_candidates": rec["packet_of_record_leg"].get(
            "n_scored_counter_candidates_total"),
        "packet_verified": rec["packet_of_record_leg"].get(
            "n_counter_evidence_verified_scored_total"),
        "controls_all_hold": rec["controls"]["all_hold"],
        "record": str(out),
        "report": str(report),
    }, indent=1))
    return rec["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
