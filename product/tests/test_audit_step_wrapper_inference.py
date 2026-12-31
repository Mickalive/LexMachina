"""Wrapper-contract inference in ``product/audit_step_diagnosis.py``.

Why this exists
---------------
Operational resume run 52885395937 inherits the standing instruction
"diagnose the orchestration/validation failure" for run 52883760866.  The job
logs for that run's ``Independent audit`` step are HTTP 403, so the *cause* is
unobservable -- but the wrapper that launched the agent is a file in this
repository, ``.github/scripts/run-ox-with-retry.sh``, and reading it (never
editing ``.github/**``) turns "we know nothing" into two checkable facts:

* a sleep-based transient retry costs ``RETRY_DELAY`` (90 s), so a 17.0 s
  failed step provably never took one; and
* the wrapper tests an auth signature (exit 76) and a transient signature
  (exit 75) before exiting with the agent's own rc, so exit 1 means the final
  attempt's log matched neither class.

Contract this file pins
-----------------------
* the inference is ADDITIVE: ``mechanism.status`` stays ``UNOBSERVED`` and
  the original ``claim`` sentence is byte-identical, because no provider,
  auth, token or model cause may be published from a 403 log;
* every exit-code meaning is asserted only when its defining literal is
  present in the wrapper source that was read;
* the wrapper source is pinned by sha256 recomputed in the test, never by a
  hard-coded digest that would go stale on the next control-plane commit.
"""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product import audit_step_diagnosis as asd          # noqa: E402

RAW = ROOT / "results" / "product" / "orchestration" / (
    "CYCLE_52883760866_team_step_raw.json")
DIAG = ROOT / "results" / "product" / "orchestration" / (
    "CYCLE_52883760866_audit_step_diagnosis.json")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _wrapper_source() -> str | None:
    """The bytes the instrument claims to read: origin/main, then worktree."""
    try:
        proc = subprocess.run(
            ["git", "show", f"origin/main:{asd.WRAPPER_PATH}"],
            cwd=str(ROOT), capture_output=True, text=True, timeout=30,
        )
        if proc.returncode == 0 and proc.stdout:
            return proc.stdout
    except Exception:                                    # noqa: BLE001
        pass
    candidate = ROOT / asd.WRAPPER_PATH
    return candidate.read_text(encoding="utf-8") if candidate.is_file() else None


# ---------------------------------------------------------------------------
# 1. The contract is read, not assumed
# ---------------------------------------------------------------------------

def test_wrapper_contract_is_read_from_a_pinned_source() -> None:
    contract = asd.wrapper_contract(ROOT)
    assert contract["status"] == "OK"
    assert contract["path"] == asd.WRAPPER_PATH
    assert contract["read_from"].endswith(asd.WRAPPER_PATH)

    source = _wrapper_source()
    assert source is not None, "wrapper source must be readable one way or another"
    # Recompute, never trust a stored digest.
    assert contract["sha256"] == hashlib.sha256(source.encode("utf-8")).hexdigest()
    assert contract["retry_delay_seconds"] and contract["retry_delay_seconds"] > 0
    assert contract["max_attempts"] and contract["max_attempts"] > 1

    # An exit-code meaning may only be published when its literal is really
    # in the source that was read.
    for code, entry in contract["exit_code_markers"].items():
        if entry["verified_in_source"]:
            spec = asd.EXIT_CODE_MARKERS[int(code)]
            assert spec["marker"] in source, code


def test_wrapper_contract_degrades_instead_of_guessing(tmp_path: Path) -> None:
    """A tree with no git history and no wrapper file yields UNAVAILABLE."""
    empty = tmp_path / "empty"
    empty.mkdir()
    contract = asd.wrapper_contract(empty)
    assert contract["status"] == "WRAPPER_UNAVAILABLE"
    inf = asd.wrapper_inference(contract, 17.0, 1)
    assert inf["failure_signature"] == "UNKNOWN"
    assert inf["inference"] is True
    assert "no inference is made" in inf["basis"]


# ---------------------------------------------------------------------------
# 2. Unit behaviour of the inference (no network, no git)
# ---------------------------------------------------------------------------

def _contract(**over) -> dict:
    base = {
        "status": "OK",
        "path": asd.WRAPPER_PATH,
        "read_from": f"origin/main:{asd.WRAPPER_PATH}",
        "sha256": "0" * 64,
        "retry_delay_seconds": 90,
        "max_attempts": 8,
        "non_transient_exit_branch_literal":
            "OpenCode failed without transient/auth signature",
        "auth_branch_present": True,
        "network_branch_present": True,
        "restore_overlay_ends_with_assignment": True,
        "exit_code_markers": {
            str(code): {"meaning": spec["meaning"], "verified_in_source": True}
            for code, spec in asd.EXIT_CODE_MARKERS.items()
        },
    }
    base.update(over)
    return base


def test_exit_1_short_step_is_a_final_attempt_without_signature() -> None:
    inf = asd.wrapper_inference(_contract(), 17.0, 1)
    assert inf["failure_signature"] == "FINAL_ATTEMPT_NO_AUTH_NO_TRANSIENT_SIGNATURE"
    assert inf["transient_retry_within_step"] == (
        "IMPOSSIBLE_STEP_SHORTER_THAN_RETRY_DELAY")
    assert inf["attempt_count"] == "NOT_OBSERVABLE_FROM_PUBLIC_DATA"
    # The cause stays unobserved and the 403 is named in the basis.
    assert "UNOBSERVED" in inf["basis"] and "403" in inf["basis"]


def test_a_step_longer_than_the_retry_delay_cannot_rule_out_a_retry() -> None:
    inf = asd.wrapper_inference(_contract(), 500.0, 1)
    assert inf["transient_retry_within_step"] == (
        "POSSIBLE_STEP_NOT_SHORTER_THAN_RETRY_DELAY")
    # The signature statement still holds for the FINAL attempt only.
    assert inf["failure_signature"] == "FINAL_ATTEMPT_NO_AUTH_NO_TRANSIENT_SIGNATURE"


def test_wrapper_defined_exit_codes_map_to_their_own_meaning() -> None:
    for code in (67, 75, 76, 77, 78):
        inf = asd.wrapper_inference(_contract(), 17.0, code)
        assert inf["failure_signature"] == f"WRAPPER_DEFINED_EXIT_{code}"
        assert inf["exit_code_meaning_verified_in_source"] is True


def test_exit_1_without_the_branch_literal_claims_nothing() -> None:
    # A wrapper revision that dropped the branch must not be described with
    # the old wording: the signature degrades to UNKNOWN.
    contract = _contract(non_transient_exit_branch_literal=None)
    inf = asd.wrapper_inference(contract, 17.0, 1)
    assert inf["failure_signature"] == "UNKNOWN"
    assert "no signature is claimed" in inf["basis"]


def test_unverified_exit_code_meaning_is_not_asserted() -> None:
    markers = {str(c): {"meaning": s["meaning"], "verified_in_source": False}
               for c, s in asd.EXIT_CODE_MARKERS.items()}
    inf = asd.wrapper_inference(_contract(exit_code_markers=markers), 17.0, 76)
    assert inf["exit_code_meaning_verified_in_source"] is False
    assert inf["failure_signature"] == "UNKNOWN"


# ---------------------------------------------------------------------------
# 3. Integration: the committed snapshot for run 52883760866
# ---------------------------------------------------------------------------

def test_the_committed_diagnosis_carries_the_inference_without_upgrading_it() -> None:
    raw = _load(RAW)
    art = _load(DIAG)
    fresh = asd.classify(raw, wrapper_inference_enabled=True)

    # Additive only: the historical fields are byte-identical.
    assert fresh["classification"] == art["classification"]
    assert fresh["team"] == art["team"]
    assert fresh["audit"] == art["audit"]
    assert fresh["integrate"] == art["integrate"]
    assert fresh["mechanism"]["status"] == "UNOBSERVED"
    assert fresh["mechanism"]["claim"] == art["mechanism"]["claim"]
    assert "no provider, auth, timeout or token mechanism is claimed" in (
        fresh["mechanism"]["claim"])

    inf = fresh["mechanism"]["wrapper_inference"]
    assert inf["inference"] is True
    assert inf["failure_signature"] == (
        "FINAL_ATTEMPT_NO_AUTH_NO_TRANSIENT_SIGNATURE")
    assert inf["transient_retry_within_step"] == (
        "IMPOSSIBLE_STEP_SHORTER_THAN_RETRY_DELAY")
    # 17.0 s is arithmetic on the committed step timestamps, not a default.
    assert inf["step_seconds"] == 17.0
    assert inf["step_seconds"] < inf["retry_delay_seconds"]
    assert art["mechanism"]["wrapper_inference"] == inf

    # The wrapper actually read for this artifact is re-readable and hashes
    # the same; if origin/main's wrapper changes, this test says so instead of
    # silently re-deriving a different contract.
    source = _wrapper_source()
    assert source is not None
    assert inf["wrapper_contract"]["sha256"] == hashlib.sha256(
        source.encode("utf-8")).hexdigest()


def test_quantum_snapshots_keep_their_observed_mechanism() -> None:
    """A 78 annotation must stay OBSERVED_QUANTUM_EXPIRED, not UNOBSERVED."""
    raw = copy.deepcopy(_load(RAW))
    audit_id = next(j["id"] for j in raw["jobs"] if j["name"] == "audit")
    raw["annotations"] = {
        str(audit_id): [
            {"annotation_level": "failure",
             "message": "Process completed with exit code 78."},
            {"annotation_level": "failure",
             "message": "LEX_WORK_QUANTUM_EXPIRED seconds=2700"},
        ],
    }
    rec = asd.classify(raw, wrapper_inference_enabled=True)
    assert rec["mechanism"]["status"] == "OBSERVED_QUANTUM_EXPIRED"
    inf = rec["mechanism"]["wrapper_inference"]
    assert inf["failure_signature"] == "WRAPPER_DEFINED_EXIT_78"
    assert inf["exit_code_meaning_verified_in_source"] is True


def test_default_calls_stay_byte_compatible_with_preexisting_artifacts() -> None:
    """Opt-in, not always-on: without the flag nothing is added.

    This is what keeps every historical cycle test's whole-record comparison
    (`fresh == committed artifact`) reproducible after the instrument gained
    the wrapper block.
    """
    raw = _load(RAW)
    art = _load(DIAG)
    default_rec = asd.classify(raw)
    assert "wrapper_inference" not in default_rec["mechanism"]
    expected = {k: v for k, v in art["mechanism"].items()
                if k != "wrapper_inference"}
    assert default_rec["mechanism"] == expected
    assert default_rec["classification"] == art["classification"]
    assert default_rec["team"] == art["team"]
    assert default_rec["audit"] == art["audit"]
    assert default_rec["integrate"] == art["integrate"]


def test_the_instrument_never_writes_the_auditor_namespace() -> None:
    """Only the independent auditor may create ``results/audit/product/**``."""
    audit_ns = ROOT / "results" / "audit" / "product"
    forbidden = (sorted(audit_ns.glob("CYCLE_52883760866*"))
                 if audit_ns.is_dir() else [])
    assert forbidden == [], forbidden
    for path in (RAW, DIAG):
        assert path.is_file(), path
        assert "results/audit" not in str(path.relative_to(ROOT))
