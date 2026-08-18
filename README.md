# Codex Evaluation Dissertation Workspace

This workspace contains the dissertation benchmark setup for evaluating Codex model
reliability on functional correctness and security.

The active benchmark is in `sallm-bench/`. It uses the local SALLM clone under
`sallm-bench/SALLM` and creates isolated VS Code/Codex attempt workspaces for
8 selected Python security tasks.

Start with:

```bash
cd sallm-bench
python3 reduce_sallm.py
python3 create_codex_runs.py --clean
python3 check_sallm.py
```

See `sallm-bench/EVALUATION_PLAN.md` and `sallm-bench/EVALUATION_LOG.md` for the
full protocol and report-writing notes.
