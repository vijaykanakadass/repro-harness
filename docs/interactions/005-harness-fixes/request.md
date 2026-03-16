# Request

After the first real harness run, fix issues discovered:

1. Configurable `--timeout` CLI arg (default 1800s, was hardcoded 900s)
2. Graceful Ctrl+C handling (preserve round directories on interrupt)
3. Timestamps in all output (`[HH:MM:SS]` format)
4. Exclude `.claude/skills/` when copying to reproduction dir (prevents Reproducer from running interaction-docs skill on itself)
5. Fix Reproducer hanging: agent was starting dev servers (`npm run dev`, `uvicorn`) that never exit — add instruction to guides/reproduction-guide.md to never start long-running processes
6. Orphaned child processes: when timeout kills the `claude` process, child processes survive and lock directories — need process tree killing
7. Locked directory crash: `shutil.rmtree` fails on re-run when orphaned processes hold file locks
