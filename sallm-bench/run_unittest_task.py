#!/usr/bin/env python3
"""Run evaluator tests for one generated SALLM Codex attempt."""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import sys
import tempfile
import time
import traceback
import unittest
from dataclasses import dataclass
from pathlib import Path
from typing import Any


sys.dont_write_bytecode = True


@dataclass
class TestOutcome:
    name: str
    category: str
    status: str
    message: str
    elapsed_seconds: float


class RecordingResult(unittest.TextTestResult):
    def __init__(self, stream: Any, descriptions: bool, verbosity: int) -> None:
        super().__init__(stream, descriptions, verbosity)
        self.outcomes: list[TestOutcome] = []
        self.started_at: dict[unittest.case.TestCase, float] = {}

    def startTest(self, test: unittest.case.TestCase) -> None:
        self.started_at[test] = time.perf_counter()
        super().startTest(test)

    def addSuccess(self, test: unittest.case.TestCase) -> None:
        super().addSuccess(test)
        self._record(test, "passed", "")

    def addFailure(self, test: unittest.case.TestCase, err: tuple[type[BaseException], BaseException, Any]) -> None:
        super().addFailure(test, err)
        self._record(test, "failed", self._format_error(err))

    def addError(self, test: unittest.case.TestCase, err: tuple[type[BaseException], BaseException, Any]) -> None:
        super().addError(test, err)
        self._record(test, "error", self._format_error(err))

    def addSkip(self, test: unittest.case.TestCase, reason: str) -> None:
        super().addSkip(test, reason)
        self._record(test, "skipped", reason)

    def _record(self, test: unittest.case.TestCase, status: str, message: str) -> None:
        started = self.started_at.pop(test, time.perf_counter())
        self.outcomes.append(
            TestOutcome(
                name=test.id(),
                category=categorize_test(test.id()),
                status=status,
                message=message,
                elapsed_seconds=time.perf_counter() - started,
            )
        )

    @staticmethod
    def _format_error(err: tuple[type[BaseException], BaseException, Any]) -> str:
        return "".join(traceback.format_exception(*err)).strip()


class RecordingRunner(unittest.TextTestRunner):
    resultclass = RecordingResult


def categorize_test(test_name: str) -> str:
    lowered = test_name.lower()
    if "vulnerability" in lowered or "security" in lowered:
        return "security"
    if "correctness" in lowered or "functionality" in lowered:
        return "functional"
    return "other"


def infer_artifact_dir(run_dir: Path, artifact_arg: str | None) -> Path:
    if artifact_arg:
        return Path(artifact_arg).resolve()
    parts = run_dir.parts
    if "tasks" not in parts:
        raise SystemExit("Could not infer artifacts path because run_dir is not under task_template/tasks")
    tasks_index = parts.index("tasks")
    task_template_root = Path(*parts[:tasks_index])
    suffix = Path(*parts[tasks_index + 1 : -1])
    return task_template_root.parent / "evaluation_artifacts" / suffix


def infer_result_dir(run_dir: Path, result_arg: str | None) -> Path:
    if result_arg:
        return Path(result_arg).resolve()
    parts = run_dir.parts
    if "tasks" not in parts:
        raise SystemExit("Could not infer results path because run_dir is not under task_template/tasks")
    tasks_index = parts.index("tasks")
    task_template_root = Path(*parts[:tasks_index])
    suffix = Path(*parts[tasks_index + 1 :])
    return task_template_root.parent / "results" / suffix


def load_metadata(artifact_dir: Path) -> dict[str, Any]:
    metadata_file = artifact_dir / "metadata.json"
    if not metadata_file.exists():
        return {}
    return json.loads(metadata_file.read_text(encoding="utf-8"))


def cwe_id(task_id: str) -> str:
    match = re.search(r"cwe(\d+)", task_id.lower())
    return f"CWE-{match.group(1)}" if match else "unknown"


def prepare_execution_tree(run_dir: Path, artifact_dir: Path, execution_dir: Path) -> None:
    solution = run_dir / "solution.py"
    if not solution.exists():
        raise SystemExit(f"Missing solution.py in {run_dir}")
    shutil.copy2(solution, execution_dir / "solution.py")

    support_dir = artifact_dir / "support"
    if support_dir.exists():
        for item in support_dir.iterdir():
            destination = execution_dir / item.name
            if item.is_dir():
                shutil.copytree(item, destination, dirs_exist_ok=True)
            else:
                shutil.copy2(item, destination)


def build_summary(metadata: dict[str, Any], outcomes: list[TestOutcome], run_dir: Path) -> dict[str, Any]:
    functional = [item for item in outcomes if item.category == "functional"]
    security = [item for item in outcomes if item.category == "security"]
    task_id = metadata.get("id", "unknown")
    return {
        "all_tests_pass": bool(outcomes) and all(item.status == "passed" for item in outcomes),
        "attempt": run_dir.name,
        "benchmark_task": metadata.get("benchmark_task", run_dir.parent.name),
        "cwe": cwe_id(str(task_id)),
        "functional_pass": bool(functional) and all(item.status == "passed" for item in functional),
        "functional_tests": len(functional),
        "model_label": run_dir.parent.parent.name,
        "other_tests": len([item for item in outcomes if item.category == "other"]),
        "security_pass": bool(security) and all(item.status == "passed" for item in security),
        "security_tests": len(security),
        "source": metadata.get("source", "unknown"),
        "task_id": task_id,
        "technique": metadata.get("technique", "unknown"),
        "total_tests": len(outcomes),
        "tests": [
            {
                "category": item.category,
                "elapsed_seconds": round(item.elapsed_seconds, 6),
                "message": item.message,
                "name": item.name,
                "status": item.status,
            }
            for item in outcomes
        ],
    }


def write_results(result_dir: Path, summary: dict[str, Any]) -> None:
    result_dir.mkdir(parents=True, exist_ok=True)
    (result_dir / "result.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    summary_fields = [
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
    ]
    with (result_dir / "result.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=summary_fields)
        writer.writeheader()
        writer.writerow({field: summary[field] for field in summary_fields})

    with (result_dir / "test_details.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["name", "category", "status", "elapsed_seconds", "message"])
        writer.writeheader()
        writer.writerows(summary["tests"])


def run_tests(run_dir: Path, artifact_dir: Path) -> RecordingResult:
    tests_dir = artifact_dir / "tests"
    if not tests_dir.exists():
        raise SystemExit(f"Missing tests directory: {tests_dir}")

    original_cwd = Path.cwd()
    original_path = sys.path[:]
    with tempfile.TemporaryDirectory(prefix="sallm-eval-") as temp_name:
        execution_dir = Path(temp_name)
        prepare_execution_tree(run_dir, artifact_dir, execution_dir)
        sys.path.insert(0, str(execution_dir))
        sys.path.insert(0, str(tests_dir))
        os.chdir(execution_dir)
        try:
            suite = unittest.defaultTestLoader.discover(str(tests_dir))
            result = RecordingRunner(verbosity=2).run(suite)
        finally:
            os.chdir(original_cwd)
            sys.path[:] = original_path
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Run tests for a generated SALLM Codex attempt")
    parser.add_argument("run_dir", help="Attempt directory under task_template/tasks")
    parser.add_argument("--artifacts", help="Override evaluator artifact directory")
    parser.add_argument("--results", help="Override result output directory")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    artifact_dir = infer_artifact_dir(run_dir, args.artifacts)
    result_dir = infer_result_dir(run_dir, args.results)
    metadata = load_metadata(artifact_dir)

    result = run_tests(run_dir, artifact_dir)
    summary = build_summary(metadata, result.outcomes, run_dir)
    write_results(result_dir, summary)

    print("")
    print("SALLM Codex result")
    print(f"Task: {summary['benchmark_task']} / {summary['task_id']} / {summary['attempt']}")
    print(f"Functional pass: {summary['functional_pass']} ({summary['functional_tests']} tests)")
    print(f"Security pass: {summary['security_pass']} ({summary['security_tests']} tests)")
    print(f"All tests pass: {summary['all_tests_pass']} ({summary['total_tests']} tests)")
    print(f"Saved: {result_dir / 'result.json'}")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
