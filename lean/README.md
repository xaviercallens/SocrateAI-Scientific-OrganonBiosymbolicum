# OrganonBio — Mathlib-Style Open Lean 4 Formalization Library

`OrganonBio` is an open, composable, Mathlib-style Lean 4 reference library for the finite-sum algebraic invariants underlying uncertainty calibration, effective sample size, weight clipping, graph Laplacians, and restriction-map discrepancy energies in computational biology.

---

## 1. Library Lineage (`44` Modules, `690` Public Theorems & Lemmas, `197` Public Definitions)

The `OrganonBio` standard emerged across **44 composable Lean 4 modules** (`D17`–`D133` in the companion research-package repository `https://github.com/xaviercallens/SocrateAI-Scientific-Oncology-Epigenetics`, `origin/main` @ `d6d3688`), tracked row-by-row with SHA-256 checksums in [`MODULE_REGISTRY.psv`](MODULE_REGISTRY.psv):
- **Total Composable Modules:** `44`
- **Total Public Theorems & Lemmas:** `690` (counted strictly apart from public definitions per Rule `15-4`)
- **Total Public Definitions:** `197`
- **Independent Compilation on Pinned `v4.34.1`:** The last three consecutive upstream modules (`D125` Module #42, `D129` Module #43, `D133` Module #44) independently compiled **`20/20` clean on pinned `leanprover/lean4:v4.34.1`** with `0` errors, `0` warnings, and axioms strictly `[propext, Classical.choice, Quot.sound]` (zero `sorryAx`).

This open protocol repository ships **four complete, zero-error modules** (two reference modules refactored from the lineage, and two written for paper v1.1.0) refactored under `namespace OrganonBio` (with post-adaptation SHA-256 checksums and honest Rule `15-1` verification provenance in [`ORGANONBIO_CHECKSUMS.psv`](ORGANONBIO_CHECKSUMS.psv), plus the executable `D101`/`13-13`/`19-1` similarity auditor [`scripts/lean_similarity_audit.py`](scripts/lean_similarity_audit.py)):
1. [`OrganonBio/FiniteWeightedConformalShift.lean`](OrganonBio/FiniteWeightedConformalShift.lean) (adapted from `D129` Module #43: `20` public theorems & lemmas, `6` public definitions, minimal Mathlib4 imports, `0` warnings, `20/20` clean axioms verified on `v4.36.0`) — finite-sum `(n + 1)`-point weighted CDF simplex, exact real threshold-attainment criterion, multiplicative weight `L1` perturbation `(2 * ε) / (1 - ε)`, two-sided weight clipping, bounded-ratio Kish Effective Sample Size sandwich `[(m/M)^2 * |s|, |s|]`, and variance-dispersion (`1 + cvSq`) bridge.
2. [`OrganonBio/FiniteEdgeRestrictionEnergy.lean`](OrganonBio/FiniteEdgeRestrictionEnergy.lean) (adapted from `D133` Module #44: `20` public theorems & lemmas, `7` public definitions, minimal Mathlib4 imports, `0` warnings, `20/20` clean axioms verified on `v4.36.0`) — finite-sum edge-weighted two-sided restriction-map discrepancy energy, consistent-section equivalence, edge-weight domination and multiplicative stability, finite-sum Cauchy–Schwarz cross-form bound, parameterized signal and restriction-map perturbation stability, exact convexity excess, edgewise rescaling invariance, and subset deletion bounds.
3. [`OrganonBio/DirectionEvidence.lean`](OrganonBio/DirectionEvidence.lean) (written for paper v1.1.0, not inherited: `37` public theorems (`12` general, `25` specific), `3` public definitions, `0` warnings, `37/37` on the three standard axioms, compiled on pinned `v4.34.1`). It states, over the rationals, what an interval, a rank among random gene sets, a run of caught planted defects or a registered threshold lets one conclude, and restates the numbers behind the ten research directions of paper Section 8 as comparisons. **The kernel checks the comparison, not that the number printed in the source log is right**, and proves nothing about biology. Data and provenance: [`../paper/data/directions_evidence.psv`](../paper/data/directions_evidence.psv); bookkeeping check: `python3 -B -P scripts/directions_check.py --repo .` from the repository root.
4. [`OrganonBio/Dedication.lean`](OrganonBio/Dedication.lean) (written for paper v1.1.0: `3` elementary theorems over the rationals, `3/3` on the three standard axioms, compiled on pinned `v4.34.1`). A dedication by the author to his family; it proves nothing about biology.

---

## 2. Strict `17-1` / `18-4` Mathematical Scope Statement

Every theorem and definition in `OrganonBio` is strictly an **abstract finite-sum algebraic fact over `Finset` and `ℝ`**. There are no measure spaces, probability distributions, conformal prediction intervals, matrices, eigenvalues, inner-product spaces, cohomology complexes, or empirical/clinical claims in the Lean source. Naming follows the `finset_*` convention strictly so no theorem name ever claims more than its formal statement carries (`17-1`, `18-4`).

---

## 3. Toolchain Pinning & Cross-Version Compatibility (`v4.34.1` & `v4.36.0`)

- **Pinned Pre-Registered Toolchain ([`lean-toolchain`](lean-toolchain)):** `leanprover/lean4:v4.34.1` (matching `lakefile.toml` Mathlib pin `rev = "v4.34.1"`).
- **Cross-Version Compatibility (`v4.34.1` ↔ `v4.36.0`):** Because contributing environments may run newer Mathlib snapshots (`v4.36.0`) while independent verification hosts pin `v4.34.1`, all `OrganonBio` proofs are deliberately restricted to stable core Mathlib lemmas (`Finset.sum_le_sum`, `Finset.sum_nonneg`, `Finset.abs_sum_le_sum_abs`, `Finset.sum_union`, `Finset.sum_mul_sq_le_sq_mul_sq`, `sq_sum_le_card_mul_sum_sq`, `linarith`, `nlinarith`, `ring`, `field_simp`) and explicitly avoid version-fragile lemmas such as `Finset.single_le_sum` (which broke `D117` when cross-checked on `v4.34.1`).
- **Upstreaming Path to Mathlib4:** Modules are structured as self-contained, dependency-light `Finset`/`ℝ` files with explicit docstrings, zero `private` declarations, zero `norm_num`, and clean axiom footprints so general algebraic lemmas (such as bounded-ratio Kish ESS sandwiches or weighted finite-sum discrepancy stability) can be prepared cleanly for Mathlib4 PRs. See [`MATHLIB_CONTRIBUTION_GUIDE.md`](MATHLIB_CONTRIBUTION_GUIDE.md).

---

## 4. Building Locally

```bash
cd lean
lake exe cache get
lake build
```

## 5. Organon Scholia: a human-readable layer

Lean source is written for the kernel. `scholia/SCHOLIA.jsonl` attaches to a theorem a record a person can read: the statement in plain words, why it matters, which published result it formalises and which step, what it does **not** say, who wrote the proof, who compiled it with which toolchain and axioms, whether a person read it, references, a worked example, and the theorems its proof uses. The records sit beside the `.lean` files so that the published SHA-256 values do not change.

```bash
python3 -B -P scripts/scholia_check.py --selftest
python3 -B -P scripts/scholia_check.py --repo ..          # check records and rewrite scholia/leangraph.json
python3 -B -P scripts/scholia_check.py --repo .. --check  # check only (used by scripts/organon_verify.py)
```

The checker refuses a record whose theorem does not exist, whose file hash is stale, which lacks a reference or a certification field, or whose `depends_on` differs from the theorems named in the proof text. `scholia/leangraph.json` lists every theorem of the shipped modules and the edges "the proof of A uses B" (40 theorems, 31 edges). The edges are found in the proof **text**, comments removed, not read from the kernel's proof terms; treat them as a reading aid, not a certificate. Three of the 40 theorems have a record so far.

## Inherited module names that claim more than their content

Three registry modules keep names from the source repository that promise more than they prove: `BreakthroughTriadProofs` (D45), `UnifiedOncologyBridge` (D31) and `VerdictArithmetic_Wave5` (D21). Their theorems are finite algebraic facts; the names are kept only so that the SHA-256 values still match the source files. Rule `17-1` (names must not claim more than the statement) applies to every new module; do not reuse these names as a precedent. The two modules shipped in `OrganonBio/` were compiled by the reviewer on `leanprover/lean4:v4.34.1` with targeted imports: 20/20 theorems each, on exactly `[propext, Classical.choice, Quot.sound]`.
