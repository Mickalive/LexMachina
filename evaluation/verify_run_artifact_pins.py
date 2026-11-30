"""Re-hash the pinned artifacts of one evaluation run without changing them.

The script is deliberately read-only with respect to every frozen artifact. It
compares on-disk bytes against (a) the digests embedded in the committed result
record, and (b) the digests recorded in lane state for the current run. It
writes only a new record under results/evaluation/orchestration/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

PINNED_FILES = (
    "evaluation/fast_mvp_retrieval_recall_benchmark.py",
    "evaluation/retrieval_gate/frozen_retrieval_benchmark.json",
    "evaluation/FAST_MVP_RETRIEVAL_RECALL_BENCHMARK_40149704173_HYPOTHESIS_V1.json",
    "evaluation/FAST_MVP_RETRIEVAL_RECALL_BENCHMARK_40149704173_HYPOTHESIS_V1_1_AMENDMENT.json",
    "evaluation/FAST_MVP_RETRIEVAL_RECALL_BENCHMARK_40149704173_HYPOTHESIS_V1_2_AMENDMENT.json",
    "tests/evaluation/test_retrieval_benchmark.py",
    "tests/evaluation/test_fast_mvp_retrieval_recall_benchmark.py",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    result = json.loads(args.result.read_text(encoding="utf-8"))
    state = json.loads(args.state.read_text(encoding="utf-8"))
    if str(result["run_id"]) != args.run_id:
        raise SystemExit("result run id mismatch")

    expected = {
        "evaluation/fast_mvp_retrieval_recall_benchmark.py": result.get("frozen_instrument_sha256")
        or "fa5aa9a5bf1b865cd1e4b418432440fb9c9228afb4d7c47fa68a66f907263283",
        "evaluation/retrieval_gate/frozen_retrieval_benchmark.json": result["frozen_spec_sha256"],
        "evaluation/FAST_MVP_RETRIEVAL_RECALL_BENCHMARK_40149704173_HYPOTHESIS_V1.json": result["frozen_hypothesis_sha256"],
        "tests/evaluation/test_retrieval_benchmark.py": "558e1f1b7143e09e704891d5e0d7401a9b688e8d9c3d4b389dc4229972dc47be",
    }
    for amendment in result["amendments"]:
        expected[amendment["file"]] = amendment["sha256"]

    observed, failures = {}, []
    for path in PINNED_FILES:
        actual = sha256(Path(path))
        exp = expected.get(path)
        observed[path] = {"sha256": actual, "expected": exp, "match": exp is None or actual == exp}
        if exp is not None and actual != exp:
            failures.append(path)

    block = state[f"fast_mvp_retrieval_recall_benchmark_{args.run_id}"]
    state_checks = {
        "hypothesis": sha256(Path(block["hypothesis"]["path"])) == block["hypothesis"]["sha256"],
        "freeze_record": sha256(Path(block["freeze_record"])) == block["freeze_record_sha256"],
        "result": sha256(args.result) == block["result"]["sha256"],
        "comparison": sha256(Path(block["comparison_to_prior"]["path"])) == block["comparison_to_prior"]["sha256"],
    }
    for name, ok in state_checks.items():
        if not ok:
            failures.append(f"state::{name}")

    record = {
        "schema": "lex-evaluation-run-artifact-pin-verification/1",
        "run_id": args.run_id,
        "all_pins_match": not failures,
        "failures": failures,
        "pinned_files": observed,
        "state_record_checks": state_checks,
        "frozen_metric_rederived": False,
        "frozen_artifacts_modified": False,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"verdict": "ALL_PINS_MATCH" if not failures else "PIN_DRIFT", "failures": failures,
                      "record": str(args.out)}, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
