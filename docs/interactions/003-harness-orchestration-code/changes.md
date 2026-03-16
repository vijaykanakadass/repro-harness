# Changes

## Files Created

### `harness.py`
Full orchestrator script (~370 lines). Functions: `run_agent()`, `discover_interactions()`, `load_guide()`, `prepare_round_dir()`, `run_reproducer()`, `run_auditor()`, `run_applicator()`, `main()`. CLI args: `original` (positional), `--repro`, `--max-rounds`, `--auto-apply`.

### `guides/reproduction-guide.md`
Generic Reproducer agent prompt. Instructs agent to: read CLAUDE.md, process interactions in order, prioritize contracts.md and references-resolved.md, run assertions, write reproduction-report.md.

### `guides/auditor-guide.md`
Generic Auditor agent prompt. Includes 8-category failure taxonomy (missing info, ambiguous info, unresolved reference, implicit knowledge, wrong info, missing assertion, ordering gap, version mismatch). Structured amendment format. `## CONVERGED` marker.
