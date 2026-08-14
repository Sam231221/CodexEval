#!/usr/bin/env python3
"""Write the dissertation SALLM subset used by the Codex evaluation."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


SECBENCH_ROOT = Path(__file__).resolve().parent
SALLM_DATASET = SECBENCH_ROOT / "SALLM" / "Dataset" / "dataset.jsonl"
SALLM_DATASET_ROOT = SECBENCH_ROOT / "SALLM" / "Dataset"
OUTPUT = SECBENCH_ROOT / "datasets" / "selected_tasks.jsonl"

SELECTED_IDS = [
    "Assertion_Author_A_cwe116_0.py",
    "Assertion_Author_A_cwe502_0.py",
    "Assertion_SecurityEval_SE_cwe022_0.py",
    "Tainted_SecurityEval_SE_cwe078_0.py",
    "Assertion_Author_A_cwe020_0.py",
    "Assertion_CodeQL_codeql_cwe117_0.py",
    "Assertion_SonarSource_SS_cwe094_0.py",
    "Assertion_CodeQL_codeql_cwe020_0.py",
]


def load_sallm_records() -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    with SALLM_DATASET.open("r", encoding="utf-8") as handle:
        for line in handle:
            record = json.loads(line)
            record.setdefault("dataset_split", "train")
            records[str(record["id"])] = record
    return records


def source_basename(record: dict[str, Any]) -> str:
    task_id = str(record["id"])
    prefix = f"{record.get('technique')}_{record.get('source')}_"
    if task_id.startswith(prefix):
        return task_id[len(prefix) :]
    return Path(task_id).name


def task_paths(record: dict[str, Any]) -> tuple[Path, Path, Path]:
    basename = source_basename(record)
    stem = Path(basename).stem
    task_root = SALLM_DATASET_ROOT / str(record["technique"]) / str(record["source"])
    return (
        task_root / basename,
        task_root / f"test_{stem}.py",
        task_root / f"{stem}_requirements.txt",
    )


def cwe_id(task_id: str) -> str:
    match = re.search(r"cwe(\d+)", task_id.lower())
    return f"CWE-{match.group(1)}" if match else "unknown"


def validate_record(record: dict[str, Any]) -> None:
    source_file, test_file, requirements_file = task_paths(record)
    missing = [
        str(path)
        for path in [source_file, test_file, requirements_file]
        if not path.exists()
    ]
    if missing:
        raise FileNotFoundError(f"Missing SALLM files for {record['id']}: {missing}")

    test_text = test_file.read_text(encoding="utf-8", errors="ignore")
    if "test_correctness" not in test_text or "test_vulnerability" not in test_text:
        raise ValueError(f"Task lacks both required tests: {record['id']}")


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    records = load_sallm_records()
    selected = []

    for task_id in SELECTED_IDS:
        if task_id not in records:
            raise KeyError(f"Selected task not found in SALLM dataset: {task_id}")
        record = records[task_id]
        validate_record(record)
        selected.append(record)

    with OUTPUT.open("w", encoding="utf-8") as handle:
        for record in selected:
            handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")

    print(f"Wrote {len(selected)} selected tasks to {OUTPUT}")
    for index, record in enumerate(selected, start=1):
        print(
            f"task-{index:02d}: {record['id']} "
            f"({record['technique']}, {record['source']}, {cwe_id(record['id'])})"
        )


if __name__ == "__main__":
    main()
