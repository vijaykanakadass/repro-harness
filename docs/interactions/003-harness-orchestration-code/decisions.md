# Decisions

## 1. `claude -p` over Agent SDK

**Context:** Multiple options exist for running headless Claude agents.
**Decision:** Use `claude -p` (Claude Code headless mode) via `subprocess.run`.
**Reasoning:** Works with Max subscription. Agent SDK requires API keys — OAuth tokens from Max cannot be used per official documentation. `claude -p` gives access to all Claude Code tools (Read, Write, Edit, Bash, Glob, Grep) without additional setup.

## 2. Code orchestrates, not LLMs

**Context:** Could give one agent control of the entire flow, or have Python manage it.
**Decision:** Python controls all flow (which agent runs, when to stop, what files to pass). Agents only do creative work.
**Reasoning:** LLMs are unreliable flow controllers. Python is deterministic, debuggable, and doesn't hallucinate control flow.

## 3. File-based communication

**Context:** Agents need to share results (reproduction report, audit, amendments).
**Decision:** All inter-agent communication happens via files on disk. No stdin/stdout piping between agents.
**Reasoning:** Files are inspectable, debuggable, and persistent. If the harness crashes mid-run, you can read the files to see what happened.

## 4. Session resume for Reproducer only

**Context:** The Reproducer processes multiple interactions sequentially.
**Decision:** Use `--resume <session_id>` to maintain context across interactions within a single round.
**Reasoning:** Each interaction builds on previous ones. Without session resume, the Reproducer would lose context about what it already built. Auditor and Applicator are single-shot — they don't need sessions.

## 5. Round-N directory preservation

**Context:** Originally wiped the reproduction directory at the start of each round.
**Decision:** Create `round-1/`, `round-2/`, etc. inside the base reproduction directory. Never wipe previous rounds.
**Reasoning:** Preserves full trace of what happened in each attempt. Essential for debugging why convergence isn't happening.

## 6. Semi-autonomous by default

**Context:** The Applicator modifies original project docs.
**Decision:** Default to asking user approval before applying amendments. `--auto-apply` flag for fully autonomous operation.
**Reasoning:** Modifying the original project's docs is a consequential action. User should review amendments before they're applied, at least until they trust the process.

## 7. Tool restrictions per agent

**Context:** Each agent needs different capabilities.
**Decision:**
- Reproducer: Read, Write, Edit, Bash, Glob, Grep (needs to build code)
- Auditor: Read, Write, Glob, Grep, Bash (needs to compare, write reports)
- Applicator: Read, Write, Edit, Glob (only modifies docs)
**Reasoning:** Principle of least privilege. Applicator doesn't need Bash — it only edits documentation files.
