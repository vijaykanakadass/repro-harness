# Repro Harness

> Test whether your project's docs are good enough for a fresh AI agent to rebuild it from scratch.

## The Problem

AI coding agents (like Claude Code) help you build software fast — but they forget everything between sessions. To preserve institutional knowledge, you can document every interaction: what was asked, what was planned, what decisions were made, what code was written.

But **are those docs precise enough?** If you handed them to a fresh agent that had never seen your code, could it rebuild the project?

Usually not. Plans describe intent in prose ("create a job and check its status") but miss exact SDK signatures, return types, and attribute names. A reproducing agent guesses `.id` when the SDK actually returns `.request_id`. The docs were *narratives*, not *specifications*.

**Repro Harness** closes that gap automatically. It runs a feedback loop: reproduce → find gaps → fix docs → reproduce again — until the docs are precise enough for perfect reproduction.

## How It Works

Three agents work in a loop:

```
┌─────────────────────────────────────────────────────┐
│                    ROUND N                           │
│                                                      │
│  1. REPRODUCER                                       │
│     Reads only docs/. Builds the project from        │
│     scratch. Records what it guessed and what failed.│
│                                                      │
│  2. AUDITOR                                          │
│     Compares original vs reproduction. Classifies    │
│     every difference. Proposes doc amendments.        │
│                                                      │
│  3. APPLICATOR                                       │
│     Applies approved amendments to the original      │
│     project's docs.                                  │
│                                                      │
│  → If CONVERGED: stop. Docs are sufficient.          │
│  → If not: go to ROUND N+1 with improved docs.      │
└─────────────────────────────────────────────────────┘
```

Each round creates a fresh directory. The Reproducer never sees the original code — only `docs/`. Previous rounds are preserved for inspection.

## Prerequisites

- **Python 3.11+**
- **Claude Code CLI** — the `claude` command must be available in your PATH
- **Anthropic Max subscription** — required for `claude -p` (headless mode)
- **A project with interaction docs** — your project must have `docs/interactions/` with numbered folders

## Quickstart

### 1. Install the interaction-docs skill in your project

```bash
cp -r repro-harness/skill/interaction-docs/ your-project/.claude/skills/
```

This skill instructs Claude Code to create interaction documentation for every task.

### 2. Set up your project's CLAUDE.md

Copy the template and customize it:

```bash
cp repro-harness/templates/CLAUDE.md.template your-project/CLAUDE.md
```

Replace all `[BRACKETED PLACEHOLDERS]` with your project's details.

### 3. Build your project with interaction docs

Use Claude Code normally. The skill will create `docs/interactions/001-description/`, `002-description/`, etc. as you work. Each folder captures the request, plan, decisions, changes, and outcome.

### 4. Run the harness

```bash
python /path/to/repro-harness/harness.py /path/to/your/project
```

The harness will:
1. Discover all interaction folders
2. Spin up a Reproducer agent to build from docs alone
3. Run an Auditor to compare original vs reproduction
4. Propose doc amendments to close gaps
5. Loop until convergence (or max rounds)

## CLI Reference

```
python harness.py <original> [options]

positional arguments:
  original              Path to the original project
                        (must contain docs/interactions/)

options:
  --repro PATH          Base directory for reproduction attempts.
                        Each round creates round-1/, round-2/, etc.
                        If omitted, a temp directory is used.

  --max-rounds N        Maximum rounds before stopping (default: 5)

  --timeout SECONDS     Timeout per agent call (default: 1800)

  --auto-apply          Apply amendments without user review
                        (default: interactive approval)
```

### Examples

```bash
# Basic run (temp directory, interactive)
python harness.py /path/to/project

# Specify reproduction directory
python harness.py /path/to/project --repro ./repro-output

# Fully automated, 3 rounds max
python harness.py /path/to/project --auto-apply --max-rounds 3

# Longer timeout for complex projects
python harness.py /path/to/project --timeout 3600
```

## Setup Guide

### Step 1: Install the interaction-docs skill

The skill goes in your project's `.claude/skills/` directory:

```bash
mkdir -p your-project/.claude/skills/
cp -r repro-harness/skill/interaction-docs/ your-project/.claude/skills/
```

This is a non-user-invocable skill — Claude Code loads it automatically and follows the interaction documentation workflow for every task.

### Step 2: Create your CLAUDE.md

Your project needs a `CLAUDE.md` at the root. Use the provided template:

```bash
cp repro-harness/templates/CLAUDE.md.template your-project/CLAUDE.md
```

Customize the placeholders: tech stack, code conventions, folder structure. The workflow rules (sections 1-9) should stay as-is — they define the interaction documentation format.

### Step 3: Build with interaction docs

As you develop your project with Claude Code, the skill ensures every task creates a numbered interaction folder in `docs/interactions/`. The key files for reproduction are:

| File | Purpose | Critical for reproduction? |
|------|---------|---------------------------|
| `request.md` | What was asked | Context |
| `plan.md` | How it was designed | Architecture decisions |
| `contracts.md` | Exact SDK signatures, API shapes | **Yes — prevents guessing** |
| `references-resolved.md` | Inlined external code | **Yes — prevents missing refs** |
| `decisions.md` | Choices and trade-offs | Context |
| `changes.md` | Files created/modified | Checklist |
| `assertions.md` | Verification commands | **Yes — catches errors** |
| `outcome.md` | What was built | Verification |

### Step 4: Run the harness

See [CLI Reference](#cli-reference) above. After each round, you can:
- Review the reproduction in `round-N/`
- Read the audit at `docs/reproduction-reports/round-N-audit.md`
- Approve, edit, or reject proposed amendments

## How the Feedback Loop Works

**Round 1:** The Reproducer builds from your current docs. It probably fails on some interactions — guessing SDK attribute names, missing external references, etc. It writes `reproduction-report.md` documenting every guess and failure.

**Auditor:** Compares the reproduction against your original project. Classifies each difference:

| Category | Meaning | Fix goes in |
|---|---|---|
| Missing info | Docs don't mention something needed | `contracts.md` |
| Ambiguous info | Docs are vague, agent guessed wrong | `contracts.md` |
| Unresolved reference | "Port from X" but X isn't available | `references-resolved.md` |
| Implicit knowledge | Agent knew something not in docs | `contracts.md` |
| Wrong info | Docs state something incorrect | Correct the relevant file |
| Missing assertion | Bug exists but no assertion catches it | `assertions.md` |
| Ordering gap | Interaction N depends on non-adjacent interaction | `plan.md` |
| Version mismatch | Different dependency version | `contracts.md` |

**Applicator:** Takes approved amendments and adds `contracts.md`, `assertions.md`, `references-resolved.md` to the interaction folders that need them.

**Round 2+:** The Reproducer tries again with improved docs. Fewer failures. Repeat until convergence — zero semantic differences and all assertions pass.

## FAQ

**What counts as "convergence"?**
The Auditor writes `## CONVERGED` in its audit file when: zero semantic differences between original and reproduction, all assertions pass, and no amendments needed.

**What if the Reproducer times out?**
It records the timeout in `reproduction-report.md` and moves to the next interaction. Use `--timeout` to increase the per-agent time limit. The default is 1800 seconds (30 minutes).

**Can I run this on any project?**
Yes, as long as it has `docs/interactions/` with numbered folders following the interaction format. The project can use any tech stack.

**Does this cost money?**
It uses `claude -p` under your Anthropic Max subscription — no additional per-token cost. Each round spawns multiple `claude` subprocess calls.

**Can I run this in CI?**
Yes, with `--auto-apply`. However, note that each round can take 30+ minutes depending on project size.

**What if I don't have contracts.md or assertions.md yet?**
That's fine — the harness will identify exactly which interactions need them. The Auditor proposes amendments to add them. That's the whole point.

## Architecture

See [docs/design.md](docs/design.md) for the full architecture document, including:
- Why three agents instead of one
- Why `claude -p` subprocess instead of Agent SDK
- Failure classification taxonomy
- Convergence criteria
- ToS compliance analysis

## License

MIT — see [LICENSE](LICENSE).
