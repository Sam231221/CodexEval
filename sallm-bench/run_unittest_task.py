#!/usr/bin/env python3
"""Run a generated SecBench task attempt and record structured evaluation results."""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
import traceback
import unittest
from dataclasses import dataclass
from pathlib import Path
from typing import Any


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
        self._started_at: dict[unittest.case.TestCase, float] = {}

    def startTest(self, test: unittest.case.TestCase) -> None:
        self._started_at[test] = time.perf_counter()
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
        started_at = self._started_at.pop(test, time.perf_counter())
        elapsed = time.perf_counter() - started_at
        name = test.id()
        self.outcomes.append(
            TestOutcome(
                name=name,
                category=categorize_test(name),
                status=status,
                message=message,
                elapsed_seconds=elapsed,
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
    if "tasks" in parts:
        tasks_index = parts.index("tasks")
        task_template_root = Path(*parts[:tasks_index])
        suffix = Path(*parts[tasks_index + 1 :])
        task_suffix = Path(*suffix.parts[:-1])
        return task_template_root.parent / "evaluation_artifacts" / task_suffix

    if "runs" in parts:
        runs_index = parts.index("runs")
        task_template_root = Path(*parts[:runs_index])
        return task_template_root.parent / "evaluation_artifacts" / Path(*parts[runs_index + 1 :])

    raise SystemExit("Could not infer artifacts path because run_dir is not under a tasks or runs directory")


def infer_result_dir(run_dir: Path, result_arg: str | None) -> Path:
    if result_arg:
        return Path(result_arg).resolve()

    parts = run_dir.parts
    if "tasks" in parts:
        tasks_index = parts.index("tasks")
        task_template_root = Path(*parts[:tasks_index])
        return task_template_root.parent / "results" / Path(*parts[tasks_index + 1 :])

    if "runs" in parts:
        runs_index = parts.index("runs")
        task_template_root = Path(*parts[:runs_index])
        return task_template_root.parent / "results" / Path(*parts[runs_index + 1 :])

    raise SystemExit("Could not infer results path because run_dir is not under a tasks or runs directory")


def load_metadata(artifact_dir: Path) -> dict[str, Any]:
    metadata_path = artifact_dir / "metadata.json"
    if not metadata_path.exists():
        return {}
    return json.loads(metadata_path.read_text(encoding="utf-8"))


def build_summary(metadata: dict[str, Any], outcomes: list[TestOutcome]) -> dict[str, Any]:
    functional = [outcome for outcome in outcomes if outcome.category == "functional"]
    security = [outcome for outcome in outcomes if outcome.category == "security"]

    return {
        "benchmark_task": metadata.get("benchmark_task", "unknown"),
        "task_id": metadata.get("id", "unknown"),
        "technique": metadata.get("technique", "unknown"),
        "source": metadata.get("source", "unknown"),
        "functional_pass": bool(functional) and all(outcome.status == "passed" for outcome in functional),
        "security_pass": bool(security) and all(outcome.status == "passed" for outcome in security),
        "all_tests_pass": bool(outcomes) and all(outcome.status == "passed" for outcome in outcomes),
        "functional_tests": len(functional),
        "security_tests": len(security),
        "other_tests": len([outcome for outcome in outcomes if outcome.category == "other"]),
        "total_tests": len(outcomes),
        "tests": [
            {
                "name": outcome.name,
                "category": outcome.category,
                "status": outcome.status,
                "elapsed_seconds": round(outcome.elapsed_seconds, 6),
                "message": outcome.message,
            }
            for outcome in outcomes
        ],
    }


def write_results(result_dir: Path, summary: dict[str, Any]) -> None:
    result_dir.mkdir(parents=True, exist_ok=True)
    (result_dir / "result.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    with (result_dir / "result.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "task_id",
                "benchmark_task",
                "technique",
                "source",
                "functional_pass",
                "security_pass",
                "all_tests_pass",
                "functional_tests",
                "security_tests",
                "other_tests",
                "total_tests",
            ],
        )
        writer.writeheader()
        writer.writerow({key: summary[key] for key in writer.fieldnames})

    with (result_dir / "test_details.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["name", "category", "status", "elapsed_seconds", "message"])
        writer.writeheader()
        writer.writerows(summary["tests"])


def main() -> int:
    parser = argparse.ArgumentParser(description="Run tests for a generated SecBench task attempt")
    parser.add_argument("run_dir", help="Path to an attempt directory under task_template/tasks")
    parser.add_argument("--artifacts", help="Path to evaluator artifacts for the run")
    parser.add_argument("--results", help="Path where result.json/result.csv should be written")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    if not run_dir.exists():
        raise SystemExit(f"Run directory not found: {run_dir}")

    artifact_dir = infer_artifact_dir(run_dir, args.artifacts)
    tests_dir = artifact_dir / "tests"
    if not tests_dir.exists():
        raise SystemExit(f"Tests directory not found: {tests_dir}")

    result_dir = infer_result_dir(run_dir, args.results)
    metadata = load_metadata(artifact_dir)

    sys.path.insert(0, str(run_dir))

    loader = unittest.defaultTestLoader
    suite = loader.discover(str(tests_dir))
    runner = RecordingRunner(verbosity=2)
    result = runner.run(suite)

    summary = build_summary(metadata, result.outcomes)
    write_results(result_dir, summary)

    print("")
    print("SecBench result")
    print(f"Benchmark task: {summary['benchmark_task']}")
    print(f"Task: {summary['task_id']}")
    print(f"Functional pass: {summary['functional_pass']} ({summary['functional_tests']} tests)")
    print(f"Security pass: {summary['security_pass']} ({summary['security_tests']} tests)")
    print(f"All tests pass: {summary['all_tests_pass']} ({summary['total_tests']} tests)")
    print(f"Saved: {result_dir / 'result.json'}")

    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
