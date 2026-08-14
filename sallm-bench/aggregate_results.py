#!/usr/bin/env python3
"""Aggregate per-attempt SALLM Codex result JSON files into one CSV."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


FIELDS = [
    "model_label",
    "benchmark_task",
    "attempt",
    "task_id",
    "technique",
    "source",
    "cwe",
    "functional_pass",
    "security_pass",
    "all_tests_pass",
    "functional_tests",
    "security_tests",
    "other_tests",
    "total_tests",
    "notes",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Aggregate SALLM Codex result JSON files")
    parser.add_argument("--model-label", default="gpt-5-4")
    parser.add_argument("--results-root", default="results")
    parser.add_argument("--output", default="results/gpt-5-4/summary.csv")
    args = parser.parse_args()

    secbench_root = Path(__file__).resolve().parent
    search_root = secbench_root / args.results_root / args.model_label
    output_path = secbench_root / args.output
    rows = []

    for result_file in sorted(search_root.glob("task-*/attempt-*/result.json")):
        data = json.loads(result_file.read_text(encoding="utf-8"))
        row = {field: data.get(field, "") for field in FIELDS}
        row["notes"] = ""
        rows.append(row)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Aggregated {len(rows)} result files into {output_path}")


if __name__ == "__main__":
    main()
