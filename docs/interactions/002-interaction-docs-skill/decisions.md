# Decisions

## 1. Three new file types added

**Context:** The original 6-file format (request, plan, decisions, changes, outcome, paper-trail) was missing critical reproducibility information.

**Decision:** Added three new optional files:
- `contracts.md` — exact code snippets, SDK signatures, API shapes, component props, package versions
- `assertions.md` — runnable verification commands (file existence, import checks, build checks, content checks)
- `references-resolved.md` — inlined code from external projects that agents wouldn't have access to

**Reasoning:** The harness revealed that the Reproducer agent's most common failure mode was guessing SDK method names, return types, and API shapes. These three files directly address the top failure categories from the auditor's taxonomy.

## 2. Made skill fully generic

**Context:** The original SKILL.md contained project-specific examples.

**Decision:** Replaced all examples with generic placeholder patterns that work for any tech stack.

**Reasoning:** The skill needs to be copyable into any repo. Project-specific examples would confuse agents working on different codebases and defeat the purpose of a reusable traceability system.

## 3. Kept new files optional

**Context:** Not every interaction needs contracts or assertions.

**Decision:** contracts.md, assertions.md, and references-resolved.md are all optional. Only create them when relevant information exists.

**Reasoning:** Simple interactions (like writing docs or renaming files) don't have SDK contracts or external references. Forcing empty files would add noise.
