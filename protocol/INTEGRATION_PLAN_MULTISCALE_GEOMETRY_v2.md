# Multiscale Geometry, Discrete Ricci Curvature & Combinatorial Complex Integration Plan (`OrgaCell v2` / `OrgaBench v2.3` / `OrganonBio`)

> **Status:** Open technical specification & integration blueprint (`2026-12-06`). Exploratory research only — zero clinical, diagnostic, prognostic, or therapeutic claims.

## 1. Motivation: Closing the Molecule → Cell → Tissue → Organ Scale Gap

Retrospective audits under `REV-2026-12-06-01` (`23-1`–`23-4`) demonstrated that adding five curated genes as flat tabular columns fails to outperform `200` expression-matched random five-gene sets across cross-cohort transfer (`0/6` axes clearing `p < 0.05` or `q_BH < 0.05`). Meanwhile, structure-aware group-conditional conformal calibration (`M19`, `M22`) replicates cleanly on `12` strictly unseen held-out CCLE drugs (`0/12` overlap, `12/12` worst-macro-stratum gains, `q_BH = 0.00781`).

To bridge **molecular networks → cellular niches → tissue compartments → organs**, Organon Biosymbolicum upgrades from flat gene-bag features to a **3-step multiscale geometric/topological architecture** backed by executable reference primitives ([`orgacell/ricci_and_complex_primitives.py`](../orgacell/ricci_and_complex_primitives.py)) and kernel-checked Lean 4 theorems ([`lean/OrganonBio/DiscreteRicciAndHodgePrimitives.lean`](../lean/OrganonBio/DiscreteRicciAndHodgePrimitives.lean)).

## 2. Three-Step Concrete Integration Plan

### Step 1 — Short-Term Empirical Modules (Strictly Unseen Held-Out Cohorts / Patients per `23-3`)
1. **Discrete Ricci Curvature Suite (`ORC` + `FRC` + `Balanced Forman` + `Discrete Ricci Flow`)**
   - Compute exact Wasserstein-1 Ollivier-Ricci curvature (`Ollivier 2009`), undirected/directed/2-complex Forman-Ricci curvature (`Sreejith et al. 2016`), and Balanced Forman curvature (`Topping et al. ICLR 2022`) on BOTH:
     - **Real human spatial transcriptomics graphs** (unseen held-out donor/patient slices per `23-3`), coupled with the **$A_2$ triangular-lattice Riesz $s$-energy defect index** (excluding convex-hull + 1-hop margin spots to avoid finite-slice edge truncation);
     - **Molecular co-expression / signaling graphs** across CCLE, METABRIC, CPTAC, and native GTEx tissues to test the **Baptista (2024) / Sandhu (2015)** curvature-vs-entropy sign reversal between proliferative/malignant and differentiated/healthy states.
   - **Mandatory Falsification Controls (`23-2`):** Every Ricci signature must be benchmarked against `200` degree-preserving Maslov–Sneppen rewired null graphs (molecular) and spatial-permutation / local-density-matched baselines (spatial).
2. **Discrete $O(d)$ Cellular Sheaf (`spSheaf`-style / `Bodnar 2022`)**
   - Fit local PCA subspace frames $U_u \in \mathbb{R}^{p \times d}$ per spot and Procrustes/SVD orthogonal restriction maps $R_{uv} \in O(d)$ (`max |R^T R - I| < 1e-12`).
   - Test alignment-adjusted sheaf Dirichlet energy $\mathcal{E}_{\mathcal{F}}(e) = \|R_{uv}^\top s_u - s_v\|_2^2$ against scalar graph Laplacian smoothing at heterophilic tumor–stroma boundaries and across unseen donors.
3. **2-Parameter Persistence (`Signed Barcodes`) + Unbalanced FGW (`POT` / `moscot`-style)**
   - Couple spatial scale $r$ and molecular gradient threshold $t$ on a 2D bifiltration grid with exact **2D Möbius inversion signed barcodes** (`Loiseaux, Carrière & Blumberg 2023`, zero reconstruction error).
   - Replace strictly balanced FGW with **Unbalanced FGW** (`ot.gromov.fused_unbalanced_gromov_wasserstein`) and **Semi-Relaxed FGW** to absorb tissue growth, apoptosis, and partial slice mismatch across organs.

### Step 2 — Composable Lean 4 Formalization (`OrganonBio`, Modules `#48`–`#50`+)
Building on the reference blueprint [`lean/OrganonBio/DiscreteRicciAndHodgePrimitives.lean`](../lean/OrganonBio/DiscreteRicciAndHodgePrimitives.lean) (`12/12` standard-axiom theorems, `0` errors, `0` warnings, `0` similarity leads `>= 0.40`):
- **Module #48 (`DiscreteRicciCurvatureBounds.lean`):** Formalize Ollivier-Ricci contraction (`W_1 <= (1 - kappa) d`), Ricci-flow contraction/stretching bifurcation, augmented Forman bottleneck iff (`du + dv > 4 + 3 t`), and Balanced Forman bounds (`Ollivier 2009`, `Sreejith et al. 2016`, `Ni et al. 2019`, `Topping et al. ICLR 2022`).
- **Module #49 (`DiscreteHodgeAndCombinatorialComplex.lean`):** Formalize finite chain boundary orthogonality ($\partial_1 \circ \partial_2 = 0$), discrete Hodge 1-Laplacian non-negativity, harmonic characterization ($\ker L_1 = \ker B_1^\top \cap \ker B_2^\top$), and incidence-energy stability (`Hajij & Papamarkou 2022/2024`).
- **Module #50 (`FiniteMobiusAndDirectedSheafStability.lean`):** Formalize finite 2D grid Möbius inversion (`Loiseaux et al. 2023`), signed-measure stability, directed sheaf discrepancy bounds, and $A_2$ discrete Riesz defect non-negativity.

### Step 3 — `OrgaBench v2.3` / `OrgaCell v2` Architecture (`OrgaComplex`)
Replace flat tabular gene bags with a **4-rank Combinatorial Complex (`OrgaComplex`)**:
- **Rank 0 (Molecular):** Gene/protein modules equipped with Forman/Ollivier-Ricci curvature & entropy.
- **Rank 1 (Cellular):** Cells/spots with local $A_2$ Riesz defect index $\Delta E_s$ and local PCA stalk $s_u \in \mathbb{R}^d$.
- **Rank 2 (Niche):** Oriented triangles & ligand–receptor hyperedges with exact boundary operators $B_1, B_2$ (`||B_1 @ B_2|| == 0`), Hodge Laplacian $L_1$, and $O(d)$ sheaf edge energy.
- **Rank 3 (Tissue / Organ):** Coarse compartments extracted via **Discrete Normalized Ricci Flow + Surgery**, aligned cross-organ via **Unbalanced FGW**, and wrapped in **Group-Conditional Conformal Prediction (`M19`/`M22`)** + **Conformal Risk Control (CRC)** strictly audited on unseen donors/drugs (`23-3`).

## 3. Verified Self-Tests on This Branch
- `python3 -B -P orgacell/ricci_and_complex_primitives.py --selftest`: **`9/9 PASS`**
- `python3 -B -P orgacell/spatial_pipeline_spec.py --selftest`: verified clean
- `python3 -B -P orgabench/invariants.py --selftest`: verified clean
- `lean/OrganonBio/DiscreteRicciAndHodgePrimitives.lean`: `12/12` theorems (`6` defs), `0` errors, `0` warnings, `12/12` strictly standard axioms `[propext, Classical.choice, Quot.sound]`, `0` similarity leads `>= 0.40`.
