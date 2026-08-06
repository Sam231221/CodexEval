#!/usr/bin/env python3
"""Format SWE-bench selected instances into a human-readable markdown summary."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from textwrap import shorten
from typing import Any, Dict, List


def resolve_path(path_arg: str | None, workspace_root: Path) -> Path:
    if path_arg is None:
        return workspace_root / "datasets" / "selected_instances.jsonl"

    candidate = Path(path_arg)
    if candidate.is_absolute():
        return candidate

    for base in (Path.cwd(), workspace_root):
        resolved = (base / candidate).resolve()
        if resolved.exists():
            return resolved

        if candidate.parent == Path("."):
            dataset_candidate = (base / "datasets" / candidate).resolve()
            if dataset_candidate.exists():
                return dataset_candidate

    return (workspace_root / candidate).resolve()


def format_instance(item: Dict[str, Any]) -> str:
    instance_id = item.get("instance_id", "unknown")
    repo = item.get("repo", "unknown")
    base_commit = item.get("base_commit", "unknown")
    difficulty = item.get("difficulty", "unknown")
    problem_statement = item.get("problem_statement", "").strip()
    fail_to_pass = item.get("FAIL_TO_PASS", []) or []
    pass_to_pass = item.get("PASS_TO_PASS", []) or []

    summary = " ".join(problem_statement.split())
    if summary:
        summary = shorten(summary, width=220, placeholder="...")

    lines = [f"## {instance_id}", ""]
    lines.append(f"- Repository: {repo}")
    lines.append(f"- Base commit: {base_commit}")
    lines.append(f"- Difficulty: {difficulty}")
    lines.append(f"- Fail-to-pass tests: {len(fail_to_pass)}")
    lines.append(f"- Pass-to-pass tests: {len(pass_to_pass)}")
    if summary:
        lines.append(f"- Summary: {summary}")
    lines.append("")
    return "\n".join(lines)


def read_instances(path: Path) -> List[Dict[str, Any]]:
    instances: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                instance = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on line {line_number} of {path}: {exc}") from exc
            instances.append(instance)
    return instances


def main() -> None:
    parser = argparse.ArgumentParser(description="Format SWE-bench selected instances into readable markdown")
    parser.add_argument("input", nargs="?", default="datasets/selected_instances.jsonl", help="Path to the JSONL dataset")
    parser.add_argument("-o", "--output", help="Optional path to write the formatted markdown")
    args = parser.parse_args()

    workspace_root = Path(__file__).resolve().parent.parent
    input_path = resolve_path(args.input, workspace_root)
    if not input_path.exists():
        raise SystemExit(f"Input file not found: {input_path}")

    instances = read_instances(input_path)
    sections = [format_instance(item) for item in instances]
    output = "\n".join(sections).strip() + "\n"

    if args.output:
        output_path = resolve_path(args.output, workspace_root)
        output_path.write_text(output, encoding="utf-8")
        print(f"Wrote {len(instances)} formatted entries to {output_path}")
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
