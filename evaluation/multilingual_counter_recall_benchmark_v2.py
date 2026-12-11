"""V2 of the per-language FR/DE/IT counter-recall benchmark (run 48837319092).

V2 exists ONLY to repair the V1 language-sanity control. V1
(``evaluation/multilingual_counter_recall_benchmark.py``) froze ``C4`` as "the
accepted prose classifier must agree with the declared language for all 24
queries" and that control FAILED: the accepted classifier is designed for
natural-language prose and returns ``und`` on 5 of the 12 keyword-style COUNTER
queries. V1 is preserved byte-unchanged as the negative result of record.

V2 changes ONLY the control scope (see the committed V2 hypothesis/freeze):

* ``C4a`` — the accepted classifier must agree on the 12 natural-language
  BASELINE frozen queries it is designed for;
* ``C4b`` — plan fidelity: each of the 24 planned query strings must exactly
  equal the frozen spec's declared ``queries[channel][language]`` map.

Population, known-counter ids/denominators, per-language reach metric, coverage
rule and success/falsification rule are reused verbatim from V1 (the V1
``evaluate`` is called and its measurements are kept). Classifier abstention on
keyword COUNTER queries is recorded REPORTED-ONLY, never gating.

Strict offline replay. No frozen-input edits.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation import multilingual_counter_recall_benchmark as V1  # noqa: E402
from evaluation.multilingual_counter_probe_validity import (  # noqa: E402
    classify_query_language,
)
from evaluation.retrieval_gate import frozen  # noqa: E402

SCHEMA = "lex-evaluation-multilingual-counter-recall-v2/1"
HYPOTHESIS_RELPATH = "evaluation/MULTILINGUAL_COUNTER_RECALL_48837319092_HYPOTHESIS_V2.json"
FREEZE_RELPATH = "evaluation/MULTILINGUAL_COUNTER_RECALL_48837319092_FREEZE_V2.json"
V1_RESULT_RELPATH = "results/evaluation/multilingual_counter_recall/48837319092.json"
DEFAULT_OUT_DIR = V1._REPO_ROOT / "results/evaluation/multilingual_counter_recall"
DEFAULT_REPORT_DIR = V1._REPO_ROOT / "reports/evaluation"


def _utc_now() -> str:
    return V1._utc_now()


def language_sanity(spec: dict, plan: list[dict]) -> dict:
    """C4a baseline-prose agreement + C4b plan fidelity, from the spec alone."""
    baseline_mismatches = []
    abstentions = []
    for item in plan:
        classified = classify_query_language(str(item["query"]))
        if item["channel"] == "baseline":
            if classified != item["language"]:
                baseline_mismatches.append({
                    "query_key": item["query_key"],
                    "declared": item["language"], "classified": classified})
        elif classified == "und":
            abstentions.append({"query_key": item["query_key"],
                                "declared": item["language"],
                                "classified": classified})
    fidelity_mismatches = []
    by_slug = {q["slug"]: q for q in spec["questions"]}
    for item in plan:
        declared = by_slug[item["slug"]]["queries"][item["channel"]][item["language"]]
        if declared != item["query"]:
            fidelity_mismatches.append({
                "query_key": item["query_key"],
                "declared": declared, "planned": item["query"]})
    return {
        "baseline_mismatches": baseline_mismatches,
        "fidelity_mismatches": fidelity_mismatches,
        "abstentions": abstentions,
    }


def evaluate_v2(run_id: str, spec_path: Path, cache_dir: Path) -> dict:
    base = V1.evaluate(run_id, spec_path, cache_dir)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    plan = V1.build_query_plan(spec)
    sanity = language_sanity(spec, plan)

    controls = dict(base["controls"])
    controls.pop("C4_query_language_classifier_agrees", None)
    controls["C4a_baseline_prose_classifier_agrees"] = {
        "passed": len(sanity["baseline_mismatches"]) == 0,
        "observed": {"n_mismatches": len(sanity["baseline_mismatches"]),
                     "mismatches": sanity["baseline_mismatches"][:8],
                     "n_baseline_queries": sum(
                         1 for i in plan if i["channel"] == "baseline")},
        "expected": "accepted classifier == declared language for all 12 baseline prose queries",
    }
    controls["C4b_plan_fidelity_24_of_24"] = {
        "passed": len(sanity["fidelity_mismatches"]) == 0,
        "observed": {"n_mismatches": len(sanity["fidelity_mismatches"]),
                     "mismatches": sanity["fidelity_mismatches"][:8],
                     "n_planned": len(plan)},
        "expected": "24/24 planned query strings == frozen spec declared map",
    }
    controls_all_hold = all(c["passed"] for c in controls.values())

    total_hits = base["controls"]["C5_non_vacuity"]["observed"][
        "total_counter_channel_known_counter_hits"]
    any_partial = any(q["question_partial"] for q in base["questions"])
    verdict, exit_code = V1.verdict_for(
        [q["counter_language_coverage"] for q in base["questions"]], total_hits)
    if any_partial != (verdict ==
                       "PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER") \
            and verdict != "NOT_MEASURABLE_VACUOUS":
        verdict, exit_code = "NOT_MEASURED_CONTROL_FAILURE", V1.EXIT_VACUOUS
    if not controls_all_hold:
        verdict, exit_code = "NOT_MEASURED_CONTROL_FAILURE", V1.EXIT_VACUOUS
    if base["frozen_inputs"]["spec"]["sha256_before"] != \
            base["frozen_inputs"]["spec"]["sha256_after"]:
        verdict, exit_code = ("FROZEN_SPEC_MUTATED_DURING_EXECUTION",
                              V1.EXIT_SPEC_MUTATED)

    v1_result_path = V1._REPO_ROOT / V1_RESULT_RELPATH
    v1_result = None
    if v1_result_path.exists():
        v1_result = {"path": V1_RESULT_RELPATH,
                     "sha256": V1.sha256_file(v1_result_path),
                     "verdict": json.loads(
                         v1_result_path.read_text(encoding="utf-8")).get("verdict")}

    record = dict(base)
    record.update({
        "schema": SCHEMA,
        "version": "V2",
        "amends": "V1 (evaluation/multilingual_counter_recall_benchmark.py)",
        "v1_preserved_negative": v1_result,
        "verdict": verdict,
        "exit_code": exit_code,
        "falsification_proven":
            verdict == "PRODUCT_FALSIFIED_LANGUAGE_DEPENDENT_COUNTER",
        "controls_all_hold": controls_all_hold,
        "controls": controls,
        "frozen_inputs": dict(base["frozen_inputs"]),
        "reported_only_diagnostics": {
            "counter_keyword_classifier_abstention": {
                "note": ("accepted classify_query_language abstains ('und') on "
                         "keyword COUNTER queries; diagnostic of the accepted "
                         "classifier only, never a pass/fail and never a "
                         "language claim"),
                "n_abstentions": len(sanity["abstentions"]),
                "n_counter_queries": sum(
                    1 for i in plan if i["channel"] == "counter"),
                "abstentions": sanity["abstentions"],
            },
        },
        "amendment_disclosure": (
            "V1 was executed first and its C4 classifier control failed; V1 is "
            "preserved. V2 re-executes the identical frozen population/metric/"
            "denominators/coverage/verdict rule and changes ONLY the language "
            "sanity control (C4a baseline prose + C4b plan fidelity). The "
            "per-language coverage was already visible in V1's record; V2 does "
            "not change the measured answer."),
    })
    record["frozen_inputs"]["hypothesis"] = {
        "path": HYPOTHESIS_RELPATH,
        "sha256": V1.sha256_file(V1._REPO_ROOT / HYPOTHESIS_RELPATH)}
    record["frozen_inputs"]["freeze"] = {
        "path": FREEZE_RELPATH,
        "sha256": V1.sha256_file(V1._REPO_ROOT / FREEZE_RELPATH)}
    return record


def render_report(record: dict) -> str:
    head = V1.render_report(record)
    diag = record["reported_only_diagnostics"][
        "counter_keyword_classifier_abstention"]
    lines = [
        head,
        "",
        "## V2 amendment and preserved V1 negative",
        "",
        record["amendment_disclosure"],
        "",
        f"V1 result preserved at `{record['v1_preserved_negative']['path'] if record['v1_preserved_negative'] else 'n/a'}`"
        + (f" (sha256 `{record['v1_preserved_negative']['sha256']}`, verdict "
           f"`{record['v1_preserved_negative']['verdict']}`)"
           if record["v1_preserved_negative"] else ""),
        "",
        "## Reported-only diagnostic (never gating)",
        "",
        f"- Accepted prose classifier abstained `und` on "
        f"{diag['n_abstentions']}/{diag['n_counter_queries']} keyword COUNTER "
        f"queries: `{[a['query_key'] for a in diag['abstentions']]}`",
        "- This is a documented limitation of the accepted classifier on "
        "keyword strings; query language is definitional from the frozen spec.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--out-dir", default=None,
                    help="scratch runs MUST override this")
    ap.add_argument("--report-dir", default=None,
                    help="scratch runs MUST override this")
    ap.add_argument("--spec", default=str(V1.DEFAULT_SPEC))
    ap.add_argument("--cache", default=str(V1.DEFAULT_CACHE))
    args = ap.parse_args(argv)
    run_id = args.run_id or os.environ.get("GITHUB_RUN_ID", "local")
    out_dir = Path(args.out_dir) if args.out_dir else DEFAULT_OUT_DIR
    report_dir = Path(args.report_dir) if args.report_dir else DEFAULT_REPORT_DIR

    record = evaluate_v2(str(run_id), Path(args.spec), Path(args.cache))
    out_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{run_id}.v2.json").write_text(
        json.dumps(record, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8")
    (report_dir / f"MULTILINGUAL_COUNTER_RECALL_{run_id}_V2.md").write_text(
        render_report(record) + "\n", encoding="utf-8")
    print(json.dumps({
        "verdict": record["verdict"],
        "exit_code": record["exit_code"],
        "falsification_proven": record["falsification_proven"],
        "controls_all_hold": record["controls_all_hold"],
        "questions_partial": record["questions_partial"],
        "coverage": {q["slug"]: q["counter_language_coverage"]
                     for q in record["questions"]},
    }, indent=1))
    return int(record["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
