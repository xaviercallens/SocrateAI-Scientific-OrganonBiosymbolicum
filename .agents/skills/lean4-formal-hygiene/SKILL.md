---
name: lean4-formal-hygiene
description: >-
  Author, audit, and package composable Lean 4 (v4.36.0) formalization modules
  for Organon Biosymbolicum (ext/D## Lean track). Enforces statement-level
  Mathlib4 search, top-3 statement & proof-skeleton similarity audits at a
  uniform 0.40 floor, separate theorem-vs-definition accounting, byte-identical
  prior chains, and honest writer-reported toolchain disclosure.
---

# Lean 4 Composable Formalization Hygiene (`ext/D##` Track)

Standardized across Modules #1–#44 (`D17` → `D133`; `690` public theorems & lemmas, `197` separate public definitions), taking duplicate rates from `11/20` (`D89`) down to `0/20` (`D121`–`D133`), independent claim calibration from `17/8` (`D105`) to `9/9` (`D121`), and compiling the last 3 consecutive upstream modules (`D125`, `D129`, `D133`) **`20/20` clean on pinned `v4.34.1`**.

---

## Mandatory 7-Step Workflow for Every New Module (#N)

### Step 1 — Select an Orthogonal Mathematical Domain & Diff Definitions First
- Inspect ALL `N-1` prior modules on `origin/main` (verify `N-1 / N-1` prior `.lean` files are **byte-identical** to `origin/main` via SHA-256).
- Choose a genuinely distinct finite-sum domain (e.g., weighted empirical CDFs and Kish ESS bounds, edge restriction-map discrepancy energies, finite-sum concentration bounds — naming modules strictly after the Lean objects formalized per Rule `17-1`).
- **Diff every new `def` body** against all prior merged definitions so you never rename an existing operator (`D101`).

### Step 2 — Statement-Level Local `mathlib4` Search BEFORE Classifying (`13-12`)
- Before writing or classifying ANY theorem as `substantive_independent`, **grep ALL of local `mathlib4` BY STATEMENT** (not just subject area — e.g., `Real.cosh_le_exp_half_sq` collapsed a 113-line proof in `D117`).
- If a Mathlib theorem matches the statement over a more general structure (e.g., measure-theoretic `klDiv` vs finite-sum `csiszarKL`), **explicitly name the unimported Mathlib counterpart** in prose and JSON, and use Mathlib lemmas as intermediate steps rather than hand-reproving them.

### Step 3 — Clean Lean 4 Code Hygiene (Zero Forbidden Tactic Tokens Even in Docstrings!)
- **Zero** numeric-literal `norm_num` theorems, **zero** `sorry`, **zero** `admit`, **zero** `axiom`, **zero** `private` declarations, **zero** compiler warnings, **zero** errors.
- **Docstring hygiene (`REV-15` near-miss #3):** Do NOT write the literal tokens `sorry`, `admit`, or `norm_num` inside Lean comments/docstrings (report zero-tactic verification counts in JSON and `_facts.md`, not as literal tactic words inside `.lean` comments).
- **Strict Name-vs-Statement Honesty (`17-1`, Defect 12):** Name EVERY theorem AND the module title strictly for the mathematical objects actually defined in the Lean statement. If the Lean code uses `Finset` sums over `ℝ` without matrices, eigenvalues, inner-product spaces, or cohomology complexes, **NEVER** put `Weyl`, `Davis–Kahan`, `eigenvalue`, `RKHS`, `Hilbert`, or `cohomology` in theorem names or the package title — use honest finite-sum names (`finset_weighted_quantile_*`, `finset_edge_dirichlet_energy_*`) and explicitly state in the title and body that it is the finite-sum (`Finset` / `ℝ`) formalization!
- **Cross-toolchain compatibility (`v4.36.0` ↔ pinned `v4.34.1`):** Independent review compiles modules against pinned `leanprover/lean4:v4.34.1` (`REV-17` confirmed `D125` `20/20` clean on `v4.34.1`). Prefer stable core Mathlib lemmas (`Finset.sum_le_sum`, `linarith`, `nlinarith`, `ring`, `positivity`) and avoid unstable recent-only Mathlib lemma signatures (`single_le_sum` signature drift caught on `D117`).
- If a theorem name says `strict`, its statement MUST carry the strict hypothesis (`D101`).

### Step 4 — Compile & Run 4/4 Kernel Axiom Controls
- Build cleanly with `lake build SocrateAI.<ModuleName>` (`exit_code = 0`, `errors = 0`, `warnings = 0`).
- Verify `#print axioms` on every public theorem/lemma (only standard Lean axioms: `propext`, `Classical.choice`, `Quot.sound` — zero `sorryAx`).
- Run 4 independent kernel negative/control checks (confirming the checker rejects a deliberate `sorry`, a wrong inequality direction, a missing positivity hypothesis, and prints real axiom traces).

### Step 5 — Uniform `0.40` Top-3 Dual-Column Similarity Audit & Rule `19-1` (`13-13`, `19-1`)
- Run `python3 -B -P lean/scripts/lean_similarity_audit.py` to compare EVERY new theorem against ALL prior merged theorems across BOTH:
  1. **Statement token Jaccard** — publish **top-3** matches per declaration,
  2. **Proof-skeleton Jaccard** — publish **top-3** matches per declaration.
- Use a **uniform `0.40` inspection floor in BOTH columns** (`uniform_inspection_floor_both_columns = 0.40`, `top_k_published_per_column = 3`).
- For EVERY pair at or above `0.40` in EITHER column, record a mandatory **`shared proof pattern`** column (e.g., weighted `Finset.sum_le_sum` or Cauchy–Schwarz normalization) alongside a strict 3-way classification (`same statement restated` | `corollary` — mandatory under Rule `19-1` whenever the proof pattern is identical and only the index set or wrapper differs | `genuinely different` with an explicit 1-sentence structural distinction).

### Step 6 — Exact Separate Declaration Accounting (`15-4`) & Ultra-Conservative Classification
- **NEVER conflate theorems with public definitions (`15-4`):**
  - Report **`public theorems and lemmas`** (e.g., `20` new, `650` cumulative) AND **`public definitions`** (e.g., `6` new, plus exact cumulative count or explicit per-module count) **separately** in title, JSON, PSV, and prose!
- Recompute cumulative counts directly from hash-verified prior artifacts (never copy stale catalog numbers, `D109`).
- Publish a per-declaration table with proof line count, dependencies, and classification (`substantive_independent` vs `short_or_corollary`). Put named classical corollaries proved in `<= 10` lines by composing your own lemmas (like Pinsker in `D121`) into `short_or_corollary`!

### Step 7 — Honest Toolchain & Root-Build Recovery Disclosure (`14-3`, `15-1`, `15-5`)
- Record exact true origin package (`D##`) for every prior module in the manifest; emit `NA` in PSV and `null` in JSON for the new module's `merged_origin_package`.
- Explicitly state in one clear sentence in the body of `_facts.md` (`15-5`):
  - Only the 1 new module source is embedded in this `ext/D##` JSON; the root `SocrateAI.lean` imports all `N` modules and **cannot be compiled standalone from this branch** until a reader first reconstructs the `N-1` prior `.lean` files from `origin/main` using the published SHA-256 content hashes.
- Explicitly disclose (`14-3`, `15-1`):
  - `leanprover/lean4:v4.36.0` is **writer-reported** (inherited across the merged `ext/D` Lean series; no root `lean-toolchain` or `lakefile.toml` exists on `origin/main`, and repository-level pinning + Tier `[A]` promotion via dual-env `sim/lean_gate_file.py` are owner decisions).
  - Note `D49` comment-only hash difference (`c3d0f1ac` vs `b6f60281`) neutrally.
