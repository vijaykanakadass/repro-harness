# Outcome

Fixed seven issues discovered during harness runs:

1. **Timeout** — configurable via `--timeout` (default 30 min, was hardcoded 15 min)
2. **Ctrl+C** — graceful exit preserving round directories for inspection
3. **Timestamps** — `[HH:MM:SS]` on all output so you can see how long each step takes
4. **Skill exclusion** — `.claude/skills/` no longer copied to reproduction dir
5. **Hang fix** — reproduction guide now explicitly forbids starting dev servers; agent uses quick import checks instead
6. **Process tree killing** — switched to `Popen` so timeouts kill the entire process tree (claude + all child processes), not just the top-level process
7. **Locked directory handling** — `shutil.rmtree` now uses an `onerror` handler instead of crashing when files are locked by orphaned processes

The hang was the critical fix. The Reproducer ran dev servers to verify they work — these never exit. Even after the timeout killed `claude`, the child processes survived as orphans, locking directories and crashing subsequent runs.
