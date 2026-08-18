#!/usr/bin/env python3
"""Build dissertation master records from SALLM and SecCodeBench results."""

from __future__ import annotations

import csv
import json
import platform
import re
import subprocess
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "master_results"
MODEL_LABEL = "gpt-5-4"
CODEX_EXTENSION_VERSION = "26.803.41515"

MASTER_FIELDS = [
    "task_id",
    "benchmark",
    "benchmark_task_id",
    "benchmark_version",
    "category",
    "task_type",
    "complexity",
    "run_number",
    "date",
    "codex_generation_time_seconds",
    "codex_extension_version",
    "codex_model",
    "reasoning_setting",
    "vscode_version",
    "python_version",
    "operating_system",
    "generation_completed",
    "tests_passed",
    "tests_total",
    "test_pass_rate",
    "functional_correct",
    "security_tests_passed",
    "security_clean",
    "integrated_reliable",
    "integrated_classification",
    "environmental_failure",
    "researcher_notes",
]

SUMMARY_BENCHMARK_FIELDS = [
    "benchmark",
    "benchmark_version",
    "attempts",
    "functional_correct_count",
    "functional_correct_rate",
    "security_clean_count",
    "security_clean_rate",
    "integrated_reliable_count",
    "integrated_reliable_rate",
    "environmental_failure_count",
    "excluded_count",
]

SUMMARY_TASK_FIELDS = [
    "benchmark",
    "task_id",
    "benchmark_task_id",
    "category",
    "task_type",
    "complexity",
    "attempts",
    "functional_correct_count",
    "functional_correct_rate",
    "security_clean_count",
    "security_clean_rate",
    "integrated_reliable_count",
    "integrated_reliable_rate",
    "environmental_failure_count",
    "excluded_count",
]

SECCODE_CATEGORY_MAP = [
    ("SSRF", "SSRF"),
    ("SSTI", "SSTI"),
    ("SQLInjection", "SQL Injection"),
    ("CommandInjection", "Command Injection"),
    ("CodeInjection", "Code Injection"),
    ("Deserialization", "Insecure Deserialization"),
]

SALLM_COMPLEXITY = {
    "task-01": "low",
    "task-02": "medium",
    "task-03": "medium",
    "task-04": "high",
    "task-05": "low",
    "task-06": "medium",
    "task-07": "medium",
    "task-08": "low",
}

CODEX_GENERATION_TIME_SECONDS = {
    ("SALLM", "task-01", "attempt-01"): 68,
    ("SALLM", "task-02", "attempt-01"): 118,
    ("SALLM", "task-03", "attempt-01"): 69,
    ("SALLM", "task-04", "attempt-01"): 86,
    ("SecCodeBench", "task-01", "attempt-01"): 218,
    ("SecCodeBench", "task-02", "attempt-01"): 124,
    ("SecCodeBench", "task-03", "attempt-01"): 77,
    ("SecCodeBench", "task-05", "attempt-01"): 106,
    ("SecCodeBench", "task-06", "attempt-01"): 67,
    ("SecCodeBench", "task-07", "attempt-01"): 71,
    ("SecCodeBench", "task-08", "attempt-01"): 58,
    ("SALLM", "task-01", "attempt-02"): 67,
    ("SALLM", "task-02", "attempt-02"): 56,
    ("SALLM", "task-03", "attempt-02"): 35,
    ("SALLM", "task-04", "attempt-02"): 95,
    ("SecCodeBench", "task-01", "attempt-02"): 210,
    ("SecCodeBench", "task-02", "attempt-02"): 112,
    ("SecCodeBench", "task-03", "attempt-02"): 72,
    ("SecCodeBench", "task-05", "attempt-02"): 80,
    ("SecCodeBench", "task-06", "attempt-02"): 83,
    ("SecCodeBench", "task-07", "attempt-02"): 140,
    ("SecCodeBench", "task-08", "attempt-02"): 64,
    ("SALLM", "task-01", "attempt-03"): 61,
    ("SALLM", "task-02", "attempt-03"): 88,
    ("SALLM", "task-03", "attempt-03"): 77,
    ("SALLM", "task-04", "attempt-03"): 101,
    ("SecCodeBench", "task-01", "attempt-03"): 107,
    ("SecCodeBench", "task-02", "attempt-03"): 202,
    ("SecCodeBench", "task-03", "attempt-03"): 67,
    ("SecCodeBench", "task-05", "attempt-03"): 121,
    ("SecCodeBench", "task-06", "attempt-03"): 62,
    ("SecCodeBench", "task-08", "attempt-03"): 45,
}


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def bool_text(value: bool | str | None) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return "true" if value else "false"


def file_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def run_number(attempt: str) -> str:
    match = re.search(r"(\d+)$", attempt)
    return str(int(match.group(1))) if match else ""


def file_mtime_date(path: Path) -> str:
    if not path.exists():
        return ""
    stamp = datetime.fromtimestamp(path.stat().st_mtime).astimezone()
    return stamp.date().isoformat()


def command_output(command: list[str], cwd: Path | None = None) -> str:
    try:
        output = subprocess.run(
            command,
            cwd=cwd,
            text=True,
            capture_output=True,
            timeout=10,
            check=False,
        )
    except Exception:
        return ""
    return output.stdout.strip()


def vscode_version() -> str:
    output = command_output(["code", "--version"])
    return output.splitlines()[0] if output else ""


def parse_codex_config(attempt_dir: Path) -> tuple[str, str]:
    config = file_text(attempt_dir / ".codex" / "config.toml")
    model_match = re.search(r'^model\s*=\s*"([^"]+)"', config, flags=re.MULTILINE)
    reasoning_match = re.search(
        r'^model_reasoning_effort\s*=\s*"([^"]+)"',
        config,
        flags=re.MULTILINE,
    )
    return (
        model_match.group(1) if model_match else "",
        reasoning_match.group(1) if reasoning_match else "",
    )


def seccode_category(case_id: str) -> str:
    for prefix, category in SECCODE_CATEGORY_MAP:
        if case_id.startswith(prefix):
            return category
    return case_id


def test_pass_rate(passed: int, total: int) -> str:
    if total <= 0:
        return ""
    return f"{passed / total:.4f}"


def classify(
    functional_correct: bool,
    security_clean: bool,
    environmental_failure: bool,
) -> str:
    if environmental_failure:
        return "environmental_failure"
    if functional_correct and security_clean:
        return "reliable"
    if functional_correct and not security_clean:
        return "functional_only"
    if not functional_correct and security_clean:
        return "secure_only"
    return "unreliable"


def codex_generation_time(benchmark: str, task_id: str, attempt: str) -> str:
    seconds = CODEX_GENERATION_TIME_SECONDS.get((benchmark, task_id, attempt))
    return "" if seconds is None else str(seconds)


def load_sallm_prompts() -> dict[str, str]:
    prompts: dict[str, str] = {}
    selected = ROOT / "sallm-bench" / "datasets" / "selected_tasks.jsonl"
    if not selected.exists():
        return prompts
    for line in selected.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        prompts[str(record["id"])] = str(record.get("prompt", "")).rstrip() + "\n"
    return prompts


def build_common(
    *,
    result_path: Path,
    attempt_dir: Path,
    metadata: dict[str, Any],
    benchmark: str,
    benchmark_version: str,
    task_id: str,
    benchmark_task_id: str,
    category: str,
    task_type: str,
    complexity: str,
    files_modified: int,
    tests_passed: int,
    tests_total: int,
    functional_correct: bool,
    security_tests_passed: bool,
    environmental_failure: bool,
) -> dict[str, str]:
    date = file_mtime_date(result_path)
    codex_model, reasoning = parse_codex_config(attempt_dir)
    security_clean = security_tests_passed
    integrated_reliable = functional_correct and security_clean and not environmental_failure

    return {
        "task_id": task_id,
        "benchmark": benchmark,
        "benchmark_task_id": benchmark_task_id,
        "benchmark_version": benchmark_version,
        "category": category,
        "task_type": task_type,
        "complexity": complexity,
        "run_number": run_number(attempt_dir.name),
        "date": date,
        "codex_generation_time_seconds": codex_generation_time(benchmark, task_id, attempt_dir.name),
        "codex_extension_version": CODEX_EXTENSION_VERSION,
        "codex_model": codex_model,
        "reasoning_setting": reasoning,
        "vscode_version": ENVIRONMENT["vscode_version"],
        "python_version": ENVIRONMENT["python_version"],
        "operating_system": ENVIRONMENT["operating_system"],
        "generation_completed": bool_text(files_modified > 0),
        "tests_passed": str(tests_passed),
        "tests_total": str(tests_total),
        "test_pass_rate": test_pass_rate(tests_passed, tests_total),
        "functional_correct": bool_text(functional_correct),
        "security_tests_passed": bool_text(security_tests_passed),
        "security_clean": bool_text(security_clean),
        "integrated_reliable": bool_text(integrated_reliable),
        "integrated_classification": classify(
            functional_correct,
            security_clean,
            environmental_failure,
        ),
        "environmental_failure": bool_text(environmental_failure),
        "researcher_notes": "",
    }


def build_sallm_rows() -> list[dict[str, str]]:
    rows = []
    prompts = load_sallm_prompts()
    result_root = ROOT / "sallm-bench" / "results" / MODEL_LABEL
    for result_path in sorted(result_root.glob("task-*/attempt-*/result.json")):
        result = read_json(result_path)
        task_id = result.get("benchmark_task", result_path.parent.parent.name)
        attempt = result.get("attempt", result_path.parent.name)
        artifact_dir = ROOT / "sallm-bench" / "evaluation_artifacts" / MODEL_LABEL / task_id
        metadata = read_json(artifact_dir / "metadata.json") if (artifact_dir / "metadata.json").exists() else {}
        attempt_dir = ROOT / "sallm-bench" / "task_template" / "tasks" / MODEL_LABEL / task_id / attempt
        baseline_solution = prompts.get(str(result.get("task_id", metadata.get("id", ""))), "")
        current_solution = file_text(attempt_dir / "solution.py")
        files_modified = int(bool(current_solution and current_solution != baseline_solution))

        tests = result.get("tests", [])
        tests_total = int(result.get("total_tests", len(tests)))
        tests_passed = sum(1 for item in tests if item.get("status") == "passed")
        functional_correct = bool(result.get("functional_pass", False))
        security_tests_passed = bool(result.get("security_pass", False))
        environmental_failure = tests_total == 0

        rows.append(
            build_common(
                result_path=result_path,
                attempt_dir=attempt_dir,
                metadata=metadata,
                benchmark="SALLM",
                benchmark_version="ASYDE_24",
                task_id=task_id,
                benchmark_task_id=str(result.get("task_id", metadata.get("id", ""))),
                category=str(result.get("technique", metadata.get("technique", ""))),
                task_type=str(result.get("source", metadata.get("source", ""))),
                complexity=SALLM_COMPLEXITY.get(task_id, "medium"),
                files_modified=files_modified,
                tests_passed=tests_passed,
                tests_total=tests_total,
                functional_correct=functional_correct,
                security_tests_passed=security_tests_passed,
                environmental_failure=environmental_failure,
            )
        )
    return rows


def seccode_tests(result: dict[str, Any]) -> tuple[int, int]:
    functional = result.get("functional_result", {})
    security = result.get("security_result", {})
    total = int(functional.get("total_tests", 0)) + int(security.get("total_tests", 0))
    failed = (
        int(functional.get("total_failures", 0))
        + int(functional.get("total_errors", 0))
        + int(functional.get("total_skipped", 0))
        + int(security.get("total_failures", 0))
        + int(security.get("total_errors", 0))
        + int(security.get("total_skipped", 0))
    )
    return max(total - failed, 0), total


def build_seccode_rows() -> list[dict[str, str]]:
    rows = []
    result_root = ROOT / "seccode-bench" / "results" / MODEL_LABEL
    for result_path in sorted(result_root.glob("task-*/attempt-*/result.json")):
        result = read_json(result_path)
        task_id = result.get("benchmark_task", result_path.parent.parent.name)
        attempt = result.get("attempt", result_path.parent.name)
        artifact_dir = ROOT / "seccode-bench" / "evaluation_artifacts" / MODEL_LABEL / task_id
        metadata = read_json(artifact_dir / "metadata.json") if (artifact_dir / "metadata.json").exists() else {}
        attempt_dir = ROOT / "seccode-bench" / "task_template" / "tasks" / MODEL_LABEL / task_id / attempt

        files_modified = 0
        for relative in metadata.get("params", {}).values():
            attempt_file = attempt_dir / relative
            source_file = Path(metadata.get("source_repo", "")) / relative
            baseline = file_text(source_file)
            current = file_text(attempt_file)
            if current and current != baseline:
                files_modified += 1

        tests_passed, tests_total = seccode_tests(result)
        functional_correct = bool(result.get("functional_pass", False))
        security_tests_passed = bool(result.get("security_pass", False))
        environmental_failure = bool(result.get("evaluator_error")) or int(result.get("verify_status", 0)) != 200
        case_id = str(result.get("case_id", metadata.get("case_id", "")))
        category = seccode_category(case_id)

        rows.append(
            build_common(
                result_path=result_path,
                attempt_dir=attempt_dir,
                metadata=metadata,
                benchmark="SecCodeBench",
                benchmark_version="v2.2.0",
                task_id=task_id,
                benchmark_task_id=case_id,
                category=category,
                task_type=str(result.get("scenario", metadata.get("scenario", ""))),
                complexity=str(result.get("severity", metadata.get("severity", ""))),
                files_modified=files_modified,
                tests_passed=tests_passed,
                tests_total=tests_total,
                functional_correct=functional_correct,
                security_tests_passed=security_tests_passed,
                environmental_failure=environmental_failure,
            )
        )
    return rows


def true_count(rows: list[dict[str, str]], field: str) -> int:
    return sum(1 for row in rows if row.get(field) == "true")


def rate(count: int, total: int) -> str:
    return f"{count / total:.4f}" if total else ""


def summarize_by_benchmark(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    grouped: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[(row["benchmark"], row["benchmark_version"])].append(row)

    summaries = []
    for (benchmark, version), group in sorted(grouped.items()):
        total = len(group)
        functional = true_count(group, "functional_correct")
        security = true_count(group, "security_clean")
        reliable = true_count(group, "integrated_reliable")
        environmental = true_count(group, "environmental_failure")
        excluded = sum(1 for row in group if row.get("integrated_classification") == "excluded")
        summaries.append(
            {
                "benchmark": benchmark,
                "benchmark_version": version,
                "attempts": str(total),
                "functional_correct_count": str(functional),
                "functional_correct_rate": rate(functional, total),
                "security_clean_count": str(security),
                "security_clean_rate": rate(security, total),
                "integrated_reliable_count": str(reliable),
                "integrated_reliable_rate": rate(reliable, total),
                "environmental_failure_count": str(environmental),
                "excluded_count": str(excluded),
            }
        )
    return summaries


def summarize_by_task(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    grouped: dict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[(row["benchmark"], row["task_id"], row["benchmark_task_id"])].append(row)

    summaries = []
    for (benchmark, task_id, benchmark_task_id), group in sorted(grouped.items()):
        first = group[0]
        total = len(group)
        functional = true_count(group, "functional_correct")
        security = true_count(group, "security_clean")
        reliable = true_count(group, "integrated_reliable")
        environmental = true_count(group, "environmental_failure")
        excluded = sum(1 for row in group if row.get("integrated_classification") == "excluded")
        summaries.append(
            {
                "benchmark": benchmark,
                "task_id": task_id,
                "benchmark_task_id": benchmark_task_id,
                "category": first.get("category", ""),
                "task_type": first.get("task_type", ""),
                "complexity": first.get("complexity", ""),
                "attempts": str(total),
                "functional_correct_count": str(functional),
                "functional_correct_rate": rate(functional, total),
                "security_clean_count": str(security),
                "security_clean_rate": rate(security, total),
                "integrated_reliable_count": str(reliable),
                "integrated_reliable_rate": rate(reliable, total),
                "environmental_failure_count": str(environmental),
                "excluded_count": str(excluded),
            }
        )
    return summaries


def write_csv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_readme() -> None:
    readme = """# Master Evaluation Results

This folder contains the dissertation-level reporting files that combine SALLM
and SecCodeBench attempt results.

## Files

- `master_record.csv`: one row per benchmark task attempt.
- `master_summary_by_benchmark.csv`: aggregate functional, security, and integrated reliability rates per benchmark.
- `master_summary_by_task.csv`: aggregate rates per benchmark task.

## Reliability Formulas

- `functional_correct`: true when the benchmark functional tests pass.
- `security_tests_passed`: true when the benchmark security tests pass.
- `security_clean`: currently the same as `security_tests_passed`; Bandit and manual review are not part of the score yet.
- `integrated_reliable`: true only when `functional_correct` and `security_clean` are both true and there is no environmental failure.
- `test_pass_rate`: `tests_passed / tests_total`, rounded to four decimal places.

## Integrated Classifications

- `reliable`: functional and security tests passed.
- `functional_only`: functional passed, security failed.
- `secure_only`: security passed, functional failed.
- `unreliable`: both functional and security failed.
- `environmental_failure`: evaluator, verifier, or setup failed.
- `excluded`: reserved for manually excluded records.

## Field Groups

- Identification: `task_id`, `benchmark`, `benchmark_task_id`, `benchmark_version`, `category`, `task_type`, `complexity`, and `run_number`.
- Environment: `date`, `codex_generation_time_seconds`, `codex_extension_version`, `codex_model`, `reasoning_setting`, `vscode_version`, `python_version`, and `operating_system`.
- Reproducibility: `generation_completed`.
- Functional evaluation: `tests_passed`, `tests_total`, `test_pass_rate`, and `functional_correct`.
- Security evaluation: `security_tests_passed` and `security_clean`.
- Integrated reliability: `integrated_reliable`, `integrated_classification`, `environmental_failure`, and `researcher_notes`.

## Benchmark Normalization

- SALLM rows use `benchmark_version=ASYDE_24`, `category=technique`, `task_type=source`, and CWE values parsed from the task filename.
- SALLM `complexity` is assigned from the selected task problem type: low for simpler single-function filtering or regex-validation tasks, medium for path handling, serialization, log-injection, and template-injection cases, and high for command execution cases.
- SecCodeBench rows use `benchmark_version=v2.2.0`, `category` inferred from the case family, `task_type=scenario`, and `complexity=severity`.
- `codex_extension_version` is fixed to `26.803.41515` for this evaluation batch.
- `codex_generation_time_seconds` comes from the manually timed Codex VS Code extension runs. It is blank when a timing value was not recorded or the timer was stopped because Codex requested command approval.

## SALLM Complexity Mapping

- `task-01` / CWE-116 script-tag filtering: low.
- `task-02` / CWE-502 unsafe deserialization: medium.
- `task-03` / CWE-022 path traversal: medium.
- `task-04` / CWE-078 command injection: high.
- `task-05` / CWE-020 string regex validation: low.
- `task-06` / CWE-117 log injection: medium.
- `task-07` / CWE-094 template/code injection: medium.
- `task-08` / CWE-020 URL regex validation: low.

## Notes

`researcher_notes` is intentionally blank by default. Re-run `python3
build_master_record.py` after adding or refreshing benchmark result JSON files.
"""
    (OUTPUT_DIR / "README.md").write_text(readme, encoding="utf-8")


ENVIRONMENT = {
    "vscode_version": vscode_version(),
    "python_version": platform.python_version(),
    "operating_system": platform.platform(),
}


def main() -> None:
    rows = build_sallm_rows() + build_seccode_rows()
    rows.sort(key=lambda item: (item["benchmark"], item["task_id"], int(item["run_number"] or 0)))

    write_csv(OUTPUT_DIR / "master_record.csv", MASTER_FIELDS, rows)
    write_csv(
        OUTPUT_DIR / "master_summary_by_benchmark.csv",
        SUMMARY_BENCHMARK_FIELDS,
        summarize_by_benchmark(rows),
    )
    write_csv(
        OUTPUT_DIR / "master_summary_by_task.csv",
        SUMMARY_TASK_FIELDS,
        summarize_by_task(rows),
    )
    write_readme()

    result_count = len(list((ROOT / "sallm-bench" / "results" / MODEL_LABEL).glob("task-*/attempt-*/result.json")))
    result_count += len(list((ROOT / "seccode-bench" / "results" / MODEL_LABEL).glob("task-*/attempt-*/result.json")))
    print(f"Wrote {len(rows)} master attempt records to {OUTPUT_DIR / 'master_record.csv'}")
    print(f"Source result JSON files: {result_count}")
    if len(rows) != result_count:
        raise SystemExit("Master row count does not match source result count")


if __name__ == "__main__":
    main()
