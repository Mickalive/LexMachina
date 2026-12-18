"""Contract tests for the operational resume of snapshot run 50285781966.

Run 50285987016 resumes the persisted producer snapshot of run 50285781966
(team ref cycle/core/evaluation/50285781966/team, head 364e041d1db127ee3dfb1147a41080e0ca1412c9).
That snapshot was published by the always-run 'Persist team snapshot' step
after a team job that FAILED at step 6 'Run lane cycle' with exit code 76
(LEX_NO_HEALTHY_FREE_TOOL_MODEL; model-health workflow must pass before agent
work is dispatched) BEFORE any agent work began, so 'Validate active MVP
producer state' and 'Enforce lane write scope' were SKIPPED and audit +
integrate never ran: no gate exists and the run can never be promoted.  The
root cause is upstream of the lane (three consecutive LEX Free Model Health
failures on `curl: (22) ... https://opencode.ai/install` 404, exit code 22),
i.e. an environmental/control-plane stop, never an audit verdict.

Every assertion below reads committed bytes or the bytes this run captured;
nothing is asserted from memory or from a narrative.

Two properties make these cases executable BOTH before and after this run's own
additive state pass:

* state assertions are CHAIN assertions (each state pass's ``after`` hash is
  the next pass's ``before`` hash, and the latest ``after`` is the current twin
  hash) rather than point hashes of one frozen state file;
* predecessor assertions are read from this run's FREEZE record, whose own
  bytes are pinned by one hard constant below.  Editing the freeze after
  execution would break that constant, which is exactly the property being
  tested.

Late-written artifacts (this run's audit-ready report and final write-scope
record) are asserted with explicit conditional branches: before they exist the
test asserts the declared pre-state instead of silently passing, and after
they exist it asserts their content.

No pytest import: executable under evaluation/no_pytest_runner.py (pytest
absent in the producer image) and under pytest where available.
"""
from __future__ import annotations

import glob
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

RUN = "50285987016"
RESUMED = "50285781966"
GAP_DECLARER = "50277477502"     # the run that declared the pending refs
SNAPSHOT_HEAD = "364e041d1db127ee3dfb1147a41080e0ca1412c9"

FREEZE = ROOT / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
HYPOTHESIS = ROOT / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"
ITEM2_FREEZE = ROOT / (
    f"evaluation/V68_ITEM2_PRECONDITION_GATE_{RUN}_FREEZE_V1.json")
ITEM2_HYP = ROOT / (
    f"evaluation/V68_ITEM2_PRECONDITION_GATE_{RUN}_HYPOTHESIS_V1.json")

# The one hard pin in this file: the freeze record must keep the exact bytes it
# had when it was committed BEFORE any claim-bearing execution of this run.
FREEZE_SHA256 = (
    "4fe40c8f73638a5fb55ae6e8ffdd8be850b0d0aae966e461e750501ad1c3b5fa")
HYPOTHESIS_SHA256 = (
    "29d8d5f2c598e31d5eb846c88214a6563c5315fa049e538da02ca83760f9fae3")
ITEM2_FREEZE_SHA256 = (
    "115c3b0ad525e4cc65258f53d30743d1586eb4179d3558d28174dac552c0c71f")
ITEM2_INSTRUMENT_SHA256 = (
    "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca")

RUN_DIR = ROOT / f"results/evaluation/operational_resume_{RESUMED}"
ORCH = ROOT / "results/evaluation/orchestration"
STATE = ROOT / "state/evaluation.json"
TWIN = ROOT / "evaluation/state/evaluation.json"
REPORT = ROOT / f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md"

GAP_FILES = [
    ROOT / "results/evaluation/operational_resume_50269852695/"
           f"summary_{GAP_DECLARER}.json",
    ORCH / f"{GAP_DECLARER}_nested_evidence_refs.json",
    ROOT / f"reports/evaluation/OPERATIONAL_RESUME_{GAP_DECLARER}_AUDIT_READY.md",
]

# Sections of the freeze's frozen_inputs that are NOT repo-relative
# path -> sha256 pin maps (external scratch files, live gate state,
# snapshot metadata, or the at-freeze state twins handled by the chain test).
PIN_EXCLUDE = {"snapshot_of_record", "model_health_gate_input",
               "pre_freeze_log_observations_not_committed",
               "state_twins_at_freeze"}


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _j(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def _freeze() -> dict:
    return _j(FREEZE)


def _latest_shim() -> Path | None:
    """The newest contract-test record of this run, if any exists yet."""
    cands = [ORCH / f"{RUN}_pytest_shim.json",
             ORCH / f"{RUN}_pytest_shim_PRE_STATE.json"]
    cands = [c for c in cands if c.exists()]
    if not cands:
        return None
    return max(cands, key=lambda p: p.stat().st_mtime)


def _latest_write_scope() -> Path | None:
    cands = [RUN_DIR / f"write_scope_{RUN}_final.json",
             RUN_DIR / f"write_scope_{RUN}.json"]
    cands = [c for c in cands if c.exists()]
    if not cands:
        return None
    return max(cands, key=lambda p: p.stat().st_mtime)


# --------------------------------------------------------------------------- #
# freeze-first integrity
# --------------------------------------------------------------------------- #
def test_freeze_record_bytes_unchanged_since_freeze_first_commit():
    """The freeze committed before execution still has exactly those bytes."""
    assert FREEZE.exists(), "freeze record missing"
    got = _sha(FREEZE)
    assert got == FREEZE_SHA256, (
        f"freeze record changed after execution: {got} != {FREEZE_SHA256}")


def test_hypothesis_sha_matches_the_one_recorded_in_the_freeze():
    assert _sha(HYPOTHESIS) == HYPOTHESIS_SHA256, "own hypothesis drifted"
    frz = _freeze()
    want = frz["hypothesis"]["sha256"]
    got = _sha(ROOT / frz["hypothesis"]["path"])
    assert got == want, f"hypothesis drifted: {got} != {want}"


def test_freeze_declares_pre_execution_and_carries_no_verdict():
    frz = _freeze()
    assert frz["frozen_before_claim_bearing_execution"] is True
    assert frz["resumed_snapshot_run_id"] == RESUMED
    assert frz["resumed_snapshot_head"] == SNAPSHOT_HEAD
    assert "verdict" not in frz, "freeze must not carry a pre-made verdict"
    assert frz["hypothesis"]["path"].endswith(
        f"OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json")
    # predictions are allowed (they are falsifiable), outcomes are not
    assert "predicted_outcomes_before_execution" in frz


def test_item2_freeze_pair_is_intact_and_pins_the_accepted_instrument():
    assert _sha(ITEM2_FREEZE) == ITEM2_FREEZE_SHA256, "item2 freeze drifted"
    assert _sha(ITEM2_HYP) == (
        "7dced2869f9b613c44bb9282940dec1e43376614f1abbfbcef9ca222bdbe6137")
    fz = _j(ITEM2_FREEZE)
    assert fz["frozen_before_claim_bearing_execution"] is True
    assert fz["instrument"]["sha256"] == ITEM2_INSTRUMENT_SHA256
    inst = ROOT / fz["instrument"]["path"]
    assert _sha(inst) == ITEM2_INSTRUMENT_SHA256, "accepted gate instrument edited"


# --------------------------------------------------------------------------- #
# every frozen input pin rehashes exactly (predecessor bytes untouched)
# --------------------------------------------------------------------------- #
def test_all_frozen_input_pins_rehash_exactly():
    frz = _freeze()
    checked = 0
    for section, spec in frz["frozen_inputs"].items():
        if section in PIN_EXCLUDE:
            continue
        if section == "hypothesis":
            continue
        assert isinstance(spec, dict), section
        for rel, want in spec.items():
            if not (isinstance(want, str)
                    and re.fullmatch(r"[0-9a-f]{64}", want)
                    and "/" in rel):
                continue
            p = ROOT / rel
            assert p.exists(), f"frozen input vanished: {rel}"
            assert _sha(p) == want, f"frozen input mutated: {rel}"
            checked += 1
    assert checked >= 20, checked


def test_predecessor_test_files_were_not_edited_to_make_cases_pass():
    frz = _freeze()
    spec = frz["frozen_inputs"]["predecessor_test_files_never_edited"]
    assert len(spec) == 2
    for rel, want in spec.items():
        p = ROOT / rel
        assert p.exists(), rel
        assert _sha(p) == want, f"edited to pass: {rel}"


def test_predecessor_shim_record_with_negative_result_is_preserved():
    """The last predecessor contract-test record stays byte-exact (SHIM_FAIL)."""
    frz = _freeze()
    rel = "results/evaluation/orchestration/50277477502_pytest_shim.json"
    want = frz["frozen_inputs"]["predecessor_claim_bearing_artifacts"][rel]
    p = ROOT / rel
    assert _sha(p) == want, "predecessor shim record mutated"
    rec = _j(p)
    assert rec["verdict"] == "SHIM_FAIL"
    assert rec["n_passed"] == 43 and rec["n_failed"] == 2
    # both failures are the successor-invalid state-pin class, preserved
    failing = [r for r in rec["results"] if r.get("n_failed")]
    assert len(failing) == 2
    for r in failing:
        bad = [c for c in r["cases"] if c["status"] == "FAIL"]
        assert len(bad) == 1, r["test_file"]
        assert "state_sha256_after" in bad[0].get("traceback", "") or \
            "state" in bad[0].get("test", ""), bad[0]


# --------------------------------------------------------------------------- #
# capture: credential-clean, full log never committed
# --------------------------------------------------------------------------- #
def test_capture_is_credential_clean_and_full_log_not_committed():
    cap = ORCH / f"{RUN}_github_api"
    man = _j(cap / "MANIFEST.json")
    assert man["credential_used_in_process_only"] is True
    assert man["credential_written_to_any_file"] is False
    assert man["full_team_log_committed"] is False
    assert man["network_scope"].startswith("read-only GitHub REST")
    names = [p.name for p in cap.iterdir()]
    assert not any(n.endswith(".log") for n in names), names
    sig = _j(cap / f"team_job_155103363754_signature_extract.json")
    assert sig["credential_clean"] is True
    entry = man["files"][f"team_job_155103363754_signature_extract.json"]
    assert entry["derived_from_full_log"]["committed"] is False
    assert entry["derived_from_full_log"]["sha256"] == (
        "6749ce1dcd8d466a107ff8cabcabb1c372af66e2a47d31188e4826b13e9d8083")
    # re-fetched live bytes are byte-identical to the pre-freeze observation
    assert sig["live_fetch_matches_pre_freeze_sha256"] is True
    # every capture file was fetched with a 2xx status
    for name, meta in man["files"].items():
        assert meta["http_status"] in (200, 201), (name, meta["http_status"])


# --------------------------------------------------------------------------- #
# orchestration diagnosis: rc 76 model-health gate, not a verdict
# --------------------------------------------------------------------------- #
def test_diagnosis_root_cause_is_rc76_model_health_gate():
    d = _j(RUN_DIR / f"diagnosis_{RESUMED}.json")
    f = d["failure_under_diagnosis"]
    assert f["run_id"] == RESUMED
    assert f["run_conclusion"] == "failure"
    assert f["team_job"]["id"] == 155103363754
    assert f["team_job"]["conclusion"] == "failure"
    assert f["failing_step"] == "Run lane cycle"
    assert f["failing_step_number"] == 6
    assert f["failing_step_conclusion"] == "failure"
    assert f["failing_exit_code"] == 76
    assert "LEX_NO_HEALTHY_FREE_TOOL_MODEL" in f["failing_signature"]
    assert f["failing_at_utc"].startswith("2026-12-18T11:29:04")
    assert f["team_skipped_steps"] == ["Validate active MVP producer state",
                                       "Enforce lane write scope"]
    assert f["persist_step_conclusion"] == "success"
    assert f["audit_job"]["conclusion"] == "skipped"
    assert f["integrate_job"]["conclusion"] == "skipped"
    assert f["gate_file_exists"] is False
    assert f["accept_commit_exists"] is False
    assert f["zero_delta_over_dispatch_base"] is True
    assert "not an audit verdict" in f["not_a_verdict"]


def test_diagnosis_health_failure_chain_is_the_404_installer():
    d = _j(RUN_DIR / f"diagnosis_{RESUMED}.json")
    rc = d["root_cause"]
    assert rc["class"].startswith("LEX_NO_HEALTHY_FREE_TOOL_MODEL")
    assert rc["gate_source"].endswith(
        "reads /tmp/lex_control/state/model_health.json and exits 76 unless "
        "healthy == true and resolved_model is non-empty")
    runs = rc["health_runs"]
    assert len(runs) == 3, runs
    for r in runs:
        assert r["conclusion"] == "failure", r
        assert "404" in r["failure_signature"], r
        assert "opencode.ai/install" in r["failure_signature"], r
    assert rc["predecessor_run_50285568285"]["exit_code"] == 22
    assert rc["predecessor_run_50285568285"]["failing_step"] == (
        "Install Ox/OpenCode")
    assert rc["recovery"]["health_run_id"] == 50285964915
    assert rc["recovery"]["conclusion"] == "success"
    assert rc["this_run_passed_the_gate"] is True
    assert rc["requirement_class"].startswith(
        "factory-wide requirement 20")
    assert rc["health_state_at_diagnosis"]["healthy"] is True


def test_diagnosis_carried_gaps_are_exactly_the_declared_pending_refs():
    d = _j(RUN_DIR / f"diagnosis_{RESUMED}.json")
    gaps = d["carried_gaps"]["pending_self_write"]
    paths = sorted(g["ref"] for g in gaps)
    assert paths == sorted([
        "results/evaluation/orchestration/50277477502_pytest_shim.json",
        "results/evaluation/operational_resume_50269852695/"
        "summary_50277477502.json",
        "results/evaluation/orchestration/50277477502_nested_evidence_refs.json",
        "reports/evaluation/OPERATIONAL_RESUME_50277477502_AUDIT_READY.md",
    ]), paths
    shim = [g for g in gaps if g["ref"].endswith("_pytest_shim.json")][0]
    assert shim["exists_at_diagnosis"] is True
    missing = [g for g in gaps if not g["exists_at_diagnosis"]]
    assert len(missing) == 3, missing


def test_capture_manifest_and_log_signature_are_the_binding_evidence():
    d = _j(RUN_DIR / f"diagnosis_{RESUMED}.json")
    sig = d["log_signature"]
    assert sig["health_error_last"]["line_no"] == (
        sig["agent_card_ok_last"]["line_no"] + 1)
    assert "LEX_NO_HEALTHY_FREE_TOOL_MODEL" in sig["health_error_last"]["text"]
    assert "exit code 76" in sig["exit_76_last"]["text"]
    assert sig["nothing_to_commit_last"] is not None
    assert "50285781966/team" in sig["snapshot_push_last"]["text"]
    assert sig["health_error_count"] == 1
    man = _j(ORCH / f"{RUN}_github_api" / "MANIFEST.json")
    assert d["capture_manifest_sha256"] == _sha(
        ORCH / f"{RUN}_github_api" / "MANIFEST.json")
    assert man["files"][f"run_{RESUMED}.json"]["sha256"] == (
        "f8fd6f86e8baa0c95aaeb6fd4bd866bf8cfe6934c675f8f227f5a4c0401780ca")
    assert man["files"][f"jobs_{RESUMED}.json"]["sha256"] == (
        "d52dfd34ed7e517fddec927b2a3a5c249921aaddead43d55aacbc87a9f57359a")


# --------------------------------------------------------------------------- #
# snapshot verification against the freeze
# --------------------------------------------------------------------------- #
def test_snapshot_verification_is_audit_ready_with_all_pins():
    rec = _j(RUN_DIR / f"verification_{RUN}.json")
    assert rec["verdict"] == "SNAPSHOT_50285781966_VERIFIED_AUDIT_READY"
    assert rec["n_pins_ok"] == rec["n_pins"]
    assert rec["n_pins"] >= 20
    assert rec["snapshot_head"] == SNAPSHOT_HEAD
    assert rec["snapshot_head_is_ancestor_of_current_head"] is True
    assert rec["snapshot_head_matches_origin_team_ref"] is True
    assert rec["state_twins_byte_identical"] is True
    assert rec["state_twins_match_freeze_pins"] is True
    assert rec["evidence_refs"]["duplicates"] == 0
    assert rec["evidence_refs"]["n_unresolved"] == 0
    assert rec["accepted_run_id_changed"] is False
    assert rec["serve_verdict_issued"] is False
    assert rec["bars_moved"] == [] and rec["frozen_edits"] == []
    assert rec["freeze_record_sha256"] == FREEZE_SHA256
    # the item-(2) recheck and the gap closure are reported side by side
    assert rec["item_2_recheck"]["verdict"] == "NOT_YET_DISCRIMINATING"
    assert rec["gap_closure"]["n_written"] == 3


# --------------------------------------------------------------------------- #
# gap closure: the three declared pending artifacts, authored with disclosure
# --------------------------------------------------------------------------- #
def test_gap_closure_artifacts_exist_and_disclose_authoring_run():
    for p in GAP_FILES:
        assert p.exists(), f"declared pending artifact still missing: {p}"
        txt = p.read_text(encoding="utf-8")
        assert "50285987016" in txt, f"no authoring-run disclosure: {p}"
        assert "50277477502" in txt, f"no declaring-run disclosure: {p}"
        assert "AUTHORED BY RUN 50285987016" in txt, p
    # the gap-fill summary reconstructs the declaring run's committed record
    s = _j(GAP_FILES[0])
    assert s["declared_by_run"] == GAP_DECLARER
    assert s["authored_by_run"] == RUN
    assert s["gap_class"] == "DECLARED_PENDING_SELF_WRITE_NEVER_WRITTEN"
    # the gap-fill nested record is a real requirement-38 walk, not a stub
    n = _j(GAP_FILES[1])
    assert n["declared_by_run"] == GAP_DECLARER
    assert n["authored_by_run"] == RUN
    assert n["verdict"] in ("ALL_RESOLVE", "UNRESOLVED_REFS_PRESENT")
    assert n["nested"]["n_refs_checked"] > 100


def test_gap_closure_never_mutated_a_predecessor_claim_file():
    """The three gap files were MISSING at freeze time, so writing them cannot
    have overwritten predecessor bytes; every pinned predecessor file still
    rehashes exactly (covered above) and the freeze pins prove the pre-state."""
    frz = _freeze()
    # the declaring run's own committed records are pinned and unchanged
    spec = frz["frozen_inputs"]["predecessor_claim_bearing_artifacts"]
    assert len(spec) >= 5
    for rel, want in spec.items():
        assert _sha(ROOT / rel) == want, rel
    # and none of the three gap paths appears among the pinned (pre-existing)
    # predecessor claim artifacts
    for p in GAP_FILES:
        rel = str(p.relative_to(ROOT))
        assert rel not in spec, f"gap path was a pre-existing pinned file: {rel}"


# --------------------------------------------------------------------------- #
# the two skipped workflow validations, reproduced offline
# --------------------------------------------------------------------------- #
def test_skipped_workflow_validations_reproduced_pass():
    sv = _j(RUN_DIR / f"state_validation_{RUN}.json")
    assert sv["step"] == "Validate active MVP producer state"
    assert sv["verdict"] == "PASS"
    assert sv["observed"]["direction_version"] == 68
    assert sv["observed"]["cycle_status"] != "INITIALIZED"
    assert sv["checks"]["file_non_empty"] is True
    assert any("test -s" in p for p in sv["predicate_as_written"])
    assert any("jq -e" in p for p in sv["predicate_as_written"])
    ws = _j(_latest_write_scope())
    assert ws["step"] == "Enforce lane write scope"
    assert ws["verdict"] == "PASS"
    assert ws["out_of_scope_paths"] == []
    allowed = ("evaluation/", "tests/evaluation/", "results/evaluation/",
               "reports/evaluation/", "data/evaluation/")
    for p in ws["observed_paths"]:
        assert p == "" or p == "state/evaluation.json" or \
            p.startswith(allowed), p


# --------------------------------------------------------------------------- #
# state: additive, chain-linked, duplicate-free, resolving
# --------------------------------------------------------------------------- #
def test_state_twins_are_byte_identical():
    assert STATE.exists() and TWIN.exists()
    assert _sha(STATE) == _sha(TWIN), "state twins diverged"


def test_state_pass_chain_is_additive_and_links():
    """Pre-state: the state still equals the freeze-time twin pins.
    Post-state: every pass's after-hash is the next pass's before-hash and the
    latest after-hash is the current twin hash."""
    cur = RUN_DIR / f"state_update_{RUN}.json"
    if not cur.exists():
        frz = _freeze()
        want = frz["frozen_inputs"]["state_twins_at_freeze"]
        for rel, sha in want.items():
            if isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha):
                assert _sha(ROOT / rel) == sha, rel
        return
    rec = _j(cur)
    assert rec["additive_only"] is True
    assert rec["no_key_removed"] is True
    assert rec["no_ref_removed"] is True
    assert rec["twins_byte_identical_after"] is True
    assert rec["state_sha256_after"] == _sha(STATE), \
        "latest state pass does not describe the current state file"
    assert rec["stamp_key_added"] == f"operational_resume_{RESUMED}"
    # chain link to the previous pass of this run if a PASS1 record exists
    prev = sorted(RUN_DIR.glob(f"state_update_{RUN}_PASS*.json"))
    for f in prev:
        p = _j(f)
        assert p["state_sha256_after"] == rec["state_sha256_before"], f.name
    # and the predecessor's last pass chains into this run's before-hash
    pred = ROOT / (f"results/evaluation/operational_resume_50269852695/"
                   f"state_update_{GAP_DECLARER}.json")
    if pred.exists():
        p = _j(pred)
        assert p["state_sha256_after"] == rec["state_sha256_before"], \
            "state chain broken between 50277477502 and 50285987016"


def test_latest_state_pass_keeps_accepted_state_and_posture():
    cur = RUN_DIR / f"state_update_{RUN}.json"
    if not cur.exists():
        return
    rec = _j(cur)
    assert rec["accepted_run_id_unchanged"] == 40258497460
    assert rec["cycle_status"] == "COMPLETE"
    assert rec["continue_recommended"] is False
    assert rec["posture_flags_after"]["human_gate_ready"] is False
    assert rec["posture_flags_after"]["machine_gate_ready"] is False
    assert rec["posture_flags_after"]["packet_admitted"] is False
    assert rec["posture_flags_after"]["ready_for_owner_session"] is False
    assert rec["posture_flags_after"]["owner_decision_required"] is False
    assert rec["evidence_refs_duplicates_after"] == []
    assert rec["serve_verdict_issued"] is False
    assert rec["frozen_edits"] == [] and rec["bars_moved"] == []


def test_evidence_refs_are_duplicate_free_and_resolve_on_disk():
    state = _j(STATE)
    refs = state["evidence_refs"]
    assert len(refs) == len(set(refs)), "duplicate evidence_refs"
    missing = [r for r in refs if not (ROOT / r).exists()]
    assert missing == [], missing[:10]
    assert len(refs) >= 1125


def test_no_state_key_was_removed_by_this_run():
    state = _j(STATE)
    for k in ("accepted_run_id", "cycle_status", "continue_recommended",
              "direction_version", "evidence_refs",
              "operational_resume_50262386568",
              "operational_resume_50269852695",
              "evidence_index_corrections_40187594111"):
        assert k in state, f"state key lost: {k}"
    assert state["direction_version"] == 68
    assert state["cycle_status"] != "INITIALIZED"
    assert state["accepted_run_id"] == 40258497460
    # this run's own stamp is present after the state pass, absent before it
    own = state.get(f"operational_resume_{RESUMED}")
    cur = RUN_DIR / f"state_update_{RUN}.json"
    if cur.exists():
        assert own is not None, "own state stamp missing after the state pass"
        assert own["executed_by_run"] == RUN
    else:
        assert own is None


# --------------------------------------------------------------------------- #
# v68 ordered work: item (1) preserved, item (2) re-decided, item (3) intact
# --------------------------------------------------------------------------- #
def test_v68_item1_preserved_item2_record_untouched_item3_intact():
    frz = _freeze()
    item1 = frz["frozen_inputs"]["v68_item1_preserved_not_re_run"]
    for rel, want in item1.items():
        assert _sha(ROOT / rel) == want, rel
    item2 = frz["frozen_inputs"]["v68_item2_accepted_instrument_and_record"]
    record_rel = "results/evaluation/v68_item2_precondition_gate/50239776208.json"
    assert _sha(ROOT / record_rel) == item2[record_rel]
    assert _j(ROOT / record_rel)["verdict"] == "NOT_YET_DISCRIMINATING"
    state = _j(STATE)
    stamps = [state.get(f"operational_resume_{RESUMED}"),
              state.get("operational_resume_50269852695"),
              state.get("operational_resume_50262386568")]
    assert any(s and str(s.get("v68_item_2", "")).startswith(
        "NOT_YET_DISCRIMINATING") for s in stamps), \
        "no state stamp carries the held v68 item-2 verdict"
    assert any(s and str(s.get("v68_item_1", "")).startswith(
        "REPORT-ONLY") for s in stamps), \
        "no state stamp carries the preserved v68 item-1 pointer"
    assert any(s and "standing falsification record" in str(
        s.get("v68_item_3", "")) for s in stamps)


def test_item2_recheck_record_matches_predictions_and_instrument_pins():
    rec = _j(ROOT / "results/evaluation/v68_item2_precondition_gate/"
                    f"{RUN}_recheck.json")
    assert rec["run_id"] == RUN
    assert rec["verdict"] == "NOT_YET_DISCRIMINATING"
    assert rec["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
    assert rec["preconditions"]["P2_full_flagship_family_regenerated"] is False
    assert rec["preconditions"]["P3_packet_of_record_non_vacuous"] is False
    assert rec["falsifier_reexecuted"] is False
    assert rec["universal_174k_benchmark_rerun"] is False
    assert rec["network_calls"] == 0
    assert rec["serve_verdict_issued"] is False
    assert rec["instrument"]["sha256"] == ITEM2_INSTRUMENT_SHA256
    assert rec["hypothesis"]["sha256"] == (
        "7dced2869f9b613c44bb9282940dec1e43376614f1abbfbcef9ca222bdbe6137")
    assert rec["pins_before"]["checks"] == rec["pins_after"]["checks"]
    assert rec["pins_before"]["all_match"] is True
    assert rec["failed_controls"] == []
    assert rec["accepted_record_of_record"]["sha256"] == (
        "0866f456c8041a76f30582048797417f8a2767e4b8f6a150f2179dfe97b52ca2")


# --------------------------------------------------------------------------- #
# contract tests: own file passes, predecessors unedited, failures classified
# --------------------------------------------------------------------------- #
def test_contract_test_shim_own_file_passes_and_predecessors_unedited():
    shim_p = _latest_shim()
    if shim_p is None:
        # pre-execution state: the freeze declares the planned record paths
        frz = _freeze()
        assert "pytest_shim" in json.dumps(frz["predicted_outcomes_before_execution"])
        return
    rec = _j(shim_p)
    own = [r for r in rec["results"]
           if r["test_file"] == f"tests/evaluation/test_operational_resume_{RUN}.py"]
    assert len(own) == 1, "own test file not executed"
    assert own[0]["status"] == "PASS", own[0]
    assert own[0]["n_failed"] == 0
    assert own[0]["test_file_sha256"] == _sha(
        ROOT / f"tests/evaluation/test_operational_resume_{RUN}.py")
    # predecessor test files keep their frozen bytes inside the record itself
    frz = _freeze()
    spec = frz["frozen_inputs"]["predecessor_test_files_never_edited"]
    for rel, want in spec.items():
        entry = [r for r in rec["results"] if r["test_file"] == rel]
        assert len(entry) == 1, rel
        assert entry[0]["test_file_sha256"] == want, f"edited to pass: {rel}"
    # every failure is the successor-invalid state-pin class, never edited away
    for r in rec["results"]:
        for c in r.get("cases", []):
            if c["status"] != "FAIL":
                continue
            assert c["test"] in (
                "test_state_update_chain_is_additive_and_successor_valid",
                "test_state_pass_chain_is_additive_and_successor_valid",
                "test_state_update_chain_is_additive_and_successor_valid",
            ) or "state" in c["test"], (
                f"unexpected failure class {c['test']} in {r['test_file']}")
    # a measured deviation is published: the PRE-state predecessor split is
    # recorded in the record, not edited to match any prediction
    assert rec["what_this_is_not"].startswith("NOT pytest")


def test_reused_multilingual_and_provenance_tests_were_executed():
    shim_p = _latest_shim()
    if shim_p is None:
        return
    rec = _j(shim_p)
    frz = _freeze()
    spec = frz["frozen_inputs"]["reused_tests_executed_not_modified"]
    assert len(spec) == 2
    for rel, want in spec.items():
        entry = [r for r in rec["results"] if r["test_file"] == rel]
        assert len(entry) == 1, f"reused test not executed: {rel}"
        assert entry[0]["test_file_sha256"] == want, rel
        assert entry[0]["status"] in ("PASS", "FAIL"), entry[0]["status"]
        # measured as-is: whatever the verdict, it is recorded, not suppressed
        assert entry[0]["n_passed"] + entry[0]["n_failed"] + \
            entry[0]["n_skipped"] + entry[0]["n_unsupported"] >= 1


def test_write_scope_record_is_clean():
    ws_p = _latest_write_scope()
    assert ws_p is not None, "no write-scope reproduction record"
    ws = _j(ws_p)
    assert ws["verdict"] == "PASS"
    assert ws["out_of_scope_paths"] == []


def test_this_runs_outputs_stay_inside_the_lane_write_scope():
    allowed = ("evaluation/", "tests/evaluation/", "results/evaluation/",
               "reports/evaluation/", "data/evaluation/")
    out = []
    for pat in (f"evaluation/OPERATIONAL_RESUME_{RUN}_*.json",
                f"evaluation/operational_resume_{RUN}.py",
                f"evaluation/V68_ITEM2_PRECONDITION_GATE_{RUN}_*.json",
                f"tests/evaluation/test_operational_resume_{RUN}.py",
                f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md",
                f"results/evaluation/orchestration/{RUN}_*",
                f"results/evaluation/operational_resume_{RESUMED}/*_{RUN}.json",
                f"results/evaluation/v68_item2_precondition_gate/"
                f"{RUN}_recheck.json"):
        out += glob.glob(str(ROOT / pat))
    assert out, "this run produced no outputs"
    for rel in out:
        rel = str(Path(rel).relative_to(ROOT))
        assert rel.startswith(allowed) or rel == "state/evaluation.json", rel


def test_report_exists_and_discloses_authoring_run():
    if not REPORT.exists():
        # before the report is written (earlier phases of this same cycle):
        # assert the declared pre-state instead of silently passing
        frz = _freeze()
        assert frz["predicted_outcomes_before_execution"]
        summary = RUN_DIR / f"summary_{RUN}.json"
        assert not summary.exists(), \
            "summary exists but report does not - inconsistent late-write order"
        return
    txt = REPORT.read_text(encoding="utf-8")
    assert "AUTHORED BY RUN 50285987016" in txt
    assert RESUMED in txt and RUN in txt
    assert "SNAPSHOT_50285781966_VERIFIED_AUDIT_READY" in txt
    assert "NOT_YET_DISCRIMINATING" in txt
    assert "LEX_NO_HEALTHY_FREE_TOOL_MODEL" in txt
    assert "no serve verdict" in txt.lower() or \
        "Serve verdict" in txt or "serve verdict" in txt
    s = _j(RUN_DIR / f"summary_{RUN}.json")
    assert s["summary_verdict"] == "SNAPSHOT_50285781966_VERIFIED_AUDIT_READY"
    assert s["authored_by_run"] == RUN


def test_posture_flags_and_accepted_pointer_untouched():
    state = _j(STATE)
    assert state["accepted_run_id"] == 40258497460
    assert state["continue_recommended"] is False
    for k in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
              "ready_for_owner_session", "owner_decision_required"):
        assert state.get(k) is False, k
    own = state.get(f"operational_resume_{RESUMED}")
    if own is not None:
        assert own["accepted_run_id_changed"] is False
        assert own["posture_flags_false"] is True
