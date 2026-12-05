# OrganonBio — Mathlib-Style Lean 4 Contribution Guide

*Mandatory hygiene, originality, naming, and verification standard for all Lean 4 modules contributed to `OrganonBio` (derived from `REV-05`–`REV-19`, including Rules `13-12`, `13-13`, `15-1`, `15-4`, `15-5`, `17-1`, `18-4`, and `19-1`).*

---

## 1. Pre-Authoring Gate: Statement-Level Mathlib4 Search (`13-12`)

Before writing a single theorem, search local `mathlib4` **by mathematical statement** (not merely by subject-area filename).
- *Historical lesson (`D117`):* A 113-line hand proof collapsed directly to Mathlib's `Real.cosh_le_exp_half_sq`.
- Whenever a needed lemma already exists in Mathlib (e.g., `sq_sum_le_card_mul_sum_sq`, `Finset.sum_mul_sq_le_sq_mul_sq`, `Finset.abs_sum_le_sum_abs`), **invoke Mathlib directly** and document the invoked lemma in the docstring. Never re-prove an existing Mathlib lemma and count it as new.

---

## 2. Prior-Library Definitions Diff & Uniform `0.40` Top-3 Similarity Audit (`13-13`, `18-4`, `19-1`)

Every new Lean 4 module MUST pass a two-part originality audit against all previously merged modules in `lean/OrganonBio/` (and, when auditing against the full 44-module historical lineage, via `--upstream-dir` pointing to a checkout of `https://github.com/xaviercallens/SocrateAI-Scientific-Oncology-Epigenetics` tracked in `MODULE_REGISTRY.psv`):

```bash
python3 -B -P lean/scripts/lean_similarity_audit.py \
  --candidate lean/OrganonBio/<NewModule>.lean \
  --corpus-dir lean/OrganonBio \
  [--upstream-dir /path/to/SocrateAI-Scientific-Oncology-Epigenetics/SocrateAI]
```

1. **Definitions Diff (`D101`):** Compare every newly introduced `def` / `noncomputable def` against existing public definitions so renamed algebraic equivalents (e.g., `effDim` vs Kish ESS formula) are disclosed explicitly rather than disguised as new objects.
2. **Uniform `0.40` Top-3 Dual-Column Similarity Audit (`13-13`):** For every new theorem, compute similarity against ALL prior theorems in BOTH:
   - **Top-3 Statement Similarity** (uniform floor **`0.40`**), AND
   - **Top-3 Proof-Skeleton Similarity** (uniform floor **`0.40`**).
3. **Mandatory `shared proof pattern` Column (`18-4`, `19-1`):** For every lead `>= 0.40`, read both theorems by hand and record:
   - **`shared proof pattern`** (e.g., *"non-negative weighted sum of squares"*, *"Cauchy–Schwarz on `Finset`"*, *"triangle inequality on `Finset.sum`"*), AND
   - **Strict 3-way classification:**
     - `same statement restated` (must be removed or merged — zero originality credit),
     - `corollary` (**mandatory whenever the proof pattern is identical and only the index set or wrapper differs**, per Rule `19-1` — e.g., `finset_edge_restr_energy_nonneg` vs `laplacianQuad_nonneg`),
     - `genuinely different` (requires an explicit 1-sentence explanation of the structural/mathematical difference beyond index-set change).

---

## 3. Naming Honesty & Scope Discipline (`17-1`, `18-4`)

- **Rule `17-1`:** Name EVERY theorem AND the module title strictly for the mathematical objects actually formalized in the Lean statement.
  - **Self-test:** If the Lean statement does not contain a matrix, eigenvalue, inner-product space, cohomology complex, measure space, or conformal prediction interval, then **neither the theorem name nor the module title may contain those words**.
  - Use explicit finite-sum naming (`finset_*`, *"Finite-Sum (`Finset` / `ℝ`)"*).
- **Rule `18-4`:** Include an explicit plain-language scope sentence in the module header docstring AND accompanying facts summary (e.g., *"These are algebraic facts about a weighted finite sum over `ℝ`, not conformal coverage guarantees or cellular sheaf cohomology."*).

---

## 4. Separate Accounting & Reconstruction Disclosure (`15-4`, `15-5`)

- **Rule `15-4`:** Always report **`public theorems and lemmas`** and **`public definitions`** as **two separate explicit counts** (never combine them into an ambiguous "public declarations" figure). Also split theorem counts honestly into `substantive_independent` vs `short_foundational_or_corollaries`.
- **Rule `15-5`:** Whenever a root `.lean` file imports `N` modules while only the new module is embedded in a review package, state explicitly in one sentence how a reader reconstructs the `N - 1` prior byte-identical files from `origin/main` using `MODULE_REGISTRY.psv` SHA-256 hashes.

---

## 5. Forbidden Tokens, Toolchain Safety & Axiom Purity

Every `.lean` file under `lean/OrganonBio/` MUST satisfy ALL of the following mechanical checks (enforced by `scripts/organon_verify.py`):

| Check | Requirement |
|---|---|
| **Zero proof holes** | Zero occurrences of `sorry`, `admit`, or custom `axiom` anywhere in source **or docstrings** (avoiding false-trigger text scans per `REV-15`). |
| **Zero opaque tactics / hidden helpers** | Zero occurrences of `norm_num` or `private` declarations anywhere in source or docstrings. |
| **Pinned `v4.34.1` safety** | Zero occurrences of version-fragile lemmas such as `Finset.single_le_sum`. |
| **Clean axiom footprint** | `#print axioms <thm>` on EVERY public theorem & lemma MUST output only a subset of `[propext, Classical.choice, Quot.sound]` (zero `sorryAx`). |
| **Zero compiler warnings** | `lake build` and `lake env lean <file>` exit `0` with `0` errors and `0` warnings. |
| **Honest toolchain disclosure (`15-1`)** | State clearly whether compilation was verified on the pinned `v4.34.1` toolchain (independent check) or is `writer-reported` on `v4.36.0`; Tier `[A]` promotion requires dual-environment verification + Human Owner sign-off. |
