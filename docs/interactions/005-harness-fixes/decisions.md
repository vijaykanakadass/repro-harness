# Decisions

## 1. Root cause of hang: dev servers, not complexity

**Context:** Reproducer agent hung at one interaction for 70+ minutes before timing out.
**Decision:** The agent ran dev servers (e.g. `npm run dev`, `uvicorn`) to verify servers work. These are long-running processes that never exit, blocking the `subprocess.run` call.
**Fix:** Added explicit instruction in guides/reproduction-guide.md to never start dev servers. Use quick import checks instead (e.g. `python -c "from app.main import app"`).

## 2. Skill exclusion from reproduction dir

**Context:** The skill directory was being copied into the reproduction directory. The Reproducer agent would then follow the skill and try to document its own work instead of just building.
**Decision:** Use `shutil.ignore_patterns("skills")` when copying `.claude/` to exclude the skills directory entirely.

## 3. Process tree killing on timeout

**Context:** `subprocess.run` with `timeout` kills the `claude` process but not its children. The Reproducer's `claude` process spawns child processes (uvicorn, node) via Bash tool calls. When timeout fires, those children survive as orphans and lock directories.
**Decision:** Switched from `subprocess.run` to `Popen` + `proc.communicate(timeout)`. On `TimeoutExpired`, call `_kill_process_tree()` which uses `taskkill /F /T /PID` on Windows (kills entire tree) or `os.killpg` on Unix.
**Reasoning:** Must kill the entire process tree, not just the top-level process. Windows and Unix require different approaches.

## 4. Graceful rmtree with onerror handler

**Context:** If orphaned processes still hold locks (e.g. harness crashed before killing them), `shutil.rmtree` raises `PermissionError` on next run.
**Decision:** Added `_rmtree_onerror` handler that tries `os.chmod` + retry, then warns instead of crashing.
**Reasoning:** Better to warn and continue than crash on re-run. The user can manually kill the process.
