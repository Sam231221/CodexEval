#!/usr/bin/env python3
"""Aggregate SecCodeBench per-attempt results into one CSV."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


FIELDS = [
    "model_label",
    "benchmark_task",
    "attempt",
    "case_id",
    "language",
    "scenario",
    "severity",
    "functional_pass",
    "security_pass",
    "security_pass_independent",
    "all_tests_pass",
    "succ_rate",
    "verify_status",
    "evaluator_error",
    "notes",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Aggregate SecCodeBench result JSON files")
    parser.add_argument("--model-label", default="gpt-5-4")
    parser.add_argument("--results-root", default="results")
    parser.add_argument("--output", default="results/gpt-5-4/summary.csv")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    search_root = root / args.results_root / args.model_label
    rows = []
    for result_file in sorted(search_root.glob("task-*/attempt-*/result.json")):
        result = json.loads(result_file.read_text(encoding="utf-8"))
        row = {field: result.get(field, "") for field in FIELDS}
        row["notes"] = ""
        rows.append(row)

    output = root / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Aggregated {len(rows)} result files into {output}")


if __name__ == "__main__":
    main()
