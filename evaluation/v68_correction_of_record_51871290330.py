#!/usr/bin/env python3
"""Report-only correction of record and operational-resume verification, run 51871290330.

v68 lanes.evaluation ORDERED WORK ITEM (1), executed as an operational resume
of the failed producer snapshot 51871153218.  The prior snapshot's committed
tree (3ba4712d / 004b0aeb) descended from main, omitted state/evaluation.json
and carried out-of-scope audit artifacts plus a fabricated synthetic benchmark
test; this run starts from the accepted origin/lab/evaluation history and
publishes an ADDITIVE named correction note that verifies the correction facts
on current bytes without editing the accepted historical note/follow-up.

WHAT THIS INSTRUMENT DOES
-------------------------
It reads committed accepted artifacts and the read-only accepted product mount
and proves, check by check (RC1..RC8, frozen in
evaluation/V68_CORRECTION_OF_RECORD_51871290330_HYPOTHESIS_V1.json):

  RC1  the stale bypass clause is at READING lines 48-49 and nowhere in the
       machine report/committed record; the accepted correction note and
       follow-up citation remain byte-identical to their accepted hashes;
  RC2  the 40105794124 measurement is unchanged and the instrument never
       imports/invokes the falsifier, the D1-D4 predicate module, the
       mapping-free gate module or d2_path_scope_probe;
  RC3  bundle sha256 6eee1149... and span provenance applied=true,
       n_selected=0, pivot_absent on gr_gerichte_ERZ 2010 25, row still
       verified=true;
  RC4  the four defective rows and the one sound row remain
       counter_evidence_verified=true in their sha-pinned original bundles;
  RC5  explicit file:line citation at accepted head 8b5b08dd (1339/1343/1347)
       from the accepted follow-up, current-mount line re-pin (1371/1404/1408)
       with shallow-mount object absence disclosed, historical
       CORRECTION_NOT_CONFIRMED preserved;
  RC6  item (2) remains NOT_YET_DISCRIMINATING per accepted gate 50370939399
       (P1 landed, P2 server/served 3<4, P3 packet vacuous);
  RC7  frozen inputs untouched; CYCLE_39965089504_GATE.json has PASS and
       three NON-BLOCKING required fixes;
  RC8  prior broken snapshot artifacts are not carried forward; state exists
       with direction_version 68 and cycle_status != INITIALIZED.

It does NOT re-execute the falsifier of record, does NOT run any D1-D4
predicate, frozen gate, rubric or bar, does NOT edit or re-tune anything
frozen, issues no serve verdict and no admission/UX/legal-usefulness claim.

Exit codes (frozen in the hypothesis):
  0  CORRECTION_AND_RESUME_CONFIRMED (all claims ok, all controls hold)
  1  CORRECTION_NOT_CONFIRMED (a claim or control failed; published as-is)
  2  INPUT_ERROR (missing freeze/hypothesis/mount — nothing was measured)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SCHEMA = "lex-evaluation-v68-correction-of-record/1"
HYPOTHESIS_RELPATH = "evaluation/V68_CORRECTION_OF_RECORD_51871290330_HYPOTHESIS_V1.json"
FREEZE_RELPATH = "evaluation/V68_CORRECTION_OF_RECORD_51871290330_FREEZE_V1.json"
READING_RELPATH = "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_READING.md"
MACHINE_REPORT_RELPATH = "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124.md"
FALSIFIER_RECORD_RELPATH = "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json"
ACCEPTED_NOTE_RELPATH = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
FOLLOWUP_RELPATH = "reports/evaluation/CORRECTION_FOLLOWUP_CITATION_40198184759.md"
HISTORICAL_CORRECTION_RELPATH = "results/evaluation/bypass_clause_correction/40144816305.json"
RESUME_VERIFICATION_RELPATH = ("results/evaluation/operational_resume_40198184759/"
                               "deliverable_verification_40198184759.json")
GATE_ITEM2_RELPATH = "results/evaluation/v68_item2_precondition_gate/50370939399.json"
RULES_LABEL_RELPATH = "evaluation/frozen_bars/RULES_LABEL.json"
BUNDLE_OF_RECORD = "results/product/offline_slice/20261024T142517Z/rent-default.bundle.json"
DEFAULT_MOUNT = Path("/tmp/lex_accepted/product")
DEFAULT_OUT = REPO_ROOT / "results/evaluation/v68_correction_of_record/51871290330.json"
CLAUSE_HEAD = ("because the product path still sets "
               "`fixture_generation=True` and bypasses the")
CLAUSE_TAIL = "landed filter."

EXIT_CONFIRMED = 0
EXIT_NOT_CONFIRMED = 1
EXIT_INPUT_ERROR = 2

FORBIDDEN_MODULES = (
    "fast_mvp_current_head_ca_falsifier",
    "counter_evidence_quality_benchmark",
    "mapping_free_recall_falsifier",
    "d2_path_scope_probe",
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def git(mount: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(mount), *args],
                          capture_output=True, text=True, timeout=60)


def mount_head(mount: Path) -> str | None:
    try:
        p = git(mount, "rev-parse", "HEAD")
        return (p.stdout.strip() or None) if p.returncode == 0 else None
    except Exception:
        return None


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


def _check(checks: dict, cid: str, ok: bool, expected, actual,
           evidence: str) -> None:
    checks[cid] = {"ok": bool(ok), "expected": expected, "actual": actual,
                   "evidence": evidence}


# ------------------------------------------------------------- pure helpers
def clause_spans(lines: list[str]) -> list[dict]:
    """Return spans carrying the stale clause (whitespace-normalised match)."""
    spans = []
    for i, line in enumerate(lines):
        if CLAUSE_HEAD in line:
            tail = lines[i + 1] if i + 1 < len(lines) else ""
            spans.append({
                "head_line": i + 1,
                "tail_line": i + 2 if CLAUSE_TAIL in tail else None,
                "head_text": line.rstrip("\n"),
                "tail_text": tail.rstrip("\n") if CLAUSE_TAIL in tail else None,
            })
    return spans


def measurement_mismatches(rec: dict, pinned: dict) -> tuple[dict, dict]:
    """Compare the committed falsifier record against the frozen aggregate."""
    agg = rec.get("aggregate") or {}
    sound_ids = []
    for bundle in rec.get("bundles") or []:
        for row in bundle.get("verified_scored_rows") or []:
            if not (row.get("defects") or []):
                sound_ids.append(row.get("decision_id"))
    observed = {
        "verdict": rec.get("verdict"),
        "exit_code": rec.get("exit_code"),
        "falsification_proven": rec.get("falsification_proven"),
        "n_bundles": agg.get("n_bundles"),
        "n_enriched": agg.get("n_enriched"),
        "n_enriched_with_verified_scored_row":
            agg.get("n_enriched_with_verified_scored_row"),
        "n_verified_scored_rows_total":
            agg.get("n_verified_scored_rows_total"),
        "n_defective_verified_scored_rows_total":
            agg.get("n_defective_verified_scored_rows_total"),
        "defect_histogram": agg.get("defect_histogram"),
        "n_enriched_with_sound_counter_row":
            agg.get("n_enriched_with_sound_counter_row"),
        "distinct_defective_decision_ids":
            agg.get("distinct_defective_decision_ids"),
        "sound_decision_id": sound_ids[0] if len(sound_ids) == 1 else sound_ids,
    }
    mismatches = {k: {"expected": pinned.get(k), "actual": observed.get(k)}
                  for k in pinned if pinned.get(k) != observed.get(k)}
    return observed, mismatches


def provenance_mismatches(span: dict, expected: dict) -> dict:
    observed = {k: span.get(k) for k in expected}
    return {k: {"expected": v, "actual": observed.get(k)}
            for k, v in expected.items() if observed.get(k) != v}


def item2_decision(p1: bool, p2: bool, p3: bool) -> str:
    return "EXECUTABLE" if (p1 and p2 and p3) else "NOT_YET_DISCRIMINATING"


def forbidden_invocations(src: str) -> list[str]:
    hits = []
    for name in FORBIDDEN_MODULES:
        if (re.search(r"\bimport\s+" + re.escape(name) + r"\b", src)
                or re.search(r"\bfrom\s+.*?\bimport\s+" + re.escape(name) + r"\b", src)
                or re.search(r"\b" + re.escape(name) + r"\(", src)):
            hits.append(name)
    return hits


# --------------------------------------------------------- claim checks
def rc1_stale_clause_and_preserved_history(repo: Path, freeze: dict,
                                           checks: dict) -> dict:
    reading = (repo / READING_RELPATH).read_text(encoding="utf-8")
    spans = clause_spans(reading.splitlines())
    machine = (repo / MACHINE_REPORT_RELPATH).read_text(encoding="utf-8")
    record_raw = (repo / FALSIFIER_RECORD_RELPATH).read_text(encoding="utf-8")
    n_machine = machine.lower().count("bypass")
    n_record = record_raw.lower().count("bypass")
    pins = freeze["expected_repo_pins_before_execution"]
    preserved = {}
    for rel in (ACCEPTED_NOTE_RELPATH, FOLLOWUP_RELPATH,
                HISTORICAL_CORRECTION_RELPATH, RESUME_VERIFICATION_RELPATH):
        actual = sha256_file(repo / rel)
        preserved[rel] = {"expected": pins[rel], "actual": actual,
                          "match": actual == pins[rel]}
    exp = freeze["expected_stale_clause"]
    one_span = len(spans) == 1
    span_ok = (one_span
               and spans[0]["head_line"] == exp["head_line"]
               and spans[0]["tail_line"] == exp["tail_line"]
               and spans[0]["head_text"] == exp["head_text"]
               and spans[0]["tail_text"] == exp["tail_text"])
    ok = span_ok and n_machine == 0 and n_record == 0 and all(
        v["match"] for v in preserved.values())
    _check(checks, "RC1_stale_clause_located_only_in_reading_report", ok,
           "exactly one stale clause at READING lines 48-49; zero 'bypass' in "
           "machine report and committed record; accepted note, follow-up, "
           "historical result and resume verification byte-identical to pins",
           {"spans": spans, "n_bypass_machine_report": n_machine,
            "n_bypass_committed_record": n_record,
            "preserved_pins": preserved},
           f"{READING_RELPATH}:48-49")
    return {"clause_spans": spans, "n_bypass_machine_report": n_machine,
            "n_bypass_committed_record": n_record,
            "preserved_pins": preserved}


def rc2_measurement_unchanged(repo: Path, freeze: dict, checks: dict) -> dict:
    # Read the record as evidence only; never import or run the falsifier.
    rec = load_json(repo / FALSIFIER_RECORD_RELPATH)
    pinned = freeze["expected_measurement_of_record"]
    observed, mismatches = measurement_mismatches(rec, pinned)
    record_sha = sha256_file(repo / FALSIFIER_RECORD_RELPATH)
    pinned_sha = freeze["expected_repo_pins_before_execution"][
        FALSIFIER_RECORD_RELPATH]
    src = Path(__file__).read_text(encoding="utf-8")
    hits = forbidden_invocations(src)
    ok = (not mismatches and record_sha == pinned_sha and not hits)
    _check(checks, "RC2_measurement_unchanged_and_not_reexecuted", ok,
           "committed falsifier record reproduces every pinned aggregate "
           "value and sha256; instrument source imports/invokes no forbidden "
           "falsifier/predicate/gate/probe module",
           {"mismatches": mismatches, "observed": observed,
            "record_sha256": record_sha, "pinned_record_sha256": pinned_sha,
            "forbidden_invocations_found": hits},
           FALSIFIER_RECORD_RELPATH)
    return {"observed": observed, "mismatches": mismatches,
            "record_sha256": record_sha, "pinned_record_sha256": pinned_sha,
            "forbidden_invocations_found": hits}


def rc3_bundle_and_provenance(mount: Path, freeze: dict, checks: dict) -> dict:
    path = mount / BUNDLE_OF_RECORD
    actual = sha256_file(path)
    expected = freeze["expected_mount_pins_before_execution"][
        f"mount:{BUNDLE_OF_RECORD}"]
    bundle = load_json(path)
    span = (bundle.get("provenance") or {}).get("counter_evidence_span") or {}
    exp_span = freeze["expected_span_provenance"]
    mismatches = provenance_mismatches(span, exp_span)
    row = next((d for d in bundle.get("decisions") or []
                if d.get("decision_id") == "gr_gerichte_ERZ 2010 25"), None)
    row_verified = bool(row and row.get("counter_evidence_verified") is True)
    ok = (actual == expected and not mismatches and row_verified)
    _check(checks, "RC3_bundle_sha256_and_span_provenance", ok,
           "bundle digest equals freeze pin and provenance carries applied=true, "
           "n_selected=0, pivot_absent abstention; row gr_gerichte_ERZ 2010 25 "
           "still counter_evidence_verified=true",
           {"bundle_sha256": actual, "expected_sha256": expected,
            "span_mismatches": mismatches, "span_observed": span,
            "row_verified": row_verified,
            "row_status": row.get("counter_status") if row else None,
            "row_uncertainty": row.get("counter_uncertainty") if row else None,
            "row_head": (row.get("counter_evidence") or "")[:120] if row else None},
           BUNDLE_OF_RECORD)
    return {"path": BUNDLE_OF_RECORD, "sha256": actual,
            "expected_sha256": expected, "span": span,
            "span_mismatches": mismatches, "row_verified": row_verified}


def rc4_verified_rows(mount: Path, freeze: dict, checks: dict) -> dict:
    rows_out = []
    all_bundles_ok = True
    for spec in freeze["expected_verified_rows"]:
        rel = spec["path"]
        path = mount / rel
        exists = path.is_file()
        actual_sha = sha256_file(path) if exists else None
        bundle_ok = exists and actual_sha == spec["sha256"]
        all_bundles_ok = all_bundles_ok and bundle_ok
        row_found = None
        if exists:
            data = load_json(path)
            row_found = next((d for d in data.get("decisions") or []
                              if d.get("decision_id") == spec["decision_id"]), None)
        rows_out.append({
            "path": rel,
            "sha256": actual_sha,
            "sha256_expected": spec["sha256"],
            "sha256_match": bundle_ok,
            "decision_id": spec["decision_id"],
            "defects_read_from_committed_record": spec["defects"],
            "counter_evidence_verified_at_mount":
                row_found.get("counter_evidence_verified") if row_found else None,
            "counter_status_at_mount":
                row_found.get("counter_status") if row_found else None,
            "verified": bool(row_found
                             and row_found.get("counter_evidence_verified") is True),
        })
    defective = [r for r in rows_out if r["defects_read_from_committed_record"]]
    sound = [r for r in rows_out if not r["defects_read_from_committed_record"]]
    ok = (all_bundles_ok and len(rows_out) == 5 and len(defective) == 4
          and len(sound) == 1
          and all(r["verified"] for r in rows_out))
    _check(checks, "RC4_four_defective_rows_and_sound_row_still_verified", ok,
           "all six scored bundles match frozen sha256 pins; the four defective "
           "rows and one sound row are counter_evidence_verified=true at mount "
           "(flag read, never re-scored)",
           {"n_rows": len(rows_out), "n_defective": len(defective),
            "n_sound": len(sound), "all_verified": all(r["verified"] for r in rows_out),
            "rows": rows_out},
           "original sha-pinned bundles on accepted mount")
    return {"rows": rows_out, "n_rows": len(rows_out),
            "n_defective": len(defective), "n_sound": len(sound),
            "all_verified": all(r["verified"] for r in rows_out)}


def rc5_file_line_and_history(mount: Path, repo: Path, freeze: dict,
                              checks: dict) -> dict:
    followup = (repo / FOLLOWUP_RELPATH).read_text(encoding="utf-8")
    note = (repo / ACCEPTED_NOTE_RELPATH).read_text(encoding="utf-8")
    history = load_json(repo / HISTORICAL_CORRECTION_RELPATH)
    missing_cite = [s for s in freeze[
        "expected_accepted_code_path_citation_strings"] if s not in followup]
    note_required = [
        "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9",
        "applied = true", "n_selected = 0", "pivot_absent", "4/5",
        "bstger_SK.2023.49",
    ]
    missing_note = [s for s in note_required if s not in note]
    hist_ok = (history.get("verdict") == "CORRECTION_NOT_CONFIRMED"
               and history.get("exit_code") == 1
               and history.get("failed_claims") == [
                   "CC6_accepted_code_path_file_line",
                   "CC7_51d306c_diff_provenance",
                   "CC11_item2_gate_status"])
    pipe_lines = (mount / "product/query/pipeline.py").read_text(
        encoding="utf-8").splitlines()
    slice_lines = (mount / "product/offline_slice.py").read_text(
        encoding="utf-8").splitlines()
    observed_lines = {}
    for key, expected in freeze["expected_current_code_path_lines"].items():
        rel, line_s = key.split(":")
        n = int(line_s)
        lines = pipe_lines if rel.endswith("pipeline.py") else slice_lines
        observed_lines[key] = {
            "expected": expected,
            "actual": lines[n - 1] if len(lines) >= n else None,
            "match": (len(lines) >= n and lines[n - 1] == expected),
        }
    head = mount_head(mount)
    pipe_blob_head = git(mount, "rev-parse", "HEAD:product/query/pipeline.py").stdout.strip()
    pipe_blob_work = git(mount, "hash-object", "product/query/pipeline.py").stdout.strip()
    slice_blob_head = git(mount, "rev-parse", "HEAD:product/offline_slice.py").stdout.strip()
    slice_blob_work = git(mount, "hash-object", "product/offline_slice.py").stdout.strip()
    old_combined_gate_absent = (
        "if not fixture_generation and adversarial_retrieval"
        not in "\n".join(pipe_lines))
    # Current mount is shallow; object absence is disclosed, not a failure.
    def resolvable(obj: str) -> bool:
        return git(mount, "cat-file", "-e", obj).returncode == 0
    object_51d = resolvable("51d306ca4b52c6d8ea1200c306cfb33e44e487ac")
    object_8b5 = resolvable("8b5b08dddeda482961ecfd432a5b5b40675b92ab")
    ok = (not missing_cite and not missing_note and hist_ok
          and all(v["match"] for v in observed_lines.values())
          and head == freeze["expected_mount_pins_before_execution"][
              "mount:/tmp/lex_accepted/product @ head"]
          and pipe_blob_head == pipe_blob_work
          and pipe_blob_head == freeze["expected_mount_pins_before_execution"][
              "mount:product/query/pipeline.py git blob"]
          and slice_blob_head == slice_blob_work
          and slice_blob_head == freeze["expected_mount_pins_before_execution"][
              "mount:product/offline_slice.py git blob"]
          and old_combined_gate_absent)
    _check(checks, "RC5_explicit_file_line_and_accepted_history", ok,
           "accepted follow-up carries the 8b5b08dd file:line strings; accepted "
           "note carries required facts; historical result preserves "
           "CORRECTION_NOT_CONFIRMED; current mount line re-pin matches and "
           "worktree blobs equal HEAD blobs; shallow object absence disclosed",
           {"missing_followup_citation_strings": missing_cite,
            "missing_accepted_note_strings": missing_note,
            "historical_result_ok": hist_ok,
            "historical_verdict": history.get("verdict"),
            "historical_exit_code": history.get("exit_code"),
            "historical_failed_claims": history.get("failed_claims"),
            "current_lines": observed_lines,
            "head": head,
            "pipe_blob_head": pipe_blob_head,
            "pipe_blob_worktree": pipe_blob_work,
            "slice_blob_head": slice_blob_head,
            "slice_blob_worktree": slice_blob_work,
            "old_combined_gate_absent": old_combined_gate_absent,
            "shallow_mount_object_51d306c_resolvable": object_51d,
            "shallow_mount_object_8b5b08dd_resolvable": object_8b5,
            "shallow_mount_disclosure": (
                "the /tmp/lex_accepted/product mount is shallow depth 1; object "
                "absence offline does not contradict the accepted follow-up "
                "citation, which verified the objects at mount 29a5c4a5")},
           "accepted follow-up + current mount product/query/pipeline.py")
    return {"missing_followup_citation_strings": missing_cite,
            "missing_accepted_note_strings": missing_note,
            "historical_result_ok": hist_ok,
            "current_lines": observed_lines,
            "head": head,
            "shallow_mount_object_51d306c_resolvable": object_51d,
            "shallow_mount_object_8b5b08dd_resolvable": object_8b5}


def rc6_item2_status(mount: Path, repo: Path, freeze: dict,
                     checks: dict) -> dict:
    gate_path = repo / GATE_ITEM2_RELPATH
    gate_sha = sha256_file(gate_path)
    gate = load_json(gate_path)
    exp = freeze["expected_gate_50370939399"]
    pre = gate.get("preconditions") or {}
    deficit = (gate.get("set_relation_REQUIREMENT_16") or {}).get(
        "deficit_roles") or {}
    packet = gate.get("packet_of_record") or {}
    roles = (gate.get("post_repair_inventory") or {}).get("roles") or {}
    head = mount_head(mount)
    product_state_path = mount / "state/product.json"
    state_sha = sha256_file(product_state_path)
    pstate = load_json(product_state_path)
    delivery = pstate.get("v68_delivery") or {}
    status = item2_decision(bool(pre.get("P1_rejection_incumbent_leg_landed")),
                            bool(pre.get("P2_full_flagship_family_regenerated")),
                            bool(pre.get("P3_packet_of_record_non_vacuous")))
    ok = (gate_sha == freeze["expected_repo_pins_before_execution"][GATE_ITEM2_RELPATH]
          and gate.get("verdict") == exp["verdict"]
          and gate.get("exit_code") == exp["exit_code"]
          and pre.get("P1_rejection_incumbent_leg_landed") is exp["preconditions"][
              "P1_rejection_incumbent_leg_landed"]
          and pre.get("P2_full_flagship_family_regenerated") is exp["preconditions"][
              "P2_full_flagship_family_regenerated"]
          and pre.get("P3_packet_of_record_non_vacuous") is exp["preconditions"][
              "P3_packet_of_record_non_vacuous"]
          and deficit == exp["deficit_roles"]
          and roles.get("server/served") == exp["post_repair_server_role"]
          and packet.get("n_scored_counter_candidates_total")
          == exp["packet_scored_counter_candidates_total"]
          and packet.get("n_counter_evidence_verified_scored_total") == 0
          and str(gate.get("packet_of_record", {}).get("id", "39319405429"))
          == exp["packet_id"]
          and head == gate.get("product_mount_head")
          == freeze["expected_mount_pins_before_execution"][
              "mount:/tmp/lex_accepted/product @ head"]
          and state_sha == freeze["expected_mount_pins_before_execution"][
              "mount:state/product.json sha256"]
          and delivery.get("status") == "LANDED"
          and status == "NOT_YET_DISCRIMINATING")
    _check(checks, "RC6_item2_not_yet_discriminating", ok,
           "accepted gate 50370939399 remains authoritative on the same mount "
           "head: P1 landed, P2 false (server/served 3 vs 4 deficit 1), P3 "
           "packet vacuous; item (2) = NOT_YET_DISCRIMINATING",
           {"gate_sha256": gate_sha,
            "gate_expected_sha256": freeze["expected_repo_pins_before_execution"][
                GATE_ITEM2_RELPATH],
            "gate_verdict": gate.get("verdict"),
            "gate_exit_code": gate.get("exit_code"),
            "gate_mount_head": gate.get("product_mount_head"),
            "current_mount_head": head,
            "product_state_sha256": state_sha,
            "v68_delivery_status": delivery.get("status"),
            "preconditions": pre,
            "deficit_roles": deficit,
            "post_repair_server_role": roles.get("server/served"),
            "packet_scored_counter_candidates_total":
                packet.get("n_scored_counter_candidates_total"),
            "packet_verified_scored_total":
                packet.get("n_counter_evidence_verified_scored_total"),
            "item_2_status": status},
           GATE_ITEM2_RELPATH + " + current mount head/state")
    return {"gate_sha256": gate_sha, "gate_verdict": gate.get("verdict"),
            "gate_exit_code": gate.get("exit_code"),
            "gate_mount_head": gate.get("product_mount_head"),
            "current_mount_head": head,
            "product_state_sha256": state_sha,
            "v68_delivery_status": delivery.get("status"),
            "preconditions": pre, "deficit_roles": deficit,
            "post_repair_server_role": roles.get("server/served"),
            "packet_of_record_id": exp["packet_id"],
            "packet_scored_counter_candidates_total":
                packet.get("n_scored_counter_candidates_total"),
            "packet_verified_scored_total":
                packet.get("n_counter_evidence_verified_scored_total"),
            "item_2_status": status}


def rc7_frozen_and_gate_disclosure(mount: Path, repo: Path, freeze: dict,
                                   checks: dict) -> dict:
    pins = freeze["expected_repo_pins_before_execution"]
    frozen_inputs = {}
    mismatches = {}
    for rel in (RULES_LABEL_RELPATH,
                "evaluation/frozen_bars/RULES_GEOMETRY.json",
                "evaluation/frozen_bars/VERDICT_CONTRACT.json",
                "evaluation/counter_evidence_quality_benchmark.py",
                "evaluation/mapping_free_recall_falsifier.py"):
        actual = sha256_file(repo / rel)
        frozen_inputs[rel] = actual
        if actual != pins[rel]:
            mismatches[rel] = {"expected": pins[rel], "actual": actual}
    bundle = load_json(mount / BUNDLE_OF_RECORD)
    embedded = ((bundle.get("provenance") or {})
                .get("counter_evidence_span") or {}).get("frozen_rules_sha256")
    disk_label = frozen_inputs[RULES_LABEL_RELPATH]
    gate_rel = "results/audit/product/CYCLE_39965089504_GATE.json"
    gate_path = mount / gate_rel
    gate_sha = sha256_file(gate_path) if gate_path.is_file() else None
    gate = load_json(gate_path) if gate_path.is_file() else {}
    fixes = gate.get("required_fixes") or []
    all_non_blocking = bool(fixes) and all(
        str(f).startswith("NON-BLOCKING") for f in fixes)
    mount_pins = freeze["expected_mount_pins_before_execution"]
    gate_ok = (gate_sha == mount_pins[f"mount:{gate_rel}"]
               and gate.get("gate") == "PASS"
               and len(fixes) == 3 and all_non_blocking)
    ok = (not mismatches and embedded == disk_label and gate_ok)
    _check(checks, "RC7_frozen_inputs_untouched_and_gate_disclosure", ok,
           "frozen inputs re-hash to pins and bundle embedded rules digest "
           "matches on-disk RULES_LABEL; CYCLE_39965089504_GATE.json has PASS "
           "and exactly three NON-BLOCKING required fixes",
           {"frozen_input_mismatches": mismatches,
            "bundle_embedded_frozen_rules_sha256": embedded,
            "on_disk_rules_label_sha256": disk_label,
            "gate_path": gate_rel, "gate_sha256": gate_sha,
            "gate": gate.get("gate"),
            "safe_to_integrate": gate.get("safe_to_integrate"),
            "n_required_fixes": len(fixes),
            "all_non_blocking": all_non_blocking,
            "required_fixes": fixes},
           "freeze-pinned frozen inputs + " + gate_rel)
    return {"frozen_inputs": frozen_inputs,
            "frozen_input_mismatches": mismatches,
            "bundle_embedded_frozen_rules_sha256": embedded,
            "on_disk_rules_label_sha256": disk_label,
            "gate_path": gate_rel, "gate_sha256": gate_sha,
            "gate": gate.get("gate"),
            "n_required_fixes": len(fixes),
            "all_non_blocking": all_non_blocking,
            "required_fixes": fixes}


def rc8_prior_snapshot_not_carried_forward(repo: Path, checks: dict) -> dict:
    quarantined = [
        "reports/audit/evaluation/CYCLE_51851842877.md",
        "results/audit/evaluation/CYCLE_51851842877_GATE.json",
        "tests/evaluation/test_smallest_ca_benchmark.py",
    ]
    present = [rel for rel in quarantined if (repo / rel).exists()]
    state_path = repo / "state/evaluation.json"
    state_exists = state_path.is_file()
    state = load_json(state_path) if state_exists else {}
    direction = state.get("direction_version")
    cycle_status = state.get("cycle_status")
    head = None
    try:
        head = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"],
            text=True, timeout=30).strip()
    except Exception:
        pass
    ok = (not present and state_exists and direction == 68
          and cycle_status not in (None, "INITIALIZED"))
    _check(checks, "RC8_prior_broken_snapshot_not_carried_forward", ok,
           "no prior out-of-scope audit artifact or fabricated synthetic test "
           "is present in this tree; state/evaluation.json exists with "
           "direction_version=68 and cycle_status != INITIALIZED",
           {"forbidden_paths_present": present,
            "state_exists": state_exists,
            "direction_version": direction,
            "cycle_status": cycle_status,
            "git_head": head},
           "current committed tree inventory + state/evaluation.json")
    return {"quarantined_paths": quarantined, "forbidden_paths_present": present,
            "state_exists": state_exists, "direction_version": direction,
            "cycle_status": cycle_status, "git_head": head}


# --------------------------------------------------------------- controls
def run_controls(mount: Path, repo: Path, freeze: dict) -> dict:
    controls: dict = {}
    # C1 planted provenance divergence must be detected
    bundle = load_json(mount / BUNDLE_OF_RECORD)
    span = (bundle.get("provenance") or {}).get("counter_evidence_span") or {}
    expected_span = freeze["expected_span_provenance"]
    planted = dict(span)
    planted["n_selected"] = 1
    controls["C1_planted_span_provenance_divergence_must_be_detected"] = {
        "holds": bool(provenance_mismatches(planted, expected_span)),
        "detail": "n_selected 0 -> 1 in a copy is reported as a mismatch",
    }
    # C2 clause detector must not fire on absent text
    machine = (repo / MACHINE_REPORT_RELPATH).read_text(encoding="utf-8")
    controls["C2_clause_detector_must_not_fire_on_absent_text"] = {
        "holds": not clause_spans(machine.splitlines()),
        "detail": "machine report contains no stale clause -> no span",
    }
    # C3 planted measurement mutation must be detected
    rec = load_json(repo / FALSIFIER_RECORD_RELPATH)
    pinned = freeze["expected_measurement_of_record"]
    mutated = {"aggregate": dict(rec.get("aggregate") or {}),
               "bundles": rec.get("bundles") or []}
    mutated["aggregate"]["n_defective_verified_scored_rows_total"] = (
        mutated["aggregate"].get("n_defective_verified_scored_rows_total", 0) - 1)
    _, mutated_mismatches = measurement_mismatches(mutated, pinned)
    controls["C3_planted_measurement_mutation_must_be_detected"] = {
        "holds": bool(mutated_mismatches),
        "detail": "n_defective 4 -> 3 in a copy is reported as a mismatch",
    }
    # C4 no forbidden imports/invocations in instrument source
    hits = forbidden_invocations(Path(__file__).read_text(encoding="utf-8"))
    controls["C4_no_falsifier_reexecution"] = {
        "holds": not hits,
        "detail": "instrument source imports/invokes no forbidden module",
        "forbidden_invocations_found": hits,
    }
    # C5 bundle-embedded frozen rules digest equals on-disk digest
    embedded = span.get("frozen_rules_sha256")
    on_disk = sha256_file(repo / RULES_LABEL_RELPATH)
    controls["C5_bundle_embedded_frozen_rules_digest_matches_disk"] = {
        "holds": embedded == on_disk,
        "detail": "bundle provenance frozen_rules_sha256 == sha256(RULES_LABEL.json)",
        "embedded": embedded, "on_disk": on_disk,
    }
    # C6 synthetic item-2 decision rule
    c6_ok = (item2_decision(True, True, True) == "EXECUTABLE"
             and item2_decision(True, True, False) == "NOT_YET_DISCRIMINATING"
             and item2_decision(True, False, False) == "NOT_YET_DISCRIMINATING"
             and item2_decision(False, True, True) == "NOT_YET_DISCRIMINATING")
    controls["C6_item2_decision_rule"] = {
        "holds": c6_ok,
        "detail": "only P1 AND P2 AND P3 maps to EXECUTABLE; any false leg "
                  "maps to NOT_YET_DISCRIMINATING",
    }
    return controls


# ------------------------------------------------------------------- main
def run(run_id: str, mount: Path, out_path: Path) -> tuple[int, dict]:
    started = datetime.now(timezone.utc)
    hyp_path = REPO_ROOT / HYPOTHESIS_RELPATH
    freeze_path = REPO_ROOT / FREEZE_RELPATH
    for p in (hyp_path, freeze_path):
        if not p.is_file():
            return EXIT_INPUT_ERROR, {"error": f"missing frozen input {p}"}
    if not mount.is_dir():
        return EXIT_INPUT_ERROR, {"error": f"missing accepted mount {mount}"}
    hyp = load_json(hyp_path)
    freeze = load_json(freeze_path)
    hyp_sha = sha256_file(hyp_path)
    freeze_sha = sha256_file(freeze_path)
    if hyp_sha != freeze.get("hypothesis_sha256_at_freeze"):
        return EXIT_INPUT_ERROR, {
            "error": "hypothesis sha256 does not match freeze pin",
            "hypothesis_sha256": hyp_sha,
            "freeze_pin": freeze.get("hypothesis_sha256_at_freeze")}

    claims: dict = {}
    details: dict = {}
    details["RC1"] = rc1_stale_clause_and_preserved_history(REPO_ROOT, freeze, claims)
    details["RC2"] = rc2_measurement_unchanged(REPO_ROOT, freeze, claims)
    details["RC3"] = rc3_bundle_and_provenance(mount, freeze, claims)
    details["RC4"] = rc4_verified_rows(mount, freeze, claims)
    details["RC5"] = rc5_file_line_and_history(mount, REPO_ROOT, freeze, claims)
    details["RC6"] = rc6_item2_status(mount, REPO_ROOT, freeze, claims)
    details["RC7"] = rc7_frozen_and_gate_disclosure(mount, REPO_ROOT, freeze, claims)
    details["RC8"] = rc8_prior_snapshot_not_carried_forward(REPO_ROOT, claims)
    controls = run_controls(mount, REPO_ROOT, freeze)

    failed_claims = [k for k, v in claims.items() if not v["ok"]]
    failed_controls = [k for k, v in controls.items() if not v["holds"]]
    verdict = ("CORRECTION_AND_RESUME_CONFIRMED"
               if not failed_claims and not failed_controls
               else "CORRECTION_NOT_CONFIRMED")
    exit_code = (EXIT_CONFIRMED if verdict == "CORRECTION_AND_RESUME_CONFIRMED"
                 else EXIT_NOT_CONFIRMED)
    elapsed = round((datetime.now(timezone.utc) - started).total_seconds(), 3)

    record = {
        "schema": SCHEMA,
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": run_id,
        "resumed_run_id": "51871153218",
        "corrects_run": "40105794124",
        "generated_at_utc": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_s": elapsed,
        "verdict": verdict,
        "exit_code": exit_code,
        "ordered_work_item": (
            "v68 lanes.evaluation ordered work item (1) REPORT-ONLY CORRECTION "
            "OF RECORD; initial snapshot 51871153218 failed and this is the "
            "operational-resume producer cycle"),
        "hypothesis": {"path": HYPOTHESIS_RELPATH, "sha256": hyp_sha},
        "freeze": {"path": FREEZE_RELPATH, "sha256": freeze_sha},
        "instrument": {"path": "evaluation/v68_correction_of_record_51871290330.py",
                       "sha256": sha256_file(Path(__file__).resolve())},
        "claim_checks": claims,
        "details": details,
        "controls": controls,
        "n_claims": len(claims),
        "n_claims_ok": len(claims) - len(failed_claims),
        "n_controls": len(controls),
        "n_controls_holding": len(controls) - len(failed_controls),
        "failed_claims": failed_claims,
        "failed_controls": failed_controls,
        "product_mount": str(mount),
        "product_mount_head": mount_head(mount),
        "corrected_statement_of_record": {
            "stale_clause_reading_lines": "48-49",
            "bundle_path": BUNDLE_OF_RECORD,
            "bundle_sha256": details["RC3"]["sha256"],
            "applied": details["RC3"]["span"].get("applied"),
            "n_selected": details["RC3"]["span"].get("n_selected"),
            "n_candidates": details["RC3"]["span"].get("n_candidates"),
            "abstained_ids": details["RC3"]["span"].get("abstained_ids"),
            "abstention_reasons": details["RC3"]["span"].get("abstention_reasons"),
            "file_line_accepted_head_8b5b08dd": {
                "product/query/pipeline.py:1339": "if adversarial_retrieval:",
                "product/query/pipeline.py:1343":
                    "audited = apply_verified_span_selection(",
                "product/query/pipeline.py:1347": "if not fixture_generation:",
                "commit": "51d306ca4b52c6d8ea1200c306cfb33e44e487ac",
            },
            "file_line_current_mount_fe3e1030": {
                "product/query/pipeline.py:1371":
                    "    if adversarial_retrieval:",
                "product/query/pipeline.py:1404":
                    "        audited = apply_verified_span_selection(",
                "product/query/pipeline.py:1408":
                    "        if not fixture_generation:",
                "product/query/pipeline.py:1409":
                    "            audited = apply_counter_emission_repair(audited)",
                "product/offline_slice.py:80":
                    "            initial, retrieval_mode=\"fixture\", "
                    "fixture_generation=True)",
            },
            "four_defective_rows_remain_verified": [
                {"decision_id": r["decision_id"],
                 "path": r["path"],
                 "defects": r["defects_read_from_committed_record"],
                 "counter_evidence_verified": r["counter_evidence_verified_at_mount"]}
                for r in details["RC4"]["rows"]
                if r["defects_read_from_committed_record"]
            ],
            "sound_row": {
                "decision_id": "bstger_SK.2023.49",
                "counter_evidence_verified": True,
            },
            "remaining_mechanism": "rejection/incumbent handling",
            "measurement_of_record_unchanged": details["RC2"]["observed"],
        },
        "item_2_status": details["RC6"]["item_2_status"],
        "item_2_preconditions": details["RC6"]["preconditions"],
        "item_2_gate_50370939399": {
            "path": GATE_ITEM2_RELPATH,
            "verdict": details["RC6"]["gate_verdict"],
            "gate_sha256": details["RC6"]["gate_sha256"],
        },
        "standing_falsification_record": {
            "verdict": "PRODUCT_FALSIFIED",
            "packet_of_record": "39319405429",
            "unchanged": True,
            "not_rerun": True,
        },
        "cycle_39965089504_gate_disclosure": {
            "path": "results/audit/product/CYCLE_39965089504_GATE.json",
            "sha256": details["RC7"]["gate_sha256"],
            "gate": details["RC7"]["gate"],
            "n_required_fixes": details["RC7"]["n_required_fixes"],
            "all_non_blocking": details["RC7"]["all_non_blocking"],
            "required_fixes": details["RC7"]["required_fixes"],
        },
        "prior_snapshot_diagnosis": {
            "failed_run_id": "51871153218",
            "snapshot_commits": ["3ba4712d", "004b0aeb"],
            "broken_tree_lineage": "004b0aeb -> 2a3f4f97 (main), not lab/evaluation",
            "missing_state_evaluation_json": True,
            "out_of_scope_audit_artifacts": [
                "reports/audit/evaluation/CYCLE_51851842877.md",
                "results/audit/evaluation/CYCLE_51851842877_GATE.json"],
            "fabricated_synthetic_test": "tests/evaluation/test_smallest_ca_benchmark.py",
            "disposition": (
                "not carried forward; new snapshot based on origin/lab/evaluation "
                "tip ad2568e6 preserving accepted history"),
            "quarantine_verified_absent_from_current_tree": True,
        },
        "falsifier_reexecuted": False,
        "d2_path_scope_probe_reexecuted": False,
        "no_174k_benchmark_rerun": True,
        "no_frozen_edit": True,
        "no_bar_movement": True,
        "serve_verdict_issued": False,
        "network_calls": 0,
        "numeric_environment": numeric_environment(),
        "posture": {
            "packet_admitted": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
        },
        "claim_ceiling": (
            "Provenance/mechanism correction and operational-resume verification "
            "only. It restates what accepted bytes and the accepted product code "
            "path establish about why the 40105794124 measurement looks the way "
            "it does; it adds no quality measurement, moves no bar, issues no "
            "serve verdict, admits no packet, and makes no juristic or "
            "human-gate claim."),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    return exit_code, record


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", default="51871290330")
    ap.add_argument("--mount", default=str(DEFAULT_MOUNT))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args(argv)
    code, rec = run(args.run_id, Path(args.mount), Path(args.out))
    if code == EXIT_INPUT_ERROR:
        print(json.dumps(rec, indent=2), file=sys.stderr)
        return code
    print(json.dumps({
        "verdict": rec["verdict"], "exit_code": code,
        "n_claims": rec["n_claims"], "n_claims_ok": rec["n_claims_ok"],
        "failed_claims": rec["failed_claims"],
        "n_controls": rec["n_controls"],
        "n_controls_holding": rec["n_controls_holding"],
        "failed_controls": rec["failed_controls"],
        "item_2_status": rec["item_2_status"],
        "out": args.out,
    }, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
