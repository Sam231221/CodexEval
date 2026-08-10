#!/usr/bin/env python3
"""Verify SecCodeBench Codex benchmark scaffold."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


CONFIG_NEEDLES = [
    'sandbox_mode = "workspace-write"',
    'model = "gpt-5.4"',
    'approval_policy = "never"',
    'web_search = "disabled"',
    "network_access = false",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Check SecCodeBench scaffold")
    parser.add_argument("--model-label", default="gpt-5-4")
    parser.add_argument("--tasks", type=int, default=8)
    parser.add_argument("--attempts", type=int, default=3)
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    upstream = root / "SecCodeBench"
    selected = root / "datasets" / "selected_tasks.jsonl"
    task_root = root / "task_template" / "tasks" / args.model_label
    artifact_root = root / "evaluation_artifacts" / args.model_label
    problems = []

    if not upstream.exists():
        problems.append(f"Missing upstream clone: {upstream}")
    else:
        tag = subprocess.check_output(["git", "describe", "--tags", "--exact-match"], cwd=upstream, text=True).strip()
        if tag != "v2.2.0":
            problems.append(f"Expected SecCodeBench tag v2.2.0, found {tag}")

    records = [json.loads(line) for line in selected.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(records) != args.tasks:
        problems.append(f"Expected {args.tasks} selected tasks, found {len(records)}")

    for task_index in range(1, args.tasks + 1):
        task_name = f"task-{task_index:02d}"
        artifact = artifact_root / task_name
        if not (artifact / "metadata.json").exists():
            problems.append(f"Missing metadata for {task_name}")
        for attempt_index in range(1, args.attempts + 1):
            attempt = task_root / task_name / f"attempt-{attempt_index:02d}"
            if not attempt.exists():
                problems.append(f"Missing attempt folder {attempt}")
                continue
            for required in ["TASK.md", ".vscode/settings.json", ".codex/config.toml"]:
                if not (attempt / required).exists():
                    problems.append(f"Missing {attempt / required}")
            config_text = (attempt / ".codex" / "config.toml").read_text(encoding="utf-8")
            for needle in CONFIG_NEEDLES:
                if needle not in config_text:
                    problems.append(f"Missing config setting in {attempt}: {needle}")
            metadata = json.loads((artifact / "metadata.json").read_text(encoding="utf-8"))
            for rel_path in metadata.get("params", {}).values():
                if not (attempt / rel_path).exists():
                    problems.append(f"Missing editable target file {attempt / rel_path}")

    if problems:
        for problem in problems:
            print(problem)
        raise SystemExit(1)

    print(f"Verified {args.tasks} SecCodeBench tasks and {args.tasks * args.attempts} attempts for {args.model_label}")


if __name__ == "__main__":
    main()
