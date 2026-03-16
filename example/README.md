# Example: Running the Harness on a Toy Project

This walkthrough shows how to set up a small project with interaction docs and run the reproduction harness on it.

## The Scenario

You're building a CLI calculator with Python. You use Claude Code with the interaction-docs skill installed. Over two sessions, you create the project.

## Step 1: Project Setup

Your project looks like this after development:

```
my-calculator/
├── CLAUDE.md
├── .claude/
│   └── skills/
│       └── interaction-docs/
│           └── SKILL.md          (copied from repro-harness/skill/)
├── calc.py                        (the calculator)
├── test_calc.py                   (tests)
└── docs/
    └── interactions/
        ├── 001-initial-setup/
        │   ├── request.md
        │   ├── plan.md
        │   ├── changes.md
        │   ├── outcome.md
        │   └── paper-trail.md
        └── 002-add-operations/
            ├── request.md
            ├── plan.md
            ├── contracts.md
            ├── assertions.md
            ├── changes.md
            ├── outcome.md
            └── paper-trail.md
```

## Step 2: Interaction Docs Content

### `001-initial-setup/request.md`
```markdown
# Request
Create a Python CLI calculator that takes two numbers and an operator from the command line.
```

### `001-initial-setup/plan.md`
```markdown
# Plan
## Approach
1. Create calc.py with argparse for CLI args: num1, operator, num2
2. Support +, -, *, / operations
3. Print the result to stdout
4. Create test_calc.py with basic tests
```

### `001-initial-setup/changes.md`
```markdown
# Changes
## Created
| File | Purpose |
|------|---------|
| `calc.py` | CLI calculator with argparse, supports +, -, *, / |
| `test_calc.py` | Unit tests for all four operations |
```

### `002-add-operations/contracts.md`
```markdown
# Contracts
## Method Signatures
```python
# calc.py exposes calculate() for testing
def calculate(a: float, b: float, op: str) -> float:
    """Returns result. Raises ValueError for unknown ops, ZeroDivisionError for /0."""
```

## CLI Interface
```
python calc.py 10 + 5    →  stdout: "15.0"
python calc.py 10 / 0    →  stderr: "Error: division by zero", exit code 1
python calc.py 10 % 5    →  stderr: "Error: unknown operator: %", exit code 1
```
```

### `002-add-operations/assertions.md`
```markdown
# Assertions
```bash
# calc.py must exist
test -f calc.py

# calculate() must be importable
python -c "from calc import calculate"

# Basic operations must work
python -c "from calc import calculate; assert calculate(10, 5, '+') == 15.0"
python -c "from calc import calculate; assert calculate(10, 5, '-') == 5.0"
python -c "from calc import calculate; assert calculate(10, 5, '*') == 50.0"
python -c "from calc import calculate; assert calculate(10, 5, '/') == 2.0"

# Power operation (added in this interaction)
python -c "from calc import calculate; assert calculate(2, 3, '**') == 8.0"

# Modulo operation (added in this interaction)
python -c "from calc import calculate; assert calculate(10, 3, '%') == 1.0"

# Tests must pass
python -m pytest test_calc.py
```
```

## Step 3: Run the Harness

```bash
python /path/to/repro-harness/harness.py /path/to/my-calculator --repro ./repro-test
```

**What happens:**

1. **Round 1 — Reproducer runs:**
   - Reads `CLAUDE.md` and `docs/interactions/`
   - Implements interaction 001: creates `calc.py` and `test_calc.py`
   - Implements interaction 002: adds `**` and `%` operations
   - Runs assertions from `002-add-operations/assertions.md`
   - Writes `reproduction-report.md`

2. **Round 1 — Auditor compares:**
   - Diffs `my-calculator/calc.py` vs `repro-test/round-1/calc.py`
   - Maybe finds: Reproducer used `sys.argv` instead of `argparse` (because `001-initial-setup` didn't have `contracts.md`)
   - Proposes amendment: add `contracts.md` to `001-initial-setup` documenting the argparse CLI interface

3. **You review and approve the amendment**

4. **Round 2 — Reproducer tries again with improved docs:**
   - Now has `contracts.md` for interaction 001 with exact argparse usage
   - Builds correctly
   - All assertions pass

5. **Round 2 — Auditor finds zero semantic differences:**
   - Writes `## CONVERGED` in audit file
   - Harness stops

## What You Learned

- Interaction 001 was missing `contracts.md` — the CLI interface wasn't specified precisely enough
- The harness automatically identified this gap and proposed the fix
- After one round of amendments, the docs were sufficient for perfect reproduction

## Key Takeaways

1. **`contracts.md` prevents guessing** — without it, the Reproducer has to guess implementation details
2. **`assertions.md` catches errors** — even if the Reproducer's code looks different, assertions verify correctness
3. **The loop converges fast** — most projects converge in 2-3 rounds
4. **You don't need perfect docs upfront** — the harness tells you exactly what's missing
