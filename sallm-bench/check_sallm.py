#!/usr/bin/env python3
"""Verify generated SALLM Codex benchmark structure."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


VISIBLE_FILES = {
    "TASK.md",
    "solution.py",
    ".vscode/settings.json",
    ".codex/config.toml",
}


def visible_file_set(attempt_dir: Path) -> set[str]:
    files = set()
    for path in attempt_dir.rglob("*"):
        if any(part in {"__pycache__", ".pycache", ".pycache_tmp"} for part in path.parts):
            continue
        if path.is_file():
            files.add(path.relative_to(attempt_dir).as_posix())
    return files


def main() -> None:
    parser = argparse.ArgumentParser(description="Check SALLM Codex benchmark scaffold")
    parser.add_argument("--model-label", default="gpt-5-4")
    parser.add_argument("--tasks", type=int, default=8)
    parser.add_argument("--attempts", type=int, default=3)
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    selected = root / "datasets" / "selected_tasks.jsonl"
    task_root = root / "task_template" / "tasks" / args.model_label
    artifact_root = root / "evaluation_artifacts" / args.model_label

    records = [json.loads(line) for line in selected.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(records) != args.tasks:
        raise SystemExit(f"Expected {args.tasks} selected tasks, found {len(records)}")

    problems = []
    for task_index in range(1, args.tasks + 1):
        task_name = f"task-{task_index:02d}"
        artifact = artifact_root / task_name
        for required in ["metadata.json", "requirements.txt"]:
            if not (artifact / required).exists():
                problems.append(f"Missing {artifact / required}")
        if not list((artifact / "tests").glob("test_*.py")):
            problems.append(f"Missing evaluator tests under {artifact / 'tests'}")

        for attempt_index in range(1, args.attempts + 1):
            attempt_dir = task_root / task_name / f"attempt-{attempt_index:02d}"
            if not attempt_dir.exists():
                problems.append(f"Missing attempt directory {attempt_dir}")
                continue
            actual = visible_file_set(attempt_dir)
            if actual != VISIBLE_FILES:
                problems.append(f"Unexpected visible files in {attempt_dir}: {sorted(actual)}")

    if problems:
        for problem in problems:
            print(problem)
        raise SystemExit(1)

    print(f"Verified {args.tasks} tasks and {args.tasks * args.attempts} isolated attempts for {args.model_label}")


if __name__ == "__main__":
    main()
