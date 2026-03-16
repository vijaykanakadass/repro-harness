# Plan

## Context
Design doc exists at `docs/design.md`. Need to implement the actual orchestration code.

## Approach
Create three files that together form a complete, generic multi-agent harness:

### `harness.py`
- `run_agent()` — generic wrapper around `claude -p` with `subprocess.run`, returns parsed JSON
- `discover_interactions()` — finds numbered folders in `docs/interactions/`
- `prepare_round_dir()` — creates `round-N/` directory, copies only `docs/`, `CLAUDE.md`, `.claude/` from original
- `run_reproducer()` — processes interactions sequentially with `--resume` for session continuity
- `run_auditor()` — diffs original vs reproduction, writes audit + amendments files
- `run_applicator()` — applies amendments to original project's docs
- `main()` — CLI parsing, main loop with convergence check

### `guides/reproduction-guide.md`
- Instructions for the Reproducer agent
- How to read interaction docs in order
- Priority: contracts.md > references-resolved.md > other files
- Write reproduction-report.md with guesses and failures

### `guides/auditor-guide.md`
- Instructions for the Auditor agent
- 8-category failure taxonomy
- Structured amendment format for mechanical application
- `## CONVERGED` marker for convergence detection

## Verification
- `python harness.py --help` shows all arguments
- Code is generic — no project-specific paths or tech stack references
