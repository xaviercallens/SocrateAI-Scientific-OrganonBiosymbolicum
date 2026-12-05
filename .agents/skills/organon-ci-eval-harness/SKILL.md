---
name: organon-ci-eval-harness
description: >-
  Run the unified Organon Biosymbolicum CI/CD, skill linter, and regression
  evaluation harness (organon_ci.py). Inspired by addyosmani/agent-skills,
  google/skills, and google/agents-cli: validates SKILL.md structure, relative
  links, progressive-disclosure budgets, secret/host-path hygiene, historical
  defect evals (REV-05..REV-17), and 5-gate ext/D## branch checks.
---

# Organon Unified CI, Skill Linter & Regression Eval Harness

Synthesizes production-grade engineering tooling from **`addyosmani/agent-skills`** (`validate-skills`, `validate-reference-links`, `staged-secret-scan`, `evals/`), **`google/skills`** (`link-checker`), **`google/elephant-goldfish-model`** (`pr-scope-advisory`, `tests.yml`), and **`google/agents-cli`** into a single zero-network Python CLI: [organon_ci.py](./scripts/organon_ci.py).

---

## Core Commands

### 1. Run Built-in Unit Self-Test
```bash
python3 -P .agents/skills/organon-ci-eval-harness/scripts/organon_ci.py --selftest
```

### 2. Lint All Installed Antigravity Skills (Frontmatter + Links + Size Budget + Script Selftests + Secret Scan)
```bash
python3 -P .agents/skills/organon-ci-eval-harness/scripts/organon_ci.py \
  --lint-skills .agents/skills
```

### 3. Run Historical Skill-Impact Regression Evals (`REV-05` → `REV-17` Fixtures)
Verifies that our tooling still catches real past regressions (`D119` API scope `15-3`, `D120` zero false-positive on `F0_label_shuffled_null`, `D121` `15-4`/`15-5`/docstring near-miss #3, `D125` `17-1` `Weyl` naming overclaim, and binary-file guard `16-5`):
```bash
python3 -P .agents/skills/organon-ci-eval-harness/scripts/organon_ci.py \
  --repo . --run-evals
```

### 4. One-Command Unified 5-Gate Branch CI Before Push
Runs `writer_selfcheck.py`, `loop_preflight.py`, `ext_pr_check.py`, `check_ledger.py`, and staged-secret/binary checks in one pass with optional `--json-report`:
```bash
python3 -P .agents/skills/organon-ci-eval-harness/scripts/organon_ci.py \
  --repo . --audit-branch ext/D<NN>-<slug>
```

---

## GitHub Actions CI Template (Owner-Gated)

A portable workflow template is bundled at [organon-ci.yml](./resources/organon-ci.yml) (never committed into `ext/D##` branches; proposed for Owner Review under `.github/workflows/`). It automatically enforces on every pull request:
- `sim/writer_selfcheck.py --selftest`
- `loop_preflight.py --selftest`
- `organon_ci.py --lint-skills .agents/skills` (zero host paths, zero broken links, all skill selftests green)
- `sim/check_ledger.py` (`VERDICT: ACCEPTED`)
- Scope advisory distinguishing `ext/D##` 3-file packages from owner-gated infrastructure PRs.
