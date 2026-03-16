---
name: interaction-docs
description: >
  Use this skill for EVERY task — before writing any code, create an interaction folder
  in docs/interactions/ and record the request, plan, decisions, changes, and outcome.
  This ensures full traceability so the codebase can be recreated from docs alone.
user-invocable: false
---

# Interaction Documentation Workflow

**Guiding principle:** The `docs/` folder is the single source of truth. Every interaction — from request through outcome — must be recorded in enough detail that the entire codebase could be re-created from `docs/` alone, by a developer (or AI) who has never seen the code. When in doubt, include more detail, not less. Never condense or summarize — the user can always summarize later with LLMs.

## Interaction Folder Structure

Every task is recorded as a numbered interaction in `docs/interactions/NNN-short-description/`. Each interaction folder contains up to nine files:

| File | Purpose | Required? |
|------|---------|-----------|
| `request.md` | What the user asked for | Always |
| `plan.md` | The approach designed before implementation | For non-trivial tasks |
| `contracts.md` | Exact code snippets: SDK calls, API shapes, component props, data structures, return types | When code integrates with SDKs, APIs, or external systems |
| `references-resolved.md` | Inlined code from external projects referenced in the plan | When plan references code outside this repo |
| `decisions.md` | Choices made during this interaction (with full context, alternatives, trade-offs) | When choices were made |
| `changes.md` | Files created, modified, or deleted, and why | Always |
| `assertions.md` | Runnable verification commands that prove the implementation is correct | For code-touching interactions |
| `outcome.md` | What was actually built, verification results | Always |
| `paper-trail.md` | Summary table: which files exist in this folder and a one-line summary of each | Always (written last) |

## Rules

1. **Interaction folder** — Create `docs/interactions/NNN-description/` for every task. Number sequentially based on the last folder. Even small config changes get an interaction folder.
2. **Request** — Record what the user asked for in `request.md` before starting work.
3. **Blueprint** — Plan before coding. For non-trivial tasks, write the full plan to `plan.md` and get user approval before implementing.
4. **Plan detail** — Plans must include: context (why), approach (step by step), files to modify/create, and verification steps. Keep full detail — architecture decisions, API shapes, component structure, data flow. Do not condense.
5. **Green Light** — Get approval before implementing. Present the plan and wait for user confirmation.
6. **Decisions** — Record every choice in `decisions.md` within the interaction folder. Include: date, status, context, decision, alternatives considered with reasons for rejection, and consequences. Keep full detail.
7. **Changes** — Record all file changes in `changes.md` — what was created, modified, or deleted, and why.
8. **Assertions** — For code-touching interactions, write `assertions.md` with runnable commands that verify correctness. See [Assertions](#assertions) below.
9. **Outcome** — After implementation, write `outcome.md` noting what was actually built and verification results.
10. **Paper Trail** — At the end of every task, write `paper-trail.md` inside the interaction folder with a summary table listing each file and a one-line description. Also report to the user which interaction folder was created or updated.

## Contracts (`contracts.md`)

When an interaction integrates with a third-party SDK, external API, or creates components with specific interfaces, write `contracts.md` with the exact code contracts. LLMs cannot reliably guess uncommon SDK interfaces — they will default to common patterns (e.g., `.status` instead of `.job_state`, `.id` instead of `.request_id`) which may be wrong.

Include the following as applicable:

### Method signatures
Show the exact call pattern, not just a description of what happens:
```
# GOOD — exact signatures, a recreating agent can copy this
result = client.some_service.create(name="test", format="json")
result.upload(file_path)
result.start()
status = result.get_status()

# BAD — describes what happens but not how
# "Create a resource, upload the file, start processing, check status"
```

### Return types and attribute names
Document what objects are returned and what attributes/methods they have:
```
# get_status() returns object with .state (NOT .status)
# .state values: "Completed", "Failed" (capitalized, not lowercase)
# download(path) writes to file, does NOT return bytes
```

### API pattern
State explicitly whether the SDK uses:
- **Stateful object pattern:** `obj = create(); obj.method()` — methods on the returned object
- **Stateless ID pattern:** `id = create(); client.method(id=id)` — pass ID back to client methods
- **Builder pattern:** `client.thing().with_x().with_y().execute()`

### Component interfaces
For UI components or API endpoints, document the exact props/request/response shapes:
```
# FileUploader props
# onComplete: (id: string) => void
# maxSizeMB: number (default 100)

# POST /api/resources  →  { id: string }
# GET /api/resources/:id  →  { status, progress, result }
```

### Package versions
Pin the SDK/library version so the recreating agent installs the same version:
```
some-sdk==2.1.0
```

### Configuration
Document env vars, auth patterns, and initialization:
```
client = SomeSDK(api_key=os.getenv("SOME_API_KEY"))
# Env var: SOME_API_KEY
```

## References Resolved (`references-resolved.md`)

When a plan says "port from X" or "based on the implementation in Y" where X/Y are files outside this repo, a reproducing agent won't have access to them. Create `references-resolved.md` and inline the critical code.

```markdown
## Source: `/path/to/external/project/processor.py`
Referenced in plan.md: "port the processing pipeline from the reference project"

\```python
# Lines 45-92 — the core processing logic
def process(input_path: str, lang: str = "en"):
    client = SomeSDK(api_key=os.getenv("API_KEY"))
    job = client.create_job(...)
    ...
\```
```

Rules:
- Only inline code that is **directly referenced** in the plan — don't dump entire files
- Include the source path and which part of the plan references it
- If the reference is to documentation (not code), quote the relevant section

## Assertions (`assertions.md`)

Write runnable commands that verify the implementation is correct. These serve two purposes: (1) catch bugs during development, and (2) enable automated reproduction to verify a fresh build matches the original.

### Types of assertions

**File existence:**
```bash
# These files must exist after this interaction
test -f src/components/MyComponent.jsx
test -f src/services/processor.py
```

**Import checks:**
```bash
# Module imports must work without errors
python -c "from src.services.processor import process"
```

**Build checks:**
```bash
# Project must build without errors
npm run build
# or: pip install -e . && python -m pytest --collect-only
```

**Content checks:**
```bash
# processor.py must use .request_id, NOT .id
grep -q "request_id" src/services/processor.py
```

**API checks:**
```bash
# Health endpoint must respond
python -c "
from app import create_app
from test_utils import TestClient
client = TestClient(create_app())
assert client.get('/health').status_code == 200
"
```

Rules:
- Every assertion must be a command that exits 0 on success, non-zero on failure
- Test the actual behavior, not just that files exist
- Focus on things that are easy to get wrong (SDK attribute names, import paths, API routes, return types)
