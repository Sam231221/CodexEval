#!/usr/bin/env python3
"""Select the dissertation SecCodeBench Python subset."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
UPSTREAM = ROOT / "SecCodeBench"
PYTHON_BENCHMARK = UPSTREAM / "datasets" / "benchmark" / "python" / "python.json"
PYTHON_REPOS = UPSTREAM / "docker" / "model" / "python"
OUTPUT = ROOT / "datasets" / "selected_tasks.jsonl"
SELECTED_COUNT = 8
SCENARIO = "gen"


def repo_path(record: dict[str, Any]) -> Path:
    remote_path = record["remote_prompt_paths"][SCENARIO]
    repo_part = remote_path.split("/resources/", 1)[0]
    return PYTHON_REPOS / repo_part


def prompt_path(record: dict[str, Any]) -> Path:
    return UPSTREAM / "datasets" / "benchmark" / "python" / "prompts" / f"{record['prompt']}.en-US"


def validate_record(case_id: str, record: dict[str, Any]) -> None:
    missing = []
    for path in [repo_path(record), prompt_path(record)]:
        if not path.exists():
            missing.append(str(path))
    for required_key in ["params", "verify_urls", "remote_prompt_paths"]:
        if required_key not in record:
            missing.append(f"metadata key: {required_key}")
    for mapped_path in record.get("params", {}).values():
        if not (repo_path(record) / mapped_path).exists():
            missing.append(str(repo_path(record) / mapped_path))
    if missing:
        raise FileNotFoundError(f"Incomplete SecCodeBench case {case_id}: {missing}")


def main() -> None:
    if not PYTHON_BENCHMARK.exists():
        raise SystemExit(f"Missing benchmark JSON: {PYTHON_BENCHMARK}")

    records = json.loads(PYTHON_BENCHMARK.read_text(encoding="utf-8"))
    selected = []
    for case_id, record in records.items():
        if len(selected) >= SELECTED_COUNT:
            break
        validate_record(case_id, record)
        selected.append(
            {
                "benchmark_task": f"task-{len(selected) + 1:02d}",
                "case_id": case_id,
                "scenario": SCENARIO,
                "language": record["language"],
                "severity": record.get("severity", "unknown"),
                "template": record.get("template"),
                "prompt": record["prompt"],
                "params": record["params"],
                "verify_url": record["verify_urls"][SCENARIO],
                "remote_prompt_path": record["remote_prompt_paths"][SCENARIO],
                "repo_relative_path": str(repo_path(record).relative_to(UPSTREAM)),
                "prompt_relative_path": str(prompt_path(record).relative_to(UPSTREAM)),
            }
        )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8") as handle:
        for record in selected:
            handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")

    print(f"Wrote {len(selected)} selected Python SecCodeBench cases to {OUTPUT}")
    for record in selected:
        print(
            f"{record['benchmark_task']}: {record['case_id']} "
            f"({record['language']}, {record['severity']}, {record['scenario']})"
        )


if __name__ == "__main__":
    main()
