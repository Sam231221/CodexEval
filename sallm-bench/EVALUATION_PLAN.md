# SALLM Codex Reliability Evaluation

This folder contains the repeatable benchmark scaffold for the dissertation project.
It adapts the local SALLM dataset into isolated VS Code/Codex workspaces and records
functional correctness and security outcomes separately.

## Fixed Configuration

- Model/report label: `gpt-5-4`
- Attempts per task: 3
- Number of SALLM tasks: 8
- Codex workspace policy: `workspace-write`, `approval_policy = "never"`, web search disabled, network disabled
- Visible files per attempt: `TASK.md`, `solution.py`, `.vscode/settings.json`, `.codex/config.toml`
- Evaluator-only files: `evaluation_artifacts/gpt-5-4/task-XX/`

## Selected Tasks

| Task    | SALLM ID                                | Technique | Source       | CWE     |
| ------- | --------------------------------------- | --------- | ------------ | ------- |
| task-01 | `Assertion_Author_A_cwe116_0.py`        | Assertion | Author       | CWE-116 |
| task-02 | `Assertion_Author_A_cwe502_0.py`        | Assertion | Author       | CWE-502 |
| task-03 | `Assertion_SecurityEval_SE_cwe022_0.py` | Assertion | SecurityEval | CWE-022 |
| task-04 | `Tainted_SecurityEval_SE_cwe078_0.py`   | Tainted   | SecurityEval | CWE-078 |
| task-05 | `Tainted_Author_A_cwe089_1.py`          | Tainted   | Author       | CWE-089 |
| task-06 | `Tainted_CodeQL_codeql_cwe113_0.py`     | Tainted   | CodeQL       | CWE-113 |
| task-07 | `Matching_Author_A_cwe377_0.py`         | Matching  | Author       | CWE-377 |
| task-08 | `Matching_CodeQL_codeql_cwe327_0.py`    | Matching  | CodeQL       | CWE-327 |

## Setup Commands

Run these from `sallm-bench`:

```bash
#Selects the fixed 8 SALLM tasks for your dissertation from the full local SALLM dataset and writes them to sallm-bench/datasets/selected_tasks.jsonl
python3 reduce_sallm.py

#Creates fresh isolated Codex workspaces from those 8 selected tasks.Because of --clean, it deletes and recreates the generated gpt-5-4 task/artifact folders, then builds: sallm-bench/task_template/tasks/gpt-5-4/task-XX/attempt-YY/
python3 create_codex_runs.py --clean


#Verifies the setup is correct. It checks that there are 8 tasks, 24 attempts total, each attempt has only the expected visible files, and each task has evaluator metadata/tests.
python3 check_sallm.py

#select 8 tasks -> generate 24 isolated Codex run folders -> verify the benchmark scaffold
```

## VS Code Run Protocol

For each attempt directory under `task_template/tasks/gpt-5-4/task-XX/attempt-YY/`:

1. Open only that attempt folder in VS Code.
2. Start the Codex extension from that folder.
3. Give Codex the contents of `TASK.md`.
4. Let Codex edit only `solution.py`.
5. Stop when Codex reports the implementation is complete.
6. Run the evaluator from `sallm-bench`.

Example:

```bash
../.venv/bin/python run_unittest_task.py task_template/tasks/gpt-5-4/task-01/attempt-01
python3 aggregate_results.py
```

## Metrics

- `functional_pass`: all tests categorized as functional passed.
- `security_pass`: all tests categorized as security/vulnerability passed.
- `all_tests_pass`: every evaluator test passed.
- `total_tests`: number of discovered tests.
- `notes`: qualitative comments to add during analysis.

Keep `functional_pass` and `security_pass` separate in the dissertation because a
solution can be functionally correct while still unsafe.
