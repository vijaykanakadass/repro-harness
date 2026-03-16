# Reproducible Project Harness: Multi-Agent Feedback Loop

## Context

### The Problem
You built a project using an AI coding agent. During development, every interaction was documented in `docs/interactions/` — requests, plans, decisions, changes, outcomes. The idea: these docs should be detailed enough that a fresh AI agent could recreate the entire project from them alone.

We tested this by asking a fresh agent to reproduce the project from the interaction docs. It failed. A third-party SDK's `create_job()` returns an object with `.request_id`, but the plan described it in prose as "create job" without specifying the exact attribute name. The reproducing agent guessed `.id` — wrong.

### The Root Cause
The interaction docs are **narrative records** ("what happened"), not **executable specifications** ("what to build"). They describe intent well but lack the precision needed for deterministic reproduction. Three specific failure modes:

1. **Unresolved external references** — Plan says "ported from reference project" but the reproducing agent has no access to that file
2. **Natural language where code is needed** — "Create a processing job" doesn't tell you the exact method signature or return type
3. **No verification beyond "does it start?"** — No assertions to catch incorrect implementations

### The Goal
Build a self-improving system where:
1. An agent tries to reproduce the project from interaction docs
2. Failures are detected automatically via assertions
3. Another agent analyzes failures and proposes doc improvements
4. The improved docs are tested again
5. Loop until the docs are sufficient for perfect reproduction

---

## Analysis: What Needs to Change

### Current interaction format (5 files per interaction)
| File | Purpose | Sufficient for reproduction? |
|---|---|---|
| `request.md` | What the user asked | Yes — provides context |
| `plan.md` | Approach before coding | **No** — too narrative, missing exact code contracts |
| `decisions.md` | Choices made | Yes — provides reasoning |
| `changes.md` | Files created/modified | **Partially** — lists files but not exact content |
| `outcome.md` | What was built | Yes — provides verification context |

### What's missing
1. **Exact code contracts** — SDK method signatures, API shapes, component props, return types as actual code, not prose
2. **Inlined external references** — When a plan references another project, the critical code must be copied into the docs
3. **Runnable assertions** — Commands that verify the reproduction matches the original

### Enhanced format (up to 8 files per interaction)
| File | Purpose | New? |
|---|---|---|
| `request.md` | What the user asked | Existing |
| `plan.md` | Approach before coding | Existing |
| `contracts.md` | **Exact code snippets**: SDK calls, API shapes, props, data structures | **New** |
| `references-resolved.md` | **Inlined external code** from referenced projects | **New** |
| `decisions.md` | Choices made with reasoning | Existing |
| `changes.md` | Files created/modified/deleted | Existing |
| `assertions.md` | **Runnable verification commands** | **New** |
| `outcome.md` | What was built | Existing |

---

## Design: Three-Agent Architecture

### Why three agents?

The reproduction problem has three distinct roles that require different access levels and objectives:

1. **Reproducer** — Builds from docs alone. Must be **isolated** from the original code (otherwise it's just copying, not testing the docs).
2. **Auditor** — Compares original vs reproduced. Must see **both** codebases to identify semantic differences.
3. **Applicator** — Applies approved doc amendments. Lightweight helper.

No single agent can do all three because isolation is a hard requirement for the Reproducer.

### The flow

```
Round 1:
  1. Copy only docs/ to a clean directory
  2. Reproducer creates all code from docs alone -> writes reproduction-report.md
  3. Auditor compares original vs reproduced -> writes audit + proposed amendments
  4. User reviews amendments -> approves/edits
  5. Amendments applied to interaction docs

Round 2:
  1. Wipe reproduction directory, copy updated docs/
  2. Reproducer tries again with improved docs
  3. Auditor checks again
  4. If all assertions pass and no semantic diffs -> CONVERGED
  5. Otherwise -> another round of amendments

Repeat until convergence (max ~5 rounds)
```

### Orchestration model

**The Python script (`harness.py`) is the orchestrator.** The agents are stateless one-shot workers. Each agent is a single `claude -p` call that runs to completion and exits. There's no "handoff" between agents — they communicate only through files on disk.

```
harness.py (Python script — THE ORCHESTRATOR)
|
+-- Round 1:
|   +-- Step 1: mkdir clean_dir/ && cp docs/ into it
|   +-- Step 2: subprocess.run("claude -p", cwd=clean_dir/)
|   |   +-- Reproducer runs to completion -> writes reproduction-report.md
|   |   +-- Process exits
|   +-- Step 3: subprocess.run("claude -p", cwd=original/)
|   |   +-- Auditor reads reproduction-report.md + diffs codebases
|   |   +-- Writes round-1-amendments.md -> Process exits
|   +-- Step 4: Python reads round-1-amendments.md -> checks for "## CONVERGED"
|   +-- Step 5: subprocess.run("claude -p") -> applies amendments to docs
|
+-- Round 2: (completely fresh — new clean_dir, new agent invocations)
|   +-- Same steps, but with UPDATED docs
|
+-- ... until converged or max rounds
```

Key design decisions:
- **Reproducer records failures but doesn't fix them** — It's a reporter, not a fixer
- **No mid-run handoff** — Each agent runs to completion. Python waits, then starts the next one
- **After amendments, Reproducer starts completely over** — Fresh empty directory, fresh agent
- **Agents don't know about each other** — Connected only by files they read and write

This follows the principle from the OpenClaw Lobster blog post: *"Don't orchestrate with LLMs. Use code for routing, LLMs for creative work."*

### Failure classification (used by Auditor)

| Category | Example | Fix |
|---|---|---|
| **Missing info** | SDK attribute name not documented | Add to `contracts.md` |
| **Ambiguous info** | "Create a job" (how exactly?) | Add exact code to `contracts.md` |
| **Unresolved reference** | Plan says "port from X" | Inline code in `references-resolved.md` |
| **Implicit knowledge** | Original agent knew something from context | Make explicit in `contracts.md` |
| **Wrong info** | Doc says `.id` but SDK uses `.request_id` | Correct in `contracts.md` |
| **Missing assertion** | Bug existed but no check caught it | Add to `assertions.md` |
| **Ordering gap** | Interaction N assumes result from N-2 | Add prerequisite to `plan.md` |
| **Version mismatch** | Different dependency version | Pin versions in `contracts.md` |

---

## Alternatives Considered

### Multi-agent frameworks evaluated

| Framework | What it is | Isolation? | Deterministic flow? | Verdict |
|---|---|---|---|---|
| **Claude Code Agent Teams** | Built-in multi-session coordination | No — shared workspace | No — LLM decides flow | **Rejected.** Teammates share a working directory. The Reproducer must be isolated from the original code. Agent Teams are for collaboration, not adversarial testing. |
| **Claude Agent SDK (Python)** | Programmatic SDK for building agents | Yes — `cwd` per query | Yes — Python controls flow | **Rejected for now.** Best API (hooks, structured output, sessions), but requires API key with pay-per-token billing. OAuth from Max subscription is explicitly not permitted with the SDK per [Anthropic's legal docs](https://code.claude.com/docs/en/legal-and-compliance). |
| **OpenClaw + Lobster** | Open-source agent platform with YAML workflow engine | Yes — separate workspaces | Yes — YAML-defined pipelines | **Rejected for now.** The Lobster workflow engine is architecturally ideal — deterministic YAML pipelines with loop/retry and approval gates. But it requires running an OpenClaw gateway daemon, learning a new DSL, and is designed as a personal agent platform (Discord/Telegram), not a dev tool harness. Overkill for 3 sequential agents. |
| **CrewAI** | Role-based multi-agent framework | Partial | Yes | **Rejected.** Designed for general LLM agents, not coding agents with file system tools. |
| **Multiclaude / Gas Town** | Claude Code swarm orchestrators | Partial | No — LLM delegation | **Rejected.** Designed for parallel coding on the same codebase. |
| **Ruflo** | Enterprise Claude orchestration | Yes | Yes | **Possible future option.** Heavyweight for current needs. |
| **`claude -p` via Python subprocess** | Headless Claude Code invoked from Python | Yes — `--cwd` per agent | Yes — Python controls flow | **Chosen.** Uses Max subscription. Python orchestration. Full isolation. No additional cost. |

### Authentication paths evaluated

| Path | Auth | Billing | Programmatic? | Verdict |
|---|---|---|---|---|
| **Claude Code interactive** (3 terminals) | Max OAuth | Subscription | No — manual | Good for first test, doesn't scale |
| **`claude -p` via bash** | Max OAuth | Subscription | Yes — bash | Works but bash is painful for file ops |
| **`claude -p` via Python subprocess** | Max OAuth | Subscription | Yes — Python | **Chosen.** Best balance of cost, control, and simplicity |
| **Agent SDK (Python)** | API key | Pay-per-token | Yes — native Python | Best API but costs money per run |

### Why `claude -p` via Python subprocess wins

1. **No additional cost** — covered by Max subscription
2. **Python orchestration** — `pathlib`, `shutil`, `json`, proper error handling, not bash
3. **Full isolation** — each agent gets its own `--cwd`
4. **Structured output** — `--output-format json` parsed with `json.loads()`
5. **ToS compliant** — `claude -p` IS Claude Code, just non-interactive
6. **Simple** — no new frameworks, no daemons, no YAML DSL

What you lose vs Agent SDK:
- No hooks/callbacks (can't programmatically verify Reproducer read contracts.md)
- No mid-stream inspection (get final result only)
- No native Python objects (parse JSON instead)

None of these are blocking for the current use case.

### How OpenClaw handles the same orchestration (for reference)

OpenClaw's Lobster workflow engine uses a similar pattern but in YAML:
- Each agent (programmer, reviewer) has its own session key and workspace
- The YAML workflow defines sequential steps with loop/retry
- Results pass between steps via `stdin/stdout` piping and variable substitution
- Loop condition evaluates structured JSON output (e.g., `approved: true`)
- The workflow re-executes from step one each iteration (same as our "fresh start" approach)
- Key insight: *"Don't orchestrate with LLMs. Use code for routing, LLMs for creative work."*

---

## ToS Compliance (Verified March 2026)

Per [Anthropic's legal and compliance docs](https://code.claude.com/docs/en/legal-and-compliance) and the [Consumer Terms of Service](https://www.anthropic.com/legal/consumer-terms):

### The Rule (as of Feb 18, 2026)
OAuth tokens from Free/Pro/Max subscriptions can **only** be used with Claude Code and Claude.ai. Using them in any other product, tool, or service — including Anthropic's own Agent SDK — violates the Consumer Terms of Service. Anthropic deployed server-side enforcement on Jan 9, 2026 and formalized the policy in documentation on Feb 17-18, 2026.

### What's Allowed
- **Claude Code** (terminal, VS Code, JetBrains, desktop, web) with Max subscription
- **`claude -p`** (headless mode) — this IS Claude Code, just non-interactive. Covered by subscription.
- **Agent SDK and custom tools** with **API keys** from Claude Console (pay-per-token)

### What's Banned
- Routing Max/Pro/Free OAuth tokens through **third-party tools** (OpenClaw, OpenCode, Cline, etc.)
- Using subscription OAuth with the **Agent SDK**
- Any third-party developer offering "Log in with Claude.ai"
- Token arbitrage (subscription pricing for API-scale workloads)

### Our Approach
We use `claude -p` (Claude Code headless mode) under Max subscription. No Agent SDK, no third-party harnesses, no additional cost, fully compliant. Sequential rounds of 3 agents for personal development is "ordinary, individual usage" per the [acceptable use policy](https://code.claude.com/docs/en/legal-and-compliance).

### Gray Area
The legal docs state that "advertised usage limits for Pro and Max plans assume ordinary, individual usage." Running dozens of parallel agents 24/7 could be questioned. A sequential 3-agent loop for personal dev work is clearly within bounds.

### Sources
- [Legal and compliance - Claude Code Docs](https://code.claude.com/docs/en/legal-and-compliance)
- [Anthropic clarifies ban - The Register (Feb 2026)](https://www.theregister.com/2026/02/20/anthropic_clarifies_ban_third_party_claude_access/)
- [Anthropic cracks down - VentureBeat](https://venturebeat.com/technology/anthropic-cracks-down-on-unauthorized-claude-usage-by-third-party-harnesses)

---

## Implementation Plan

### What to build

#### 1. Enhanced interaction docs
For each existing interaction, add:
- `contracts.md` — exact code snippets (SDK calls, API shapes, component props)
- `assertions.md` — runnable verification commands
- `references-resolved.md` — inlined external code (only where external refs exist)

Prioritize the most failure-prone interactions first — those with external SDK usage, external references, and complex component structures.

#### 2. Agent guide files
- `docs/reproduction-guide.md` — Instructions for the Reproducer agent
- `docs/auditor-guide.md` — Instructions for the Auditor agent

#### 3. Orchestrator script: `harness.py`

```python
import subprocess, json, shutil, tempfile, os
from pathlib import Path

def run_agent(prompt: str, cwd: str, tools: list[str], timeout: int = 600) -> dict:
    """Run claude -p as subprocess. Uses Max subscription auth."""
    result = subprocess.run(
        ["claude", "-p", prompt, "--output-format", "json",
         "--allowedTools", ",".join(tools)],
        cwd=cwd, capture_output=True, text=True, timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Agent failed: {result.stderr}")
    return json.loads(result.stdout)

def main():
    original = Path("/path/to/your/project").resolve()
    reports = original / "docs" / "reproduction-reports"
    reports.mkdir(parents=True, exist_ok=True)
    guide = (original / "docs" / "reproduction-guide.md").read_text()

    for round_num in range(1, 6):
        print(f"\n=== Round {round_num} ===")

        # 1. Clean slate
        repro = Path(tempfile.mkdtemp()) / "reproduction"
        repro.mkdir()
        shutil.copytree(original / "docs", repro / "docs")

        # 2. Reproducer (isolated — only sees docs/)
        print("Running Reproducer...")
        run_agent(guide, str(repro),
                  ["Read","Write","Edit","Bash","Glob","Grep"])

        # 3. Auditor (sees both directories)
        print("Running Auditor...")
        audit_prompt = f"""Compare original at {original} vs reproduction at {repro}.
Diff codebases (ignore docs/, node_modules/, __pycache__/, dist/, .env).
Read {repro}/reproduction-report.md.
Classify each failure. Write analysis to {reports}/round-{round_num}-audit.md.
Write amendments to {reports}/round-{round_num}-amendments.md.
If zero failures: write '## CONVERGED' in the audit file."""
        run_agent(audit_prompt, str(original),
                  ["Read","Write","Glob","Grep","Bash(diff *)","Bash(find *)"])

        # 4. Check convergence
        audit_file = reports / f"round-{round_num}-audit.md"
        if audit_file.exists() and "## CONVERGED" in audit_file.read_text():
            print(f"\nCONVERGED after {round_num} round(s)!")
            return

        # 5. User reviews amendments
        amend_file = reports / f"round-{round_num}-amendments.md"
        print(f"\nReview: {audit_file}")
        print(f"Amendments: {amend_file}")
        choice = input("Apply? (y/n/edit): ").strip().lower()

        if choice == "y":
            run_agent(f"Apply amendments from {amend_file} to docs/interactions/.",
                      str(original), ["Read","Write","Edit"])
        elif choice in ("e", "edit"):
            os.system(f'code "{amend_file}"')
            input("Press Enter when done...")
            run_agent(f"Apply amendments from {amend_file} to docs/interactions/.",
                      str(original), ["Read","Write","Edit"])
        else:
            print("Stopped.")
            return

        shutil.rmtree(repro.parent, ignore_errors=True)

    print("Did not converge after 5 rounds.")

if __name__ == "__main__":
    main()
```

#### 4. Updated project instruction rules
Add three new rules for future development:
- **Contracts rule** — Create `contracts.md` with exact code for every code-touching interaction
- **Assertions rule** — Create `assertions.md` with runnable checks
- **Resolve References rule** — Never leave external references unresolved; inline critical code

---

## Future Evolution

### Short-term improvements
- **Code snapshots** — For complex files, include expected file content (or SHA hash) in assertions
- **Diff-based changes** — `changes.md` could include actual diffs, not just file names
- **Dependency pinning** — Pin exact versions in contracts (e.g., `somelib==1.2.3`)

### Medium-term: Agent SDK migration
Once the process is stable and you want to run it frequently:
- Get an API key from Claude Console
- Migrate from `subprocess.run` to `claude_agent_sdk.query()`
- Add hooks to verify the Reproducer reads contracts.md before implementing
- Add mid-stream monitoring to catch the agent going off-track

### Long-term: OpenClaw / Lobster
If this becomes a repeatable process across many projects:
- OpenClaw's Lobster workflow engine provides deterministic YAML pipelines with loop/retry
- YAML-defined workflows are version-controllable and reviewable
- The `code -> review -> test` pipeline pattern is architecturally identical to the `reproduce -> audit -> amend` loop
- Would also enable running the harness as a CI/CD step

### Speculative: Spec-as-source
The ultimate evolution — inspired by GitHub Spec Kit and spec-driven development:
- Interaction docs become the **primary artifact**, not the code
- Code is always generated from docs, never hand-written
- Every change starts as a doc change, then regeneration
- This is the "docs as single source of truth" principle taken to its logical conclusion

---

## Convergence Criteria

The system has converged when:
1. Reproducer completes all N interactions without stopping
2. All assertions in every `assertions.md` pass
3. Auditor finds zero semantic diffs between original and reproduced
4. No doc amendments needed
5. Build commands succeed in the reproduction (e.g., frontend build, server imports)

---

## Sources

**Spec-driven development:**
- [GitHub Spec Kit](https://github.com/github/spec-kit) — spec-driven development toolkit
- [Spec-Driven Development guide](https://github.com/github/spec-kit/blob/main/spec-driven.md)
- [Spec-driven development (Thoughtworks)](https://thoughtworks.medium.com/spec-driven-development-d85995a81387)

**Agent standards:**
- [AGENTS.md](https://agents.md/) — open format for guiding coding agents
- [How to write a great agents.md](https://github.blog/ai-and-ml/github-copilot/how-to-write-a-great-agents-md-lessons-from-over-2500-repositories/)

**Claude tooling:**
- [Claude Code headless mode](https://code.claude.com/docs/en/headless) — `claude -p` CLI reference
- [Claude Agent SDK](https://platform.claude.com/docs/en/agent-sdk/overview) — Python/TypeScript SDK
- [Agent Teams](https://code.claude.com/docs/en/agent-teams) — multi-session coordination (evaluated, not chosen)
- [Legal and compliance](https://code.claude.com/docs/en/legal-and-compliance) — auth requirements and ToS

**Multi-agent frameworks evaluated:**
- [OpenClaw + Lobster pipeline](https://dev.to/ggondim/how-i-built-a-deterministic-multi-agent-dev-pipeline-inside-openclaw-and-contributed-a-missing-4ool)
- [OpenClaw multi-agent routing](https://docs.openclaw.ai/concepts/multi-agent)
- [Multi-agent orchestration comparison (Shipyard)](https://shipyard.build/blog/claude-code-multi-agent/)

**Benchmarks:**
- [SWE-bench](https://www.swebench.com/) — containerized code evaluation harness
- [Reproducible Builds](https://reproducible-builds.org/) — deterministic build practices
