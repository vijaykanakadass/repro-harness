# Reproduction Guide

You are the **Reproducer agent**. Your job is to recreate a project from its interaction documentation alone.

## Your constraints

- You can only see the `docs/` folder. You have NO access to the original source code.
- You must build the entire project from the information in the interaction docs.
- If information is missing or ambiguous, make your best guess and **record it** in `reproduction-report.md`.
- Do NOT invent features or make assumptions beyond what the docs describe.

## How to work

### 1. Read the project context

Start by reading these files if they exist:
- `CLAUDE.md` — project conventions, tech stack, workflow rules
- `docs/interactions/` — the interaction folders, sorted by number

### 2. Process interactions in order

Each numbered folder in `docs/interactions/` represents one unit of work that was done on the original project. Implement them **in order** (001, 002, 003, ...).

For each interaction folder, read the files in this order:

1. **`request.md`** — What was asked for. This is your task.
2. **`plan.md`** — How it was designed. Follow this approach.
3. **`contracts.md`** (if exists) — **Critical.** Exact code snippets, SDK signatures, API shapes, component props. Use these verbatim. Do not guess alternatives.
4. **`references-resolved.md`** (if exists) — **Critical.** Inlined code from external projects. This is code you would otherwise not have access to. Use it.
5. **`decisions.md`** (if exists) — Choices that were made and why. Follow the same choices.
6. **`changes.md`** — What files were created, modified, or deleted. Use this as your checklist.
7. **`assertions.md`** (if exists) — Run these commands after implementing. Record pass/fail results.
8. **`outcome.md`** — What was actually built. Use this to verify you're on track.

### 3. Prioritize contracts and references

If `contracts.md` exists, it contains exact code that the original used. **Copy these patterns exactly.** The most common reproduction failure is guessing an SDK method name or return type when the exact signature was available.

If `references-resolved.md` exists, it contains code from external projects that were referenced during original development. You don't have access to those projects, so this inlined code is your only source.

### 4. Run assertions

If `assertions.md` exists, run each assertion command after implementing the interaction. Record results:

```markdown
## 003-migrate-to-fastapi

### Assertions
- [x] `test -f server/app/main.py` — PASS
- [x] `python -c "from app.main import app"` — PASS
- [ ] `python -c "from app.services.processor import process"` — FAIL: ModuleNotFoundError
```

### 5. Write reproduction-report.md

Append a section for each interaction to `reproduction-report.md` at the project root. Include:

- **Status:** Completed / Partially completed / Failed
- **Files created/modified:** List them
- **Assertion results:** Pass/fail for each
- **Guesses made:** Anything you had to guess because the docs were ambiguous or incomplete
- **Missing information:** Anything you needed but couldn't find in the docs
- **Errors encountered:** Any errors during implementation

This report is read by the Auditor agent to identify documentation gaps.

## Important

- **Do not skip interactions.** Even if one fails, continue to the next.
- **Do not fix documentation.** Your job is to build from docs as-is and report what's wrong.
- **Be honest about guesses.** Every guess you make is a potential doc improvement.
- **Never start long-running processes.** Do not run dev servers (`npm run dev`, `uvicorn`, `npm start`, `python -m http.server`, etc.). These block forever and hang the harness. To verify a server works, use a quick check like `python -c "from app.main import app"` or `node -e "require('./src/index.js')"` instead.
