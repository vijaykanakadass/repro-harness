# Changes

## Files Modified

### `harness.py`
- Added `--timeout` CLI arg (default 1800s), passed to all agent calls
- Added `timestamp()` helper function, timestamps on all log lines
- Added `try/except KeyboardInterrupt` around main loop for graceful Ctrl+C
- Extracted `_run_rounds()` from `main()` to support the try/except pattern
- Changed `.claude/` copy to use `shutil.ignore_patterns("skills")` to exclude skills dir
- Updated all agent function signatures to accept `timeout` parameter
- Switched `run_agent()` and `run_reproducer()` from `subprocess.run` to `Popen` + `proc.communicate()` for process tree control
- Added `_kill_process_tree()` — uses `taskkill /F /T` on Windows, `os.killpg` on Unix
- Added `_rmtree_onerror()` — handles locked files during `shutil.rmtree` instead of crashing
- Added `import signal` for Unix process group killing

### `guides/reproduction-guide.md`
- Added instruction to never start long-running processes (dev servers, etc.)
- Provided alternative verification approach: quick import checks instead of running servers
