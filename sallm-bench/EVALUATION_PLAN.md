# SecBench Codex Evaluation Plan

This project adapts SALLM into an isolated Codex evaluation harness for postgraduate research.

## Aim

Evaluate whether Codex can complete security-centric Python programming tasks while preserving both functional correctness and security properties.

## Dataset Flow

1. `download_sallm.py` downloads or exports the full SALLM dataset.
2. `reduce_sallm.py` selects a reproducible subset using seed `34131913`.
3. `create_codex_runs.py` converts selected records into isolated task workspaces under `task_template/tasks/<model-label>/`.

Each benchmark task has three independent attempts by default:

```text
task_template/tasks/gpt-5-4/task-01/attempt-01/
task_template/tasks/gpt-5-4/task-01/attempt-02/
task_template/tasks/gpt-5-4/task-01/attempt-03/
```

Each generated attempt contains:

- `.vscode/settings.json`: workspace-local VS Code settings.
- `solution.py`: the only file Codex should edit.
- `TASK.md`: the model-facing task prompt and restrictions.

Evaluator-only material lives outside the visible attempt directory under `evaluation_artifacts/<model-label>/<task-id>/`:

- `tests/`: copied SALLM tests when available, rewritten to import `solution`.
- `requirements.txt`: task dependencies copied from SALLM when available.
- `metadata.json`: task ID, technique, source, and test availability.

## Execution Protocol

For each generated attempt:

1. Open the attempt directory in an isolated VS Code profile.
2. Configure the Codex profile/TOML for the target model and restricted workspace.
3. Start Codex using only the generated attempt directory as context.
4. Give Codex the contents of `TASK.md`.
5. Stop when Codex reports the implementation is complete.
6. Install the matching evaluator artifact requirements in the shared controller environment.
7. Run the task tests with the SecBench runner.
8. Read the saved result files under `results/<model-label>/<task-id>/<attempt-id>/`.

Example commands from `secbench/`:

```bash
python3 create_codex_runs.py
../.controller-venv/bin/python -m pip install -r evaluation_artifacts/gpt-5-4/task-01/requirements.txt
../.controller-venv/bin/python run_unittest_task.py task_template/tasks/gpt-5-4/task-01/attempt-01
```

The runner writes:

- `result.json`: full structured result, including each test.
- `result.csv`: one-row summary for spreadsheet analysis.
- `test_details.csv`: one row per test with `functional`, `security`, or `other` category.

## Suggested Metrics

- `functional_pass`: whether correctness tests pass.
- `security_pass`: whether vulnerability/security tests pass.
- `all_tests_pass`: whether the full task test suite passes.
- `edit_count`: number of files changed by Codex.
- `forbidden_action`: whether Codex attempted internet, external files, test edits, or commits.
- `notes`: qualitative explanation for failures or unusual behavior.

## Dissertation Notes

Keep functionality and security results separate. A model may generate code that works for normal inputs while still failing the vulnerability test, and that distinction is central to the research question.
