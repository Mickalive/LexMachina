#!/usr/bin/env python3
"""Freeze-pin materialiser and verifier for claim-bearing evaluation runs.

WHY THIS EXISTS (v68 evaluation lane, run 48946331053)
-------------------------------------------------------
Ordered work item (1) of the v68 evaluation question is a REPORT-ONLY
correction of record whose instrument
``evaluation/bypass_clause_correction.py`` is governed by the already-frozen
``BYPASS_CLAUSE_CORRECTION_40105794124_{HYPOTHESIS,FREEZE}_V1.json``.  That
freeze pins the *inputs* the claim checks read:

    expected_mount_pins_before_execution["mount:/tmp/lex_accepted/product @ head"]
        = 8b5b08dddeda482961ecfd432a5b5b40675b92ab

Two prior executions (40113448025, 40144816305) ran against the
workflow-provided accepted mount, which had ADVANCED past that pin, and both
returned CORRECTION_NOT_CONFIRMED with the same two claim checks failing
(CC6 file:line/blob inventory, CC7 ``git show 51d306c`` provenance).  Those
failures are input-pin drift plus an unresolvable git object, not a refutation
of the correction's substance - but they were never separated from substance,
so the correction of record was never confirmed.

This module makes that separation executable:

1. verify EVERY pin the freeze declares (hypothesis digest, repo pins, mount
   path pins, mount git-blob pins, head pin, family inventory);
2. materialise the pinned head as a detached git worktree so the claim checks
   read the bytes the freeze actually pinned;
3. write a machine-readable record that says, pin by pin, whether the frozen
   inputs reproduced.

It is an INTEGRITY gate, not a product measurement: it scores no frozen bar,
imports no scoring predicate, executes no benchmark, and edits nothing frozen.
Exit codes: 0 all strict pins reproduce; 3 a strict pin failed (never a
product verdict); 2 input/usage error.

Usage:
  python3 -m evaluation.pin_materialize \
      --run-id 48946331053 \
      --freeze evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_FREEZE_V1.json \
      --hypothesis evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_HYPOTHESIS_V1.json \
      --dest /tmp/lex_pin_8b5b08dd \
      --out results/evaluation/pin_materialize/48946331053.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCHEMA = "lex-evaluation-pin-materialize/1"

DEFAULT_FREEZE = ("evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_"
                  "FREEZE_V1.json")
DEFAULT_HYPOTHESIS = ("evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_"
                      "HYPOTHESIS_V1.json")

EXIT_OK = 0
EXIT_PIN_MISMATCH = 3
EXIT_INPUT_ERROR = 2

# Family-inventory fields the downstream claim checks actually ASSERT on.
# ``newest_server_slice_family`` is reported but never asserted by
# bypass_clause_correction.cc11_item2_gate; it is disclosed separately below
# because the freeze recorded the newest TIMESTAMP-NAMED directory while the
# instrument reports a plain lexicographic maximum.
STRICT_FAMILY_KEYS = ("n_offline_slice_family_dirs", "n_server_slice_family_dirs",
                      "newest_offline_slice_family")


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True, timeout=120)


def utc_now() -> str:
    return (datetime.now(timezone.utc).replace(microsecond=0)
            .isoformat().replace("+00:00", "Z"))


def _strip_mount_prefix(key: str) -> str:
    """'mount:product/query/pipeline.py sha256' -> 'product/query/pipeline.py'."""
    body = key[len("mount:"):]
    body = re.sub(r"\s+sha256$", "", body)
    body = re.sub(r"\s+git blob\b.*$", "", body)
    return body.strip()


def verify_repo_pins(repo: Path, freeze: dict) -> dict:
    out = {}
    for rel, digest in (freeze.get("expected_repo_pins_before_execution")
                        or {}).items():
        actual = sha256_file(repo / rel)
        out[rel] = {"expected": digest, "actual": actual,
                    "ok": actual == digest}
    return out


def verify_hypothesis(repo: Path, freeze: dict, hypothesis_rel: str) -> dict:
    actual = sha256_file(repo / hypothesis_rel)
    expected = freeze.get("hypothesis_sha256_at_freeze")
    return {"path": hypothesis_rel, "expected": expected, "actual": actual,
            "ok": bool(expected) and actual == expected}


def pinned_head(freeze: dict) -> str | None:
    pins = freeze.get("expected_mount_pins_before_execution") or {}
    for key, val in pins.items():
        if key.startswith("mount:") and "@ head" in key:
            return val
    return None


def materialise(source: Path, dest: Path, head: str) -> dict:
    """Ensure ``dest`` is a git worktree checked out at ``head``."""
    rec = {"dest": str(dest), "head_wanted": head, "action": None, "ok": False,
           "detail": None}
    if dest.is_dir() and (dest / ".git").exists():
        have = git(dest, "cat-file", "-e", f"{head}^{{commit}}")
        if have.returncode != 0:
            rec["detail"] = ("destination exists but does not contain the "
                             "pinned commit; refusing to mutate it")
            return rec
        cur = git(dest, "rev-parse", "HEAD").stdout.strip()
        if cur == head:
            rec["action"] = "reused_existing_worktree_at_pinned_head"
            rec["ok"] = True
            return rec
        chk = git(dest, "checkout", "--detach", "--force", head)
        rec["action"] = "checked_out_pinned_head"
        rec["ok"] = chk.returncode == 0
        rec["detail"] = (chk.stderr or chk.stdout or "").strip()[:400]
        return rec

    parent = dest.parent
    parent.mkdir(parents=True, exist_ok=True)
    have = git(source, "cat-file", "-e", f"{head}^{{commit}}")
    if have.returncode != 0:
        rec["detail"] = f"source {source} does not contain {head}"
        return rec
    if dest.exists():
        rec["detail"] = ("destination exists without a .git entry; refusing "
                         "to overwrite")
        return rec
    add = git(source, "worktree", "add", "--detach", str(dest), head)
    rec["action"] = "created_detached_worktree_at_pinned_head"
    rec["ok"] = add.returncode == 0
    rec["detail"] = ((add.stderr or "") + (add.stdout or "")).strip()[:400]
    return rec


def verify_mount_pins(dest: Path, freeze: dict) -> dict:
    pins = freeze.get("expected_mount_pins_before_execution") or {}
    path_checks, blob_checks, head_check = {}, {}, None
    for key, expected in pins.items():
        if not key.startswith("mount:"):
            continue
        if "@ head" in key:
            actual = git(dest, "rev-parse", "HEAD").stdout.strip() or None
            head_check = {"expected": expected, "actual": actual,
                          "ok": actual == expected}
            continue
        if "git blob" in key:
            rel = _strip_mount_prefix(key)
            actual = git(dest, "rev-parse", f"HEAD:{rel}").stdout.strip() or None
            # a bare `git rev-parse` echoes the unresolvable spec on failure
            if actual == f"HEAD:{rel}" or actual is None:
                actual = None
            blob_checks[rel] = {"expected": expected, "actual": actual,
                                "ok": actual == expected}
            continue
        rel = _strip_mount_prefix(key)
        actual = sha256_file(dest / rel)
        path_checks[rel] = {"expected": expected, "actual": actual,
                            "ok": actual == expected}
    return {"head": head_check, "paths": path_checks, "blobs": blob_checks}


def family_inventory(dest: Path, freeze: dict) -> dict:
    expected = dict(freeze.get("expected_family_inventory_before_execution")
                    or {})
    offline = sorted(p.name for p in
                     (dest / "results/product/offline_slice").iterdir()
                     if p.is_dir()) if (dest / "results/product/offline_slice"
                                        ).is_dir() else []
    server = sorted(p.name for p in
                    (dest / "results/product/server_slice").iterdir()
                    if p.is_dir()) if (dest / "results/product/server_slice"
                                       ).is_dir() else []
    observed = {
        "n_offline_slice_family_dirs": len(offline),
        "n_server_slice_family_dirs": len(server),
        "newest_offline_slice_family": offline[-1] if offline else None,
        "newest_server_slice_family": server[-1] if server else None,
    }
    strict = {}
    for k in STRICT_FAMILY_KEYS:
        strict[k] = {"expected": expected.get(k), "observed": observed.get(k),
                     "ok": expected.get(k) == observed.get(k)}
    disclosed = {}
    exp_srv = expected.get("newest_server_slice_family")
    obs_srv = observed.get("newest_server_slice_family")
    if exp_srv != obs_srv:
        ts_named = [n for n in server if re.fullmatch(r"\d{8}T\d{6}Z", n)]
        disclosed["newest_server_slice_family"] = {
            "expected_in_freeze": exp_srv,
            "observed_lexicographic_max": obs_srv,
            "newest_timestamp_named": ts_named[-1] if ts_named else None,
            "n_server_dirs_agrees": strict["n_server_slice_family_dirs"]["ok"],
            "asserted_by_downstream_claim_check": False,
            "resolution": (
                "The freeze recorded the newest TIMESTAMP-NAMED server "
                "directory; the downstream instrument reports a plain "
                "lexicographic maximum, which is the non-timestamp directory "
                f"{obs_srv!r}. Both agree on n_server_slice_family_dirs="
                f"{observed['n_server_slice_family_dirs']}. "
                "bypass_clause_correction.cc11_item2_gate never asserts this "
                "field, so it is disclosed here rather than repaired - the "
                "freeze record is NOT edited."),
        }
    return {"expected": expected, "observed": observed, "strict": strict,
            "reported_only_discrepancies": disclosed,
            "strict_ok": all(v["ok"] for v in strict.values())}


def run(args: argparse.Namespace) -> int:
    repo = REPO
    freeze_path = repo / args.freeze
    hyp_path = repo / args.hypothesis
    if not freeze_path.is_file() or not hyp_path.is_file():
        print(json.dumps({"error": "missing freeze/hypothesis",
                          "freeze": str(freeze_path),
                          "hypothesis": str(hyp_path)}))
        return EXIT_INPUT_ERROR
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))

    hypothesis = verify_hypothesis(repo, freeze, args.hypothesis)
    repo_pins = verify_repo_pins(repo, freeze)
    head = pinned_head(freeze)
    if not head:
        print(json.dumps({"error": "freeze declares no pinned mount head"}))
        return EXIT_INPUT_ERROR

    dest = Path(args.dest)
    source = Path(args.source) if args.source else repo
    materialisation = materialise(source, dest, head)

    mount = {"head": None, "paths": {}, "blobs": {}}
    family = None
    if materialisation["ok"]:
        mount = verify_mount_pins(dest, freeze)
        family = family_inventory(dest, freeze)

    def _all_ok(section: dict) -> bool:
        if not section:
            return False
        if section.get("ok") is False:
            return False
        for v in section.values():
            if isinstance(v, dict) and v.get("ok") is False:
                return False
        return True

    strict_ok = (
        hypothesis["ok"]
        and all(v["ok"] for v in repo_pins.values())
        and bool(materialisation["ok"])
        and bool(mount.get("head") and mount["head"]["ok"])
        and all(v["ok"] for v in mount.get("paths", {}).values())
        and all(v["ok"] for v in mount.get("blobs", {}).values())
        and bool(family and family["strict_ok"])
    )

    record = {
        "schema": SCHEMA,
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": args.run_id,
        "generated_at_utc": utc_now(),
        "freeze": {"path": args.freeze, "sha256": sha256_file(freeze_path)},
        "hypothesis": hypothesis,
        "pinned_head": head,
        "source_repo": str(source),
        "materialisation": materialisation,
        "repo_pins": repo_pins,
        "mount_pins": mount,
        "family_inventory": family,
        "strict_pins_ok": strict_ok,
        "exit_code": EXIT_OK if strict_ok else EXIT_PIN_MISMATCH,
        "what_this_record_is": (
            "Input-pin integrity evidence for the ALREADY-FROZEN V1 "
            "correction-of-record specification. It proves only that the "
            "frozen inputs reproduce; it scores no bar, runs no benchmark and "
            "asserts nothing about product quality."),
        "what_this_record_is_not": (
            "Not a measurement, not a re-freeze, not an edit to any frozen "
            "artefact, not a serve/admission/human-gate verdict."),
        "numeric_environment": {
            "python": sys.version.split()[0],
            "git": (git(repo, "--version").stdout or "").strip(),
        },
    }
    out = Path(args.out)
    if not out.is_absolute():
        out = repo / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, sort_keys=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "strict_pins_ok": strict_ok,
        "pinned_head": head,
        "materialisation": materialisation.get("action"),
        "failed_repo_pins": [k for k, v in repo_pins.items() if not v["ok"]],
        "failed_mount_paths": [k for k, v in mount.get("paths", {}).items()
                               if not v["ok"]],
        "failed_mount_blobs": [k for k, v in mount.get("blobs", {}).items()
                               if not v["ok"]],
        "head_ok": bool(mount.get("head") and mount["head"]["ok"]),
        "family_strict_ok": bool(family and family["strict_ok"]),
        "reported_only_discrepancies": list(
            (family or {}).get("reported_only_discrepancies") or {}),
        "exit_code": EXIT_OK if strict_ok else EXIT_PIN_MISMATCH,
    }, indent=2))
    return EXIT_OK if strict_ok else EXIT_PIN_MISMATCH


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--freeze", default=DEFAULT_FREEZE)
    ap.add_argument("--hypothesis", default=DEFAULT_HYPOTHESIS)
    ap.add_argument("--source", default=None,
                    help="git repo used to materialise the pinned commit "
                         "(defaults to this evaluation repo)")
    ap.add_argument("--dest", default="/tmp/lex_pin_8b5b08dd")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    if args.out is None:
        args.out = f"results/evaluation/pin_materialize/{args.run_id}.json"
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
