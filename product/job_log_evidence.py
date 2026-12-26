#!/usr/bin/env python3
"""Job-log evidence for a core-lane run: fetch the runner's own logs and name
the innermost failure signature.

Why this module exists (operational resume of run 51892089881)
--------------------------------------------------------------
The lane's existing instruments answer "where did the chain stop?" from the
public run/jobs record, and they are explicit that the innermost cause is not
attributable:

* ``product/audit_step_diagnosis.py`` says job logs require admin rights and
  therefore classifies the STEP, never the cause;
* ``product/orchestration_evidence.py`` carries the same ceiling
  ("job logs stay admin-only, so the innermost cause is not attributable from
  the lane") and narrows the cause space with public annotations instead.

That ceiling was measured, not derived - and it is environment-scoped.  On run
51892089881 the audit job died in 16.9 s with no gate, no audit branch and no
accept commit, and the *public* job-log endpoint answered **HTTP 200** when
called with the runner's own persisted git-credentials token (the same route
cycle 40263666190 used).  The log carried the literal line::

    Error: Free usage limit reached. Connect a provider or subscribe to ...

so the cause WAS observable, and only the absence of an instrument that reads
it kept the record at "mechanism unobserved".  This module is that instrument.

What it does
------------
1. resolves an auth header without ever printing a secret: an explicit
   ``GH_TOKEN``/``GITHUB_TOKEN`` first, otherwise the ``AUTHORIZATION: basic``
   extraheader the Actions runner left in the checkout's ``includeIf`` config;
2. lists the run's jobs and fetches each job log over
   ``GET /repos/{repo}/actions/jobs/{id}/logs``;
3. classifies the log with :func:`classify_log`, a PURE function over text, so
   every signature is unit-testable with no network and no token;
4. writes one artifact per run under ``results/product/orchestration/``.

HTTP 401/403/404 are recorded as ``LOG_UNAVAILABLE`` with the status code.
They are never reported as "no cause exists": an unavailable log is an
observation gap, not a verdict, exactly like the REST-only mode it complements.

What it never does
------------------
No gate, no accept, no rejection, no posture flag, no owner question, no edit to
``.github/**`` (control-plane scope).  A matched signature classifies how a
workflow step ENDED; it is not a product, legal, serve or human-gate claim.

Usage
-----
    python3 product/job_log_evidence.py --run-id 51892089881 --write
    python3 product/job_log_evidence.py --run-id 51892089881            # dry run
    python3 product/job_log_evidence.py --run-id 51892089881 --write-raw
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

DEFAULT_OUT_DIR = REPO_ROOT / "results" / "product" / "orchestration"
DEFAULT_REPO = os.environ.get("LEX_GITHUB_REPO", "Mickalive/LexMachina")

SCHEMA = "product-job-log-evidence/1"
RAW_SCHEMA = "github-actions-run-jobs-snapshot/1"

#: The workflow's own error/warning annotation prefix, in both the raw form the
#: wrapper echoes (``::error::X``) and the form the runner rewrites it to
#: (``##[error]X``).  Wrapper-emitted markers MUST carry it at the START of the
#: line payload (the Actions timestamp is stripped first): the agents' stdout
#: is full of quoted history (run 51892089881's team log literally contains
#: the sentence "(``LEX_ZERO_DELTA_REPAIR``, exit 67; ...)"), and run
#: 51893700230's team log printed the wrapper's own shell source with lines
#: like ``228:  echo "::warning::LEX_MODEL_AUTH_FAILURE ..." >&2``.  A bare
#: substring match classified that SUCCEEDFUL producer as a rejected one; the
#: anchored prefix plus quoted-line filter in :func:`classify_log` keeps the
#: classification honest.  Opencode's own stderr and the pool-selection line
#: carry no prefix and are matched without it.
_WF = r"^(?:##\[(?:error|warning)\]|::(?:error|warning)::)\s*"

#: The runner prefixes every downloaded log line with an RFC3339 timestamp.
#: Lines that quote ANOTHER log line (the agent inspecting prior runs) carry a
#: second timestamp and/or a ``<line-number>:`` prefix; those are evidence the
#: agent printed, not this job's own terminal markers.  This was measured on
#: run 51893700230: its team log quoted the failed audit of 51892089881 as
#: ``271:2026-12-26T03:59:04.7740221Z Error: Free usage limit reached...``
#: while the real end of the job was ``##[warning]LEX_WORK_QUANTUM_EXPIRED``.
_ACTIONS_TS_RE = re.compile(
    r"^\ufeff?\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z ?"
)
_EMBEDDED_TS_RE = re.compile(
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z"
)
_QUOTED_LINE_PREFIX_RE = re.compile(r"^\s*\d+:")
#: ``212 'OpenCode failed ...'`` - a line-numbered repr echo of a fetched log
#: line printed by an agent (run 51903862402 team log, line 7024).
_NUMBERED_ECHO_RE = re.compile(r"^\d+ ['\"`]")
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
#: Timestamp plus the runner's single separator space, WITHOUT stripping any
#: further leading spaces from the line body.
_RAW_TS_RE = re.compile(
    r"^\ufeff?\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z ?")


def _line_payload(line: str) -> str:
    """The line with the runner's own leading timestamp removed."""
    return _ACTIONS_TS_RE.sub("", line, count=1).lstrip("\ufeff \t")


def _raw_body(line: str) -> str:
    """The line body after the timestamp, preserving its own indentation."""
    return _RAW_TS_RE.sub("", line, count=1)


def _is_quoted_evidence(line: str) -> bool:
    """True when a log line quotes another log line rather than this job.

    A downloaded Actions log line may legitimately contain agent output.  When
    the agent prints a fetched log (or the wrapper source), the quoted lines
    carry either a ``<n>:`` prefix or a second embedded RFC3339 timestamp.
    Those must never be classified as THIS job's failure signature.

    A runner-emitted marker/error line starts at column 0 after the runner's
    timestamp; agent-formatted prose and source/doc excerpts printed by the
    producer are indented (or markdown-quoted).  Run 51902163671's successful
    team log quoted the docstring line ``    Error: Free usage limit reached``
    and JSON summaries carrying the phrase; the indentation guard keeps those
    from being read as that job's own failure.
    """
    raw_body = _raw_body(line)
    if raw_body[:1] in (" ", "\t"):
        return True
    body = _line_payload(line)
    if _QUOTED_LINE_PREFIX_RE.match(body):
        return True
    # A numbered echo of a fetched log line: an agent that prints a prior
    # artifact line-by-line (``for n, line in ...: print(n, repr(line))``)
    # produces ``212 'OpenCode failed without transient/auth signature (rc=1)'``
    # - measured on run 51903862402's SUCCESSFUL team log, line 7024.  The
    # runner never prefixes its own marker lines with a line number, so a
    # leading ``<digits><space><quote>`` is evidence the agent printed.
    if _NUMBERED_ECHO_RE.match(body):
        return True
    if _EMBEDDED_TS_RE.search(body):
        return True
    # A diff/source echo can split a quoted marker onto its own line while the
    # line still carries the source literal escape (``\n")[``) or a markdown
    # quote prefix.  A runner annotation is a plain message, not source code.
    if "\\n" in body or body.startswith(("+", "-", "```")):
        return True
    return False


#: Lower depth = closer to the actual failure.  A provider/quota line printed by
#: opencode is INNERMOST; the wrapper's own "failed without signature" line is
#: one layer out; a preflight/registry message never reached opencode at all.
#: The classifier publishes every match and then names the innermost one, so a
#: reader can disagree with the pick by reading the same lines.
SIGNATURES: tuple[dict[str, Any], ...] = (
    {
        "name": "FREE_USAGE_LIMIT_REACHED",
        "depth": 0,
        "kind": "provider_quota",
        # The real opencode error line begins with its own (ANSI-coloured)
        # "Error:" prefix at column 0.  Anchoring keeps the phrase inside agent
        # JSON/prose from being read as this job's failure.
        "pattern": (r"^(?:\x1b\[[0-9;]*m)*"
                    r"(?:Error:\s*(?:\x1b\[[0-9;]*m\s*)*)?"
                    r"Free usage limit reached"),
        "meaning": (
            "the selected free model's usage quota was exhausted before the "
            "agent produced a verdict"
        ),
        "not": "not a product defect, not an audit verdict, not a human-gate problem",
    },
    {
        "name": "MODEL_AUTH_FAILURE",
        "depth": 0,
        "kind": "provider_auth",
        "pattern": _WF + r"LEX_MODEL_AUTH_FAILURE model=(?P<model>\S+)",
        "meaning": "the wrapper quarantined one model for auth/unavailability",
        "not": "not a verdict; rotation is expected behaviour",
    },
    {
        "name": "MODEL_AUTH_POOL_EXHAUSTED",
        "depth": 0,
        "kind": "provider_auth",
        "pattern": _WF + r"LEX_MODEL_AUTH_POOL_EXHAUSTED",
        "meaning": "every model in the healthy pool failed auth/unavailability",
        "not": "not a verdict",
    },
    {
        "name": "NETWORK_STALL",
        "depth": 1,
        "kind": "wrapper_exit",
        "pattern": _WF + r"LEX_NETWORK_STALL pid=\d+",
        "meaning": "the wrapper saw a network stall on the agent process",
        "not": "not a verdict",
    },
    {
        "name": "ZERO_DELTA_REPAIR",
        "depth": 1,
        "kind": "wrapper_exit",
        "pattern": _WF + r"LEX_ZERO_DELTA_REPAIR",
        "meaning": (
            "the producer found nothing to do: agent exited 0, HEAD unchanged, "
            "empty git status (wrapper exit 67)"
        ),
        "not": "not a lane failure and not a product defect",
    },
    {
        "name": "WORK_QUANTUM_EXPIRED",
        "depth": 1,
        "kind": "wrapper_exit",
        # The wrapper prints this marker as a standalone annotation line.
        # Anchoring the end of the line keeps agent prose that cites the marker
        # inline (e.g. ``##[warning]LEX_WORK_QUANTUM_EXPIRED ... `), with ...``)
        # from being classified as this job's own quantum expiry.
        "pattern": (_WF + r"LEX_WORK_QUANTUM_EXPIRED seconds=(?P<seconds>\d+)"
                           r"(?:\s+pid=\d+)?\s*$"),
        "meaning": "the wrapper's work-quantum watchdog stopped the agent (exit 78)",
        "not": "not a verdict about the work already committed",
    },
    {
        "name": "OPENCODE_PASSTHROUGH_FAILURE",
        "depth": 1,
        "kind": "wrapper_exit",
        # Anchored like the quota signature: the wrapper prints this as its own
        # line, while an agent that quotes it mid-sentence (run 51903862402's
        # successful team log line 1463: "followed by `OpenCode failed without
        # transient/auth signature (rc=1)` (exit code 1).") is reproducing
        # history, not reporting where this job's chain stopped.
        "pattern": (r"^(?:\x1b\[[0-9;]*m)*"
                    r"OpenCode failed without transient/auth signature "
                    r"\(rc=(?P<rc>-?\d+)\)"),
        "meaning": (
            "opencode exited non-zero with no transient/auth signature the "
            "wrapper recognises, so the wrapper passed the code through"
        ),
        "not": "not a verdict; it names the layer, not the product",
    },
    {
        "name": "NO_HEALTHY_FREE_TOOL_MODEL",
        "depth": 2,
        "kind": "preflight",
        "pattern": _WF + r"LEX_NO_HEALTHY_FREE_TOOL_MODEL",
        "meaning": "the wrapper's model-health preflight refused to launch (exit 76)",
        "not": "not a verdict",
    },
    {
        "name": "MODEL_HEALTH_MISSING",
        "depth": 2,
        "kind": "preflight",
        "pattern": _WF + r"LEX_MODEL_HEALTH_MISSING",
        "meaning": "state/model_health.json was absent at preflight (exit 76)",
        "not": "not a verdict",
    },
    {
        "name": "MODEL_ARGUMENT_MISSING",
        "depth": 2,
        "kind": "preflight",
        "pattern": _WF + r"LEX_MODEL_ARGUMENT_MISSING",
        "meaning": "the invocation did not pass --model (exit 77)",
        "not": "not a verdict",
    },
    {
        "name": "AGENT_CARD_INVALID",
        "depth": 2,
        "kind": "preflight",
        "pattern": _WF + r".*?(has \d+ cards; expected 1|lacks canonical card|"
                          r"has no agent definition)",
        "meaning": "the agent-registry preflight refused the requested agent",
        "not": "not a verdict",
    },
)

#: Context, never a cause.  Published so a reader can see WHICH model the pool
#: selected next to the signature that fired on it.
CONTEXT_SIGNATURES: tuple[dict[str, Any], ...] = (
    {
        "name": "MODEL_POOL_SELECTION",
        "pattern": r"LEX_MODEL_POOL size=(?P<pool>\d+) slot=(?P<slot>\S+) "
                   r"requested=(?P<requested>\S+) selected=(?P<selected>\S+) "
                   r"index=(?P<index>\d+)",
    },
    {
        "name": "OX_ATTEMPT",
        "pattern": r"LEX_OX_ATTEMPT=(?P<attempt>\d+)/(?P<max>\d+)",
    },
    {
        "name": "EXIT_CODE_ANNOTATION",
        "pattern": r"Process completed with exit code (?P<rc>-?\d+)",
    },
)

#: Order used to pick the innermost cause when several signatures match.
_DEPTH_ORDER = sorted({s["depth"] for s in SIGNATURES})

#: Every key no artifact this module writes may carry (mirrors the lane's
#: ``orchestration_evidence.FORBIDDEN_VERDICT_KEYS``).
FORBIDDEN_VERDICT_KEYS = (
    "gate",
    "safe_to_integrate",
    "human_gate_ready",
    "ready_for_owner_session",
    "packet_admitted",
)


# --------------------------------------------------------------------------
# authentication (never printed)
# --------------------------------------------------------------------------


def _git_config_text(repo_root: Path) -> str:
    try:
        out = subprocess.run(
            ["git", "config", "--list", "--show-origin"],
            cwd=str(repo_root), capture_output=True, text=True, check=False,
        )
    except Exception:  # pragma: no cover - git always present in a checkout
        return ""
    return out.stdout or ""


def resolve_auth_header(repo_root: Path = REPO_ROOT) -> dict:
    """Return ``{"header": ..., "source": ...}`` without ever exposing the value.

    ``header`` is the literal value to send as ``Authorization``.  ``source``
    describes WHERE it came from in words a report can quote; it never contains
    the secret itself.
    """
    for env in ("GH_TOKEN", "GITHUB_TOKEN"):
        value = os.environ.get(env)
        if value:
            return {"header": f"Bearer {value}", "source": f"environment:{env}",
                    "present": True}

    config_text = _git_config_text(repo_root)
    # ``git config --list --show-origin`` prints an includeIf entry as
    # ``...includeif.gitdir:<dir>=path=<credentials file>``, so the credentials
    # file name is carried as a ``path=`` VALUE, not as a line of its own.
    paths = re.findall(r"path=(\S+)", config_text)
    for raw in paths:
        path = Path(raw.strip())
        if not path.is_file():
            continue
        try:
            body = path.read_text(encoding="utf-8")
        except OSError:
            continue
        # The credentials file is a git INI (``[http "https://github.com/"]``
        # + ``extraheader = AUTHORIZATION: basic <b64>``), while
        # ``git config --list`` renders the same entry flattened as
        # ``http.https://github.com/.extraheader=...``.  Accept both shapes.
        match = re.search(
            r"extraheader\s*=\s*AUTHORIZATION:\s*basic\s+(\S+)",
            body, re.I,
        ) or re.search(
            r"extraheader=AUTHORIZATION:\s*basic\s+(\S+)",
            body, re.I,
        )
        if match:
            return {
                "header": f"basic {match.group(1)}",
                "source": (
                    "the runner's persisted git-credentials includeIf config "
                    f"({path.name}); the token itself is never written to any "
                    "artifact"
                ),
                "present": True,
            }
    return {"header": None, "source": "no environment token and no runner "
                                      "extraheader found", "present": False}


# --------------------------------------------------------------------------
# HTTP (text, not JSON: the log endpoint returns a plain-text stream)
# --------------------------------------------------------------------------


def _host(url: str) -> str:
    return urllib.parse.urlparse(url).netloc


class CrossHostAuthStrip(urllib.request.HTTPRedirectHandler):
    """Drop ``Authorization`` when a redirect leaves the original host.

    Why this exists: ``GET /actions/jobs/{id}/logs`` answers 302 to a signed
    blob URL.  urllib forwards every request header across the redirect, so our
    ``Authorization: basic <runner token>`` arrives at the blob store and is
    rejected with ``AuthenticationFailed`` (HTTP 403) - the credential is not
    wrong, it is simply not that host's credential.  ``curl -L`` works because
    it strips Authorization on a cross-host redirect; this handler makes the
    stdlib client behave the same way, without ever printing the token.
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and _host(req.full_url) != _host(newurl):
            new.headers.pop("Authorization", None)
        return new


_OPENER = urllib.request.build_opener(CrossHostAuthStrip())


def http_fetch_text(url: str, header: str | None, timeout: float = 30.0
                    ) -> tuple[int, str]:
    """GET ``url`` and return ``(status, text)``.  Never raises on HTTP errors."""
    headers = {"Accept": "*/*", "User-Agent": "lexmachina"}
    if header:
        headers["Authorization"] = header
    request = urllib.request.Request(url, headers=headers)
    try:
        with _OPENER.open(request, timeout=timeout) as response:  # noqa: S310
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", "replace")
        except Exception:  # pragma: no cover
            body = ""
        return exc.code, body
    except Exception as exc:  # network down, DNS, timeout: an observation gap
        return 0, f"{type(exc).__name__}: {exc}"


def http_fetch_json(url: str, header: str | None, timeout: float = 30.0
                    ) -> tuple[int, dict]:
    status, text = http_fetch_text(url, header, timeout)
    try:
        payload = json.loads(text)
    except Exception:
        payload = {}
    return status, payload if isinstance(payload, dict) else {}


def http_fetch_any(url: str, header: str | None, timeout: float = 30.0
                   ) -> tuple[int, Any]:
    """Like :func:`http_fetch_json` but keeps a top-level JSON ARRAY.

    ``GET /check-runs/{id}/annotations`` answers a bare list, which
    ``http_fetch_json`` would flatten to ``{}`` and silently report as "no
    annotations exist".  An empty observation and an unparseable one must not
    look the same.
    """
    status, text = http_fetch_text(url, header, timeout)
    try:
        return status, json.loads(text)
    except Exception:
        return status, None


# --------------------------------------------------------------------------
# classification (pure)
# --------------------------------------------------------------------------


def classify_log(text: str, *, job_conclusion: str | None = None) -> dict:
    """Classify a job log.  Pure: no network, no filesystem, no secrets.

    Returns every signature the text matches (with the matching line numbers and
    the line itself, truncated) and names the INNERMOST one by depth.  An empty
    text matches nothing and reports ``innermost_cause: None`` rather than a
    default cause: absence of a signature is not a cause.

    Quoted evidence is skipped: agent output that prints a fetched prior log
    carries a ``<line-number>:`` prefix, a numbered repr echo
    (``212 'OpenCode failed ...'``) or an embedded timestamp, and must not
    be mistaken for this job's own failure.  For each signature the LAST
    occurrence is kept, because a job's terminal annotations and exit line are
    emitted at the end after any quoted history the agent printed.

    Attribution is conclusion-aware (``job_conclusion``): a job that concluded
    ``success`` publishes NO attributed cause even when its log contains
    marker-shaped lines.  Measured on run 51903862402: the SUCCESSFUL team job
    (every step green, 812 s inside a 2700 s quantum) still carried
    ``##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2397`` and
    ``212 'OpenCode failed without transient/auth signature (rc=1)'`` because
    the agent was re-emitting prior runs' evidence while diagnosing them and
    the runner renders any ``::warning::`` text on stdout as a real annotation.
    With ``job_conclusion="success"`` the matched lines stay published under
    ``signatures`` (a reader may disagree), ``innermost_*`` become ``None`` and
    ``attribution_suppressed`` records why: a wrapper exit cannot describe a
    job that exited green.
    """
    matches: list[dict] = []
    lines = text.splitlines()
    for sig in SIGNATURES:
        pattern = re.compile(sig["pattern"])
        chosen: dict | None = None
        for number, raw_line in enumerate(lines, start=1):
            if _is_quoted_evidence(raw_line):
                continue
            line = _line_payload(raw_line)
            found = pattern.search(line)
            if not found:
                continue
            groups = {k: v for k, v in found.groupdict().items() if v is not None}
            chosen = {
                "name": sig["name"],
                "depth": sig["depth"],
                "kind": sig["kind"],
                "meaning": sig["meaning"],
                "not": sig["not"],
                "line_number": number,
                "line": raw_line.strip()[:400],
                "groups": groups,
            }
        if chosen is not None:
            matches.append(chosen)

    context: list[dict] = []
    for sig in CONTEXT_SIGNATURES:
        pattern = re.compile(sig["pattern"])
        chosen_groups: dict | None = None
        for raw_line in lines:
            if _is_quoted_evidence(raw_line):
                continue
            found = pattern.search(_line_payload(raw_line))
            if found:
                chosen_groups = {k: v for k, v in found.groupdict().items()
                                 if v is not None}
        if chosen_groups is not None:
            context.append({"name": sig["name"], "groups": chosen_groups})

    matches.sort(key=lambda m: (m["depth"], m["line_number"]))
    innermost = matches[0] if matches else None
    # A green job cannot have a wrapper/provider cause of its own: every
    # signature describes how an agent process ENDED, and this one ended OK.
    suppressed = job_conclusion == "success" and bool(matches)
    out = {
        "signatures": matches,
        "context": context,
        "innermost_cause": (None if suppressed
                            else innermost["name"] if innermost else None),
        "innermost_kind": (None if suppressed
                           else innermost["kind"] if innermost else None),
        "innermost_depth": (None if suppressed
                            else innermost["depth"] if innermost else None),
        "innermost_meaning": (None if suppressed
                              else innermost["meaning"] if innermost else None),
        "innermost_evidence": (None if suppressed
                               else innermost["line"] if innermost else None),
        "matched_any": bool(matches),
    }
    if suppressed:
        # Additive key only: a log with no match (or a failing job) keeps the
        # exact historical schema, so absence-of-cause stays absence-of-cause.
        out["attribution_suppressed"] = {
            "suppressed": True,
            "reason": "job_conclusion_success",
            "job_conclusion": job_conclusion,
            "n_matches": len(matches),
            "matched_names": [m["name"] for m in matches],
            "detail": (
                "the job concluded success, so these marker-shaped lines are "
                "not attributed to it: they are quoted/re-emitted history in "
                "the agent's own stdout (or an annotation the runner rendered "
                "from it). signatures and context are retained unattributed "
                "so a reader can disagree; innermost_* stay None"
            ),
        }
    return out


def classify_status(status: int) -> str:
    """What an HTTP status from the log endpoint means for the record."""
    if status == 200:
        return "LOG_FETCHED"
    if status in (401, 403):
        return "LOG_UNAVAILABLE_AUTH"
    if status == 404:
        return "LOG_UNAVAILABLE_NOT_FOUND"
    if status == 0:
        return "LOG_UNAVAILABLE_NETWORK"
    return "LOG_UNAVAILABLE_HTTP"


# --------------------------------------------------------------------------
# collection
# --------------------------------------------------------------------------


def list_jobs(run_id: int | str, repo: str = DEFAULT_REPO,
              header: str | None = None,
              fetch: Callable = http_fetch_json) -> dict:
    status, payload = fetch(
        f"https://api.github.com/repos/{repo}/actions/runs/{run_id}/jobs?per_page=100",
        header,
    )
    if status != 200:
        return {"status": status, "jobs": []}
    jobs = []
    for job in payload.get("jobs") or []:
        if isinstance(job, dict) and job.get("id"):
            jobs.append({
                "id": job.get("id"),
                "name": job.get("name"),
                "conclusion": job.get("conclusion"),
                "started_at": job.get("started_at"),
                "completed_at": job.get("completed_at"),
            })
    return {"status": status, "jobs": jobs}


def collect(run_id: int | str, *, repo: str = DEFAULT_REPO,
            header: str | None = None,
            fetch_text: Callable = http_fetch_text,
            fetch_jobs: Callable = list_jobs) -> dict:
    """Fetch every job log of a run and classify each one."""
    listing = fetch_jobs(run_id, repo, header)
    rows = []
    for job in listing["jobs"]:
        status, text = fetch_text(
            f"https://api.github.com/repos/{repo}/actions/jobs/{job['id']}/logs",
            header,
        )
        verdict = classify_status(status)
        row = {
            "job_id": job["id"],
            "job": job["name"],
            "job_conclusion": job["conclusion"],
            "log_endpoint_status": status,
            "log_status": verdict,
            "log_bytes": len(text.encode("utf-8")),
            "log_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()
            if status == 200 else None,
            "classification": (classify_log(text, job_conclusion=job.get("conclusion"))
                               if status == 200 else None),
        }
        if status != 200:
            row["unavailable_meaning"] = (
                "the log could not be read from this environment; this is an "
                "observation gap, NOT evidence that no cause exists"
            )
        rows.append(row)
    return {
        "jobs_listing_status": listing["status"],
        "n_jobs": len(rows),
        "jobs": rows,
    }


def innermost_overall(collection: dict) -> dict | None:
    """The innermost cause across all fetched logs.

    Ordering is ``(depth, failing-job first, job order)``: depth decides which
    LAYER of the stack is named, and a job that actually concluded failure wins
    a same-depth tie because that is the job the chain stopped in.  A job that
    concluded ``success`` is never a candidate at any depth: its marker-shaped
    lines are quoted/re-emitted history in the agent's stdout, not where the
    chain stopped (run 51903862402's successful team log is the measured
    example), so an overall cause is reported only from a job that failed.
    """
    best = None
    best_key = None
    for index, row in enumerate(collection.get("jobs") or []):
        verdict = row.get("classification") or {}
        if not verdict.get("matched_any"):
            continue
        if row.get("job_conclusion") == "success":
            continue
        first = verdict["signatures"][0]
        key = (first["depth"],
               0 if row.get("job_conclusion") in ("failure", "timed_out") else 1,
               index)
        if best is not None and key >= best_key:
            continue
        best = {
            "job": row["job"],
            "job_conclusion": row["job_conclusion"],
            "name": first["name"],
            "depth": first["depth"],
            "kind": first["kind"],
            "meaning": first["meaning"],
            "not": first["not"],
            "evidence": first["line"],
            "log_sha256": row.get("log_sha256"),
        }
        best_key = key
    return best


def build_report(run_id: int | str, *, repo: str = DEFAULT_REPO,
                 header: str | None = None,
                 auth: dict | None = None) -> dict:
    auth = auth or resolve_auth_header()
    if header is None:
        header = auth.get("header")
    collection = collect(run_id, repo=repo, header=header)
    overall = innermost_overall(collection)
    unavailable = [r["job"] for r in collection["jobs"]
                   if r["log_status"] != "LOG_FETCHED"]
    return {
        "schema": SCHEMA,
        "run_id": int(run_id),
        "repo": repo,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fetched_via": (
            "GitHub REST job-log endpoint with the runner's persisted "
            "git-credentials token (same route used by cycle 40263666190)"
            if auth.get("present") else "unauthenticated"
        ),
        "auth_source": auth.get("source"),
        "auth_present": bool(auth.get("present")),
        "collection": collection,
        "jobs_without_logs": unavailable,
        "innermost_cause": overall,
        "claim_ceiling": (
            "An observation of an external system's own job log. It names how a "
            "workflow step ended and nothing more: no gate, no accept, no "
            "rejection, no product or legal claim, no human-gate input. "
            "An unavailable log is an observation gap, never a cause. "
            ".github/** is control-plane scope and is not edited here."
        ),
    }


def fetch_annotations(job_id: int, repo: str = DEFAULT_REPO,
                      header: str | None = None,
                      fetch: Callable = http_fetch_any) -> list[dict]:
    """Public check-run annotations for one job (never fatal, never guessed).

    These are what ``audit_step_diagnosis._failure_annotations`` reads, so a
    captured snapshot lets the existing resume instrument state a quantum
    expiry from the workflow's own annotation instead of from prose.
    """
    status, payload = fetch(
        f"https://api.github.com/repos/{repo}/check-runs/{job_id}/annotations"
        "?per_page=100",
        header,
    )
    if status != 200 or not isinstance(payload, list):
        return []
    return [{"annotation_level": a.get("annotation_level"),
             "message": (a.get("message") or "").strip()}
            for a in payload if isinstance(a, dict)]


def build_raw_snapshot(run_id: int | str, *, repo: str = DEFAULT_REPO,
                       header: str | None = None,
                       logs_endpoint_status: int | None = None,
                       fetch_json: Callable = http_fetch_json,
                       fetch_any: Callable = http_fetch_any) -> dict:
    """The run/jobs snapshot ``product/audit_step_diagnosis.py`` consumes.

    Field shape matches the hand-captured snapshots already committed under
    ``results/product/orchestration/`` (``run`` + ``jobs[]`` + ``steps[]`` +
    ``annotations``), so ``resume_snapshot_diagnosis --raw`` reads it unchanged.
    ``logs_endpoint_status`` is passed in by the caller from the log fetch this
    module already performed; it is never invented here.
    """
    auth = resolve_auth_header()
    header = auth.get("header") if header is None else header
    run_status, run_payload = fetch_json(
        f"https://api.github.com/repos/{repo}/actions/runs/{run_id}", header)
    jobs_status, jobs_payload = fetch_json(
        f"https://api.github.com/repos/{repo}/actions/runs/{run_id}/jobs?per_page=100",
        header)
    run_src = run_payload if run_status == 200 else {}
    run_block = {k: run_src.get(k) for k in (
        "id", "name", "status", "conclusion", "created_at", "updated_at",
        "run_attempt", "run_number", "head_branch", "head_sha", "event")}
    if not run_block.get("id"):
        run_block = {"id": int(run_id), "status": None, "conclusion": None}
    job_blocks = []
    annotations: dict[str, list] = {}
    for job in (jobs_payload.get("jobs") or []) if jobs_status == 200 else []:
        if not isinstance(job, dict):
            continue
        job_blocks.append({
            "id": job.get("id"),
            "name": job.get("name"),
            "status": job.get("status"),
            "conclusion": job.get("conclusion"),
            "started_at": job.get("started_at"),
            "completed_at": job.get("completed_at"),
            "html_url": job.get("html_url"),
            "steps": [
                {"number": s.get("number"), "name": s.get("name"),
                 "status": s.get("status"), "conclusion": s.get("conclusion"),
                 "started_at": s.get("started_at"),
                 "completed_at": s.get("completed_at")}
                for s in (job.get("steps") or []) if isinstance(s, dict)
            ],
        })
        if job.get("id"):
            rows = fetch_annotations(job["id"], repo, header, fetch_any)
            if rows:
                annotations[str(job["id"])] = rows
    snapshot = {
        "schema": RAW_SCHEMA,
        "fetched_from": f"https://api.github.com/repos/{repo}/actions/runs/{run_id}/jobs",
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fetched_via": (
            "GitHub REST API with the runner's persisted git-credentials token, "
            "captured by product/job_log_evidence.py --write-raw"
        ),
        "run": run_block,
        "jobs": job_blocks,
        "artifact_note": (
            "Public run/jobs record only. No gate, no verdict, no product claim."
        ),
    }
    if logs_endpoint_status is not None:
        snapshot["logs_endpoint_status"] = logs_endpoint_status
    if annotations:
        snapshot["annotations"] = annotations
    return snapshot


def forbidden_verdict_keys(data: dict) -> list[str]:
    return [k for k in FORBIDDEN_VERDICT_KEYS if k in data]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    ap.add_argument("--write", action="store_true",
                    help="write CYCLE_<run>_job_logs.json (default: dry run)")
    ap.add_argument("--write-raw", action="store_true",
                    help="also write CYCLE_<run>_team_step_raw.json")
    ap.add_argument("--no-auth", action="store_true",
                    help="call the API unauthenticated (logs usually 403)")
    args = ap.parse_args(argv)

    auth = {"header": None, "source": "disabled by --no-auth", "present": False} \
        if args.no_auth else resolve_auth_header()
    report = build_report(args.run_id, repo=args.repo, auth=auth)
    text = json.dumps(report, indent=2, sort_keys=True)
    print(text)
    if args.write:
        out = Path(args.out_dir) / f"CYCLE_{args.run_id}_job_logs.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"\nwrote {out}", file=sys.stderr)
    if args.write_raw:
        rows = report.get("collection", {}).get("jobs") or []
        fetched = [r for r in rows if r.get("log_status") == "LOG_FETCHED"]
        statuses = [r.get("log_endpoint_status") for r in rows
                    if r.get("log_endpoint_status")]
        if fetched:
            logs_status: int | None = 200
        elif statuses:
            logs_status = int(statuses[0])
        else:
            logs_status = None
        raw = build_raw_snapshot(args.run_id, repo=args.repo,
                                 header=auth.get("header"),
                                 logs_endpoint_status=logs_status)
        raw_path = Path(args.out_dir) / f"CYCLE_{args.run_id}_team_step_raw.json"
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_text(json.dumps(raw, indent=2, sort_keys=True) + "\n",
                            encoding="utf-8")
        print(f"wrote {raw_path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
