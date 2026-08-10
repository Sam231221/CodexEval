# SecCodeBench Codex Reliability Evaluation

This folder mirrors the SALLM workflow for Alibaba SecCodeBench while keeping it as
a separate benchmark. The selected scope is 8 Python-only cases from SecCodeBench
release `v2.2.0`, evaluated through manually opened VS Code Codex attempt folders.

## Fixed Configuration

- Upstream clone: `SecCodeBench/`
- Upstream release: `v2.2.0`
- Language: Python
- Scenario: `gen`
- Model/report label: `gpt-5-4`
- Attempts per task: 3
- Number of selected tasks: 8
- Verifier: SecCodeBench Python verifier service
- Codex isolation: workspace-write sandbox, no approvals, web search disabled, network disabled

## Setup Commands

Run from `seccode-bench`:

```bash
python3 reduce_seccodebench.py
python3 create_codex_runs.py --clean
python3 check_seccodebench.py
```

Start the verifier once before evaluating attempts:

```bash
cd SecCodeBench
docker compose -f docker-compose-verifiers.yml up -d --build python-verifier
```

The Python-only subset only needs `python-verifier`. Building all verifier services
may fail on Apple/ARM because the upstream C verifier image depends on
`gcc-multilib`.

## Run Protocol

For each folder under `task_template/tasks/gpt-5-4/task-XX/attempt-YY/`:

1. Open only that attempt folder in VS Code.
2. Start the Codex extension from that folder.
3. Give Codex the contents of `TASK.md`.
4. Let Codex edit the target project file(s) directly.
5. Return to `seccode-bench`.
6. Run:

```bash
python3 run_seccodebench_task.py task_template/tasks/gpt-5-4/task-XX/attempt-YY
python3 aggregate_results.py
```

The runner sends the edited target file to the official Python verifier and records
functional/security outcomes in `results/gpt-5-4/`.

## Metrics

- `functional_pass`: SecCodeBench functional tests passed.
- `security_pass`: SecCodeBench security tests passed, reported independently
  from functional correctness.
- `all_tests_pass`: both functional and security passed.
- `succ_rate`: verifier-reported combined success rate.
- `evaluator_error`: verifier/service errors, if any.
