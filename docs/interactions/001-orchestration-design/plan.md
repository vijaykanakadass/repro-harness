# Plan

## Context
The user wanted a technical reference document for the multi-agent orchestration harness. Initially built as a reference-style page, the user clarified they wanted a ground-up educational document that teaches concepts they're not familiar with.

## Approach
Create a two-file webpage:
- `docs/orchestration-technical-doc/styles.css` — Dark theme with agent-specific color coding
- `docs/orchestration-technical-doc/index.html` — 10-section educational document

## Sections (ground-up order)
1. What is an Agent? — Interactive vs headless, the contractor analogy
2. Invoking an Agent — `claude -p` flags, JSON output
3. subprocess.run — What it does, blocking nature, each parameter
4. What Orchestration Means — Conductor analogy, why code orchestrates not AI
5. How Agents Communicate — File-based, no direct communication
6. Sessions — `--resume`, when to use vs not
7. Isolation — Separate directories, tool restrictions
8. Loops & Convergence — Feedback loop, convergence criteria, max rounds
9. Putting It All Together — Full harness.py annotated with references to earlier sections
10. Alternatives — Agent SDK, Agent Teams, OpenClaw, why `claude -p` was chosen

## Verification
- Open index.html in browser, all 10 sections render
- Sticky nav highlights current section on scroll
