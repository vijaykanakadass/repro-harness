# CLAUDE.md

## Guiding Principle

The `docs/` folder is the single source of truth. The entire codebase should be re-creatable from docs alone — by a developer or AI who has never seen the code. Never condense or summarize — keep full detail.

## What This Project Is

A multi-agent reproduction harness that tests whether a project's interaction documentation is precise enough for a fresh AI agent to rebuild the codebase from scratch. Three agents (Reproducer, Auditor, Applicator) work in a feedback loop until docs converge to sufficient precision.

## Tech Stack

- **Language:** Python 3.11+ (harness orchestrator)
- **Runtime dependency:** Claude Code CLI (`claude -p` headless mode)
- **Subscription:** Anthropic Max (for `claude -p` access)

## Project Structure

```
repro-harness/
├── harness.py                 Orchestrator script (entry point)
├── guides/
│   ├── reproduction-guide.md  Reproducer agent prompt
│   └── auditor-guide.md       Auditor agent prompt
├── skill/
│   └── interaction-docs/      Drop-in Claude Code skill
├── templates/
│   ├── CLAUDE.md.template     Template for target projects
│   └── interaction/           Skeleton interaction folder
├── docs/
│   ├── design.md              Architecture and design decisions
│   └── interactions/          This project's own development history
└── example/
    └── README.md              Walkthrough with a toy project
```

## Workflow Rules

### 1. Interaction Folder
Create a numbered folder in `docs/interactions/` for every task: `NNN-short-description/`

### 2. Request
Save what the user asked in `request.md`.

### 3. Blueprint
Before writing any code, create a plan in `plan.md`. Include: context, approach, files to create/modify/delete, verification steps.

### 4. Plan Detail
Keep full implementation detail in plans — architecture decisions, API shapes, component structure, data flow. Never condense.

### 5. Green Light
Do not implement until the user approves the plan.

### 6. Decisions
Record choices made during the interaction in `decisions.md`. Include: context, options considered, decision, reasoning, consequences.

### 7. Changes
Record files created, modified, or deleted in `changes.md`.

### 8. Outcome
Write what was actually built in `outcome.md`.

### 9. Paper Trail
Report which interaction folder was created or updated. Use "Report" not "Summarize".

## Code Conventions

### Python
- Type hints where helpful
- `snake_case` for functions/variables, `PascalCase` for classes
- Zero external dependencies — stdlib only
- Cross-platform (Windows + Unix)
