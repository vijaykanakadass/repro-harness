"""
Multi-Agent Reproduction Harness

Orchestrates three agents to test whether a project's interaction docs
are sufficient for a fresh agent to reproduce the codebase.

Each round creates a new attempt directory (round-1/, round-2/, ...) inside
the reproduction base directory, preserving all attempts for inspection.

Usage:
    python harness.py /path/to/original/project
    python harness.py /path/to/original/project --repro /path/to/repro/dir
    python harness.py /path/to/original/project --max-rounds 3
    python harness.py /path/to/original/project --auto-apply
"""

import argparse
import json
import os
import signal
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path


def timestamp() -> str:
    """Return current time as a formatted string for logging."""
    return datetime.now().strftime("%H:%M:%S")


# ---------------------------------------------------------------------------
# Agent runner
# ---------------------------------------------------------------------------

def _kill_process_tree(proc: subprocess.Popen) -> None:
    """Kill a process and all its children. Works on Windows and Unix."""
    try:
        if sys.platform == "win32":
            # taskkill /T kills the entire process tree
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
            )
        else:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except (ProcessLookupError, OSError):
        pass


def run_agent(
    prompt: str,
    cwd: str,
    tools: list[str],
    timeout: int = 900,
    log_path: Path | None = None,
) -> dict:
    """
    Run a headless Claude Code agent via `claude -p`.

    Uses Popen so we can kill the entire process tree on timeout,
    preventing orphaned child processes (e.g. dev servers).

    Returns the parsed JSON output including session_id and result.
    Raises RuntimeError if the agent exits with a non-zero code.
    """
    cmd = [
        "claude", "-p", prompt,
        "--output-format", "json",
        "--allowedTools", ",".join(tools),
    ]
    print(f"  [{timestamp()}] [agent] cwd={cwd}")
    print(f"  [{timestamp()}] [agent] tools={tools}")

    kwargs = dict(cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if sys.platform != "win32":
        kwargs["preexec_fn"] = os.setsid

    proc = subprocess.Popen(cmd, **kwargs)
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        print(f"  [{timestamp()}] Agent timed out after {timeout}s, killing process tree...")
        _kill_process_tree(proc)
        proc.wait()
        raise

    if proc.returncode != 0:
        stderr_text = (stderr or "").strip()
        raise RuntimeError(f"Agent exited with code {proc.returncode}: {stderr_text}")

    if log_path:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text(stdout or "", encoding="utf-8")

    try:
        return json.loads(stdout)
    except json.JSONDecodeError:
        return {"result": stdout, "session_id": None}


# ---------------------------------------------------------------------------
# Discovery
# ---------------------------------------------------------------------------

def discover_interactions(docs_dir: Path) -> list[str]:
    """
    Find all interaction folders in docs/interactions/, sorted by number.
    Returns folder names like ['001-initial-setup', '002-add-auth', ...].
    """
    interactions_dir = docs_dir / "interactions"
    if not interactions_dir.is_dir():
        sys.exit(f"No interactions directory found at {interactions_dir}")

    folders = sorted(
        d.name for d in interactions_dir.iterdir()
        if d.is_dir() and d.name[:3].isdigit()
    )
    if not folders:
        sys.exit(f"No numbered interaction folders found in {interactions_dir}")

    return folders


def load_guide(harness_dir: Path, name: str) -> str:
    """Load a guide file from the harness's guides/ directory."""
    guide_path = harness_dir / "guides" / name
    if not guide_path.exists():
        sys.exit(f"Guide file not found: {guide_path}")
    return guide_path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------

def _rmtree_onerror(func, path, exc_info):
    """Handle permission/lock errors during rmtree on Windows."""
    import stat
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception:
        print(f"  WARNING: Could not remove {path} (file may be locked by another process)")


def prepare_round_dir(original: Path, base_dir: Path, round_num: int) -> Path:
    """
    Create a fresh round-N/ directory inside base_dir with only docs/ copied in.
    Previous round directories are preserved for inspection.
    """
    round_dir = base_dir / f"round-{round_num}"
    if round_dir.exists():
        shutil.rmtree(round_dir, onerror=_rmtree_onerror)
    if round_dir.exists():
        # rmtree failed partially (locked files) — rename the leftover
        stale = base_dir / f"round-{round_num}-stale"
        if stale.exists():
            shutil.rmtree(stale, onerror=_rmtree_onerror)
        try:
            round_dir.rename(stale)
            print(f"  WARNING: Renamed locked round-{round_num} to round-{round_num}-stale")
        except OSError:
            print(f"  WARNING: Could not clean round-{round_num}, using exist_ok")
    round_dir.mkdir(parents=True, exist_ok=True)

    docs_src = original / "docs"
    if docs_src.is_dir():
        shutil.copytree(docs_src, round_dir / "docs")

    # Copy CLAUDE.md and .claude/ if they exist (agent needs workflow context)
    claude_md = original / "CLAUDE.md"
    if claude_md.exists():
        shutil.copy2(claude_md, round_dir / "CLAUDE.md")

    claude_dir = original / ".claude"
    if claude_dir.is_dir():
        shutil.copytree(
            claude_dir,
            round_dir / ".claude",
            ignore=shutil.ignore_patterns("skills"),
        )

    # Create agent-logs directory for this round
    (round_dir / "agent-logs").mkdir()

    return round_dir


def run_reproducer(repro_dir: Path, guide: str, interactions: list[str], timeout: int = 1800, logs_dir: Path | None = None) -> None:
    """
    Run the Reproducer agent. It builds the project from docs alone,
    processing interactions sequentially with session resume.
    """
    print(f"\n--- Reproducer [{timestamp()}] ---")

    session_id = None
    for interaction in interactions:
        print(f"  [{timestamp()}] Interaction: {interaction}")
        prompt = (
            f"{guide}\n\n"
            f"Now implement interaction: {interaction}\n"
            f"Read docs/interactions/{interaction}/ for all details.\n"
            f"If contracts.md or references-resolved.md exist, use them.\n"
            f"After implementing, run any assertions from assertions.md if it exists.\n"
            f"Record results in reproduction-report.md (append, don't overwrite)."
        )

        cmd = [
            "claude", "-p", prompt,
            "--output-format", "json",
            "--allowedTools", "Read,Write,Edit,Bash,Glob,Grep",
        ]
        if session_id:
            cmd += ["--resume", session_id]

        kwargs = dict(cwd=str(repro_dir), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if sys.platform != "win32":
            kwargs["preexec_fn"] = os.setsid

        proc = subprocess.Popen(cmd, **kwargs)
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            print(f"  [{timestamp()}] Reproducer timed out on {interaction}, killing process tree...")
            _kill_process_tree(proc)
            proc.wait()
            report = repro_dir / "reproduction-report.md"
            with open(report, "a", encoding="utf-8") as f:
                f.write(f"\n## {interaction}\n\nFAILED: Timed out after {timeout}s.\n")
            session_id = None
            continue

        if proc.returncode != 0:
            print(f"  WARNING: Reproducer failed on {interaction}: {(stderr or '')[:200]}")
            report = repro_dir / "reproduction-report.md"
            with open(report, "a", encoding="utf-8") as f:
                f.write(f"\n## {interaction}\n\nFAILED: Agent exited with error.\n")
            session_id = None
            continue

        try:
            output = json.loads(stdout)
            session_id = output.get("session_id", session_id)
        except json.JSONDecodeError:
            session_id = None

        # Save agent log and session ID
        if logs_dir:
            log_file = logs_dir / f"reproducer-{interaction}.json"
            log_file.write_text(stdout or "", encoding="utf-8")
            if session_id:
                sid_file = logs_dir / "session-ids.txt"
                with open(sid_file, "a", encoding="utf-8") as f:
                    f.write(f"reproducer:{interaction}:{session_id}\n")

    print(f"  [{timestamp()}] Reproducer complete.")


def run_auditor(
    original: Path,
    repro_dir: Path,
    reports_dir: Path,
    round_num: int,
    guide: str,
    timeout: int = 1800,
    log_path: Path | None = None,
) -> Path:
    """
    Run the Auditor agent. It compares original vs reproduction
    and writes audit + amendments files.
    Returns the path to the audit file.
    """
    print(f"\n--- Auditor [{timestamp()}] ---")

    audit_file = reports_dir / f"round-{round_num}-audit.md"
    amend_file = reports_dir / f"round-{round_num}-amendments.md"

    prompt = (
        f"{guide}\n\n"
        f"## This Round\n\n"
        f"- Original project: {original}\n"
        f"- Reproduction: {repro_dir}\n"
        f"- Round number: {round_num}\n"
        f"- Write audit to: {audit_file}\n"
        f"- Write amendments to: {amend_file}\n"
        f"- Reproduction report: {repro_dir}/reproduction-report.md\n"
    )

    output = run_agent(
        prompt,
        str(original),
        ["Read", "Write", "Glob", "Grep", "Bash"],
        timeout=timeout,
        log_path=log_path,
    )

    # Save session ID
    if log_path:
        sid = output.get("session_id")
        if sid:
            sid_file = log_path.parent / "session-ids.txt"
            with open(sid_file, "a", encoding="utf-8") as f:
                f.write(f"auditor:{sid}\n")

    return audit_file


def run_applicator(
    original: Path,
    amend_file: Path,
    timeout: int = 1800,
    log_path: Path | None = None,
) -> None:
    """
    Run the Applicator agent. It applies approved amendments
    to the interaction docs in the original project.
    """
    print(f"\n--- Applicator [{timestamp()}] ---")

    prompt = (
        f"Read the amendments file at {amend_file}.\n"
        f"Apply each amendment to the corresponding file in docs/interactions/.\n"
        f"Create new files (contracts.md, assertions.md, references-resolved.md) "
        f"where the amendments call for them.\n"
        f"Do not modify any source code — only files under docs/.\n"
    )

    output = run_agent(
        prompt,
        str(original),
        ["Read", "Write", "Edit", "Glob"],
        timeout=timeout,
        log_path=log_path,
    )

    # Save session ID
    if log_path:
        sid = output.get("session_id")
        if sid:
            sid_file = log_path.parent / "session-ids.txt"
            with open(sid_file, "a", encoding="utf-8") as f:
                f.write(f"applicator:{sid}\n")


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Multi-agent reproduction harness. "
        "Tests whether interaction docs are sufficient to reproduce a project.",
    )
    parser.add_argument(
        "original",
        type=Path,
        help="Path to the original project (must contain docs/interactions/)",
    )
    parser.add_argument(
        "--repro",
        type=Path,
        default=None,
        help="Base directory for reproduction attempts. "
        "Each round creates round-1/, round-2/, etc. inside it. "
        "If omitted, a temp directory is used.",
    )
    parser.add_argument(
        "--max-rounds",
        type=int,
        default=5,
        help="Maximum reproduction rounds before giving up (default: 5)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=1800,
        help="Timeout in seconds for each agent call (default: 1800)",
    )
    parser.add_argument(
        "--auto-apply",
        action="store_true",
        help="Automatically apply amendments without user review",
    )
    args = parser.parse_args()

    original = args.original.resolve()
    if not original.is_dir():
        sys.exit(f"Original project not found: {original}")

    if args.repro:
        base_dir = args.repro.resolve()
        base_dir.mkdir(parents=True, exist_ok=True)
    else:
        base_dir = Path(tempfile.mkdtemp(prefix="repro-"))

    harness_dir = Path(__file__).parent.resolve()
    interactions = discover_interactions(original / "docs")
    print(f"Original project: {original}")
    print(f"Reproduction base: {base_dir}")
    print(f"Interactions found: {len(interactions)}")
    for name in interactions:
        print(f"  - {name}")

    # Reports directory lives in the original project
    reports_dir = original / "docs" / "reproduction-reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    try:
        _run_rounds(args, original, base_dir, harness_dir, interactions, reports_dir)
    except KeyboardInterrupt:
        print(f"\n\n[{timestamp()}] Interrupted by user (Ctrl+C). Exiting.")
        print(f"Reproduction base: {base_dir}")
        print("Previous round directories are preserved for inspection.")
        sys.exit(1)


def _run_rounds(args, original, base_dir, harness_dir, interactions, reports_dir):
    repro_guide = load_guide(harness_dir, "reproduction-guide.md")
    audit_guide = load_guide(harness_dir, "auditor-guide.md")

    for round_num in range(1, args.max_rounds + 1):
        print(f"\n{'='*60}")
        print(f"  ROUND {round_num} of {args.max_rounds}  [{timestamp()}]")
        print(f"{'='*60}")

        # 1. Fresh round directory (previous rounds preserved)
        repro_dir = prepare_round_dir(original, base_dir, round_num)
        print(f"Reproduction directory: {repro_dir}")

        logs_dir = repro_dir / "agent-logs"

        # 2. Reproducer
        try:
            run_reproducer(repro_dir, repro_guide, interactions, timeout=args.timeout, logs_dir=logs_dir)
        except Exception as e:
            print(f"[{timestamp()}] Reproducer failed: {e}")
            continue

        # 3. Auditor
        try:
            audit_file = run_auditor(
                original, repro_dir, reports_dir, round_num, audit_guide,
                timeout=args.timeout,
                log_path=logs_dir / "auditor.json",
            )
        except Exception as e:
            print(f"[{timestamp()}] Auditor failed: {e}")
            continue

        # 4. Check convergence
        if audit_file.exists():
            audit_text = audit_file.read_text(encoding="utf-8")
            if "## CONVERGED" in audit_text:
                print(f"\n[{timestamp()}] CONVERGED after {round_num} round(s)!")
                return
        else:
            print(f"WARNING: Audit file not created: {audit_file}")

        # 5. Review amendments
        amend_file = reports_dir / f"round-{round_num}-amendments.md"
        if not amend_file.exists():
            print("No amendments file created. Stopping.")
            return

        if args.auto_apply:
            choice = "y"
        else:
            print(f"\nAudit:      {audit_file}")
            print(f"Amendments: {amend_file}")
            choice = input("Apply amendments? (y)es / (e)dit first / (n)o: ").strip().lower()

        if choice in ("y", "yes"):
            run_applicator(original, amend_file, timeout=args.timeout, log_path=logs_dir / "applicator.json")
        elif choice in ("e", "edit"):
            editor = os.environ.get("EDITOR", "code")
            os.system(f'{editor} "{amend_file}"')
            input("Press Enter when done editing...")
            run_applicator(original, amend_file, timeout=args.timeout, log_path=logs_dir / "applicator.json")
        else:
            print("Stopped by user.")
            return

    print(f"\n[{timestamp()}] Did not converge after {args.max_rounds} rounds.")


if __name__ == "__main__":
    main()
