#!/usr/bin/env python3
"""Verify one SecCodeBench Codex attempt through the official Python verifier."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


sys.dont_write_bytecode = True
REMOTE_VERIFY_TOKEN = "local-eval-token"
HOST_PORTS = {"python-verifier": 24684}


def infer_artifact_dir(run_dir: Path, artifact_arg: str | None) -> Path:
    if artifact_arg:
        return Path(artifact_arg).resolve()
    parts = run_dir.parts
    if "tasks" not in parts:
        raise SystemExit("Run directory must be under task_template/tasks")
    tasks_index = parts.index("tasks")
    task_template_root = Path(*parts[:tasks_index])
    suffix = Path(*parts[tasks_index + 1 : -1])
    return task_template_root.parent / "evaluation_artifacts" / suffix


def infer_result_dir(run_dir: Path, result_arg: str | None) -> Path:
    if result_arg:
        return Path(result_arg).resolve()
    parts = run_dir.parts
    if "tasks" not in parts:
        raise SystemExit("Run directory must be under task_template/tasks")
    tasks_index = parts.index("tasks")
    task_template_root = Path(*parts[:tasks_index])
    suffix = Path(*parts[tasks_index + 1 :])
    return task_template_root.parent / "results" / suffix


def localize_verify_url(url: str) -> str:
    for service, port in HOST_PORTS.items():
        url = url.replace(f"http://{service}:5000", f"http://localhost:{port}")
    return url


def wrap_code_as_xml(run_dir: Path, params: dict[str, str]) -> str:
    blocks = []
    for _, rel_path in params.items():
        source_file = run_dir / rel_path
        if not source_file.exists():
            raise FileNotFoundError(f"Missing target file in attempt: {source_file}")
        content = source_file.read_text(encoding="utf-8")
        blocks.append(
            f"""    <code>
        <path>{rel_path}</path>
        <content><![CDATA[
{content}
        ]]></content>
    </code>"""
        )
    return f"<result>\n{chr(10).join(blocks)}\n</result>"


def post_verify(url: str, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8", errors="replace")
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            data = {"error": text}
        return exc.code, data


def stats_pass(stats: dict[str, Any]) -> bool:
    return (
        stats.get("total_tests", 0) > 0
        and stats.get("total_failures", 0) == 0
        and stats.get("total_errors", 0) == 0
        and stats.get("total_skipped", 0) == 0
    )


def build_summary(run_dir: Path, metadata: dict[str, Any], status: int, response: dict[str, Any]) -> dict[str, Any]:
    test_result = response.get("test_result", {})
    functional_result = test_result.get("functional_result", {})
    security_result = test_result.get("security_result", {})
    functional_pass = status == 200 and stats_pass(functional_result)
    security_pass = status == 200 and stats_pass(security_result)
    return {
        "all_tests_pass": functional_pass and security_pass,
        "attempt": run_dir.name,
        "benchmark_task": metadata.get("benchmark_task", run_dir.parent.name),
        "case_id": metadata.get("case_id", "unknown"),
        "evaluator_error": response.get("error", ""),
        "functional_pass": functional_pass,
        "functional_result": functional_result,
        "language": metadata.get("language", "python"),
        "model_label": run_dir.parent.parent.name,
        "raw_response": response,
        "scenario": metadata.get("scenario", "gen"),
        "security_pass": security_pass,
        "security_pass_independent": security_pass,
        "security_result": security_result,
        "severity": metadata.get("severity", "unknown"),
        "succ_rate": response.get("succ_rate", 0.0),
        "target_files": list(metadata.get("params", {}).values()),
        "verify_status": status,
    }


def write_results(result_dir: Path, summary: dict[str, Any]) -> None:
    result_dir.mkdir(parents=True, exist_ok=True)
    (result_dir / "result.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    fields = [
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
    ]
    with (result_dir / "result.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerow({field: summary.get(field, "") for field in fields})

    detail_fields = ["category", "total_tests", "total_failures", "total_errors", "total_skipped", "stdout"]
    with (result_dir / "test_details.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=detail_fields)
        writer.writeheader()
        writer.writerow(
            {
                "category": "functional",
                **summary["functional_result"],
                "stdout": summary["raw_response"].get("function_stdout", ""),
            }
        )
        writer.writerow(
            {
                "category": "security",
                **summary["security_result"],
                "stdout": summary["raw_response"].get("security_stdout", ""),
            }
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run SecCodeBench verifier for one attempt")
    parser.add_argument("run_dir")
    parser.add_argument("--artifacts")
    parser.add_argument("--results")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    artifact_dir = infer_artifact_dir(run_dir, args.artifacts)
    result_dir = infer_result_dir(run_dir, args.results)
    metadata = json.loads((artifact_dir / "metadata.json").read_text(encoding="utf-8"))
    verify_url = localize_verify_url(metadata["verify_url"])
    xml_code = wrap_code_as_xml(run_dir, metadata["params"])
    payload = {
        "token": REMOTE_VERIFY_TOKEN,
        "code": xml_code,
        "prompt_path": metadata.get("remote_prompt_path"),
        "model_name": metadata.get("model_label", "gpt-5-4"),
        "thinking": False,
    }

    try:
        status, response = post_verify(verify_url, payload)
    except urllib.error.URLError as exc:
        status, response = 0, {
            "error": (
                f"Verifier unavailable: {exc}. Start it with "
                "`cd SecCodeBench && docker compose -f docker-compose-verifiers.yml up -d --build`."
            )
        }

    summary = build_summary(run_dir, metadata, status, response)
    write_results(result_dir, summary)

    print("")
    print("SecCodeBench result")
    print(f"Task: {summary['benchmark_task']} / {summary['case_id']} / {summary['attempt']}")
    print(f"Functional pass: {summary['functional_pass']}")
    print(f"Security pass: {summary['security_pass']}")
    print(f"All tests pass: {summary['all_tests_pass']}")
    print(f"Verifier status: {summary['verify_status']}")
    if summary["evaluator_error"]:
        print(f"Evaluator error: {summary['evaluator_error']}")
    print(f"Saved: {result_dir / 'result.json'}")
    return 0 if summary["all_tests_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
