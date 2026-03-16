# Request

Build the multi-agent reproduction harness code:

1. `harness.py` — Python orchestrator that runs three agents (Reproducer, Auditor, Applicator) in a loop
2. `guides/reproduction-guide.md` — Prompt/instructions given to the Reproducer agent
3. `guides/auditor-guide.md` — Prompt/instructions given to the Auditor agent

Requirements:
- Entirely generic and reusable — takes original project path as CLI argument, no hardcoded paths
- `--repro` argument to specify persistent reproduction directory
- Preserve all round attempts as `round-1/`, `round-2/`, etc. instead of wiping
- Semi-autonomous by default (asks before applying amendments), fully autonomous with `--auto-apply`
- `--max-rounds` to limit iterations (default 5)
