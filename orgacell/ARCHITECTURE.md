# OrgaCell Architecture — Multi-Scale Spatial Transcriptomics Pipeline

*Open technical specification for reproducible spatial graph geometry, topological summaries, optimal transport alignment, and anti-leakage cross-donor validation.*

---

## 1. Multi-Scale Representation Stack

Given a spatial transcriptomics tissue section with `N` in-tissue spots, 2D spatial coordinates `P = {p_1, ..., p_N} ⊂ ℝ^2`, and spot-level expression features `X ∈ ℝ^{N × d}` (standardized strictly with `features_only_within_sample_z(X)` — never including target `y`):

```text
Raw Public Spatial Tissue (Coords P, Features X_spot)
   │
   ├──► Scale 0 (Spot-Only Baseline, Arm S1):
   │       Spot expression features X_spot only (no spatial graph)
   │
   ├──► Scale 1 (Spatial kNN + Normalized Laplacian, Arm S2):
   │       Symmetric Gaussian kNN adjacency A -> L_sym = I - D^{-1/2} A D^{-1/2}
   │       Multi-hop diffused signals & local neighborhood variance
   │
   ├──► Scale 2 (Edge Restriction-Map Dirichlet Energy, Arm S3):
   │       E(w, r_u, r_v, x) = sum_{e=(u,v)} w_e * (r_u(e) x_u - r_v(e) x_v)^2
   │       Quantifies directional/cross-niche local discrepancy
   │       (Exact Finset/R perturbation bounds formalized in Lean 4 Module #44)
   │
   ├──► Scale 3 (TDA & Optimal Transport Context, Arm S4):
   │       - GUDHI persistent homology (H0 connected components, H1 spatial loops)
   │       - POT Fused Gromov-Wasserstein (FGW) alignment across sections with
   │         mandatory warm-start G0 = pi_ref upper-envelope guard
   │
   └──► Mandatory Context-Only Baseline (Arm S5):
           Minimal tissue/immune/stromal context markers ONLY — always evaluated
           head-to-head against S4 with wins, complement, mean, and worst unit!
```

---

## 2. Warm-Start `POT FGW` (`G0 = pi_ref`) Upper-Envelope Guard

Fused Gromov–Wasserstein (`FGW`) is a non-convex quadratic assignment optimization problem whose standard conditional-gradient solver can get trapped in poor local minima worse than a simple Wasserstein or uniform reference coupling `pi_ref`.

OrgaCell mandates:
1. Compute a deterministic reference transport coupling `pi_ref` (e.g., exact Earth Mover's Distance / feature-only OT or uniform marginal coupling) and its exact FGW objective value `cost(pi_ref)`.
2. Initialize the FGW solver explicitly at `G0 = pi_ref` (never random unseeded initialization).
3. Assert the **Upper-Envelope Invariant**:
   $$\operatorname{FGW}(G_{\text{warm}}) \le \operatorname{FGW}(\pi_{\text{ref}}) + \varepsilon_{\text{tol}}$$
   If any numerical solver step violates this inequality, reject or roll back to `pi_ref` and log the event explicitly in JSON and `_facts.md`.

---

## 3. Strict Leave-One-Donor / Leave-One-Patient-Out (`LODO` / `LOPO`) Protocol

Spot-level random splits leak spatially adjacent spots from the same tissue section across train and test folds, inflating `R²` artificially. OrgaCell enforces:
- **Hard Group Disjointness:** `assert set(train_donors).isdisjoint(set(test_donors))` and `outer_group_overlap == 0` verified programmatically before fitting any scaler, graph parameter, or conformal calibrator.
- **Effective Sample Disclosure (`18-3`):** Whenever multiple target genes or bidirectional transfers are evaluated on `D` independent donors/sections, every headline MUST state the denominator explicitly (e.g., `6 cells from 2 sections`, `18 cells from 6 patients`).
- **Mean Beside Win Count (`19-3`):** If `S4` beats `S5` in a majority of cells yet loses on average (as observed in `D130`: `11/18` wins vs `mean Δ = -0.0434`), both statistics MUST appear together in the headline.

---

## 4. Platform-Matched Confounding Test (`100 μm ST` vs `55 μm Visium`)

Cross-study spatial transfer frequently confounds biological organ shift with spot-resolution/platform shift (`100 μm` Spatial Transcriptomics in `Zenodo 4751624` vs `55 μm` 10x Visium in `Zenodo 18306028`). OrgaCell requires:
1. Reporting within-platform vs cross-platform transfer deltas separately (`D126`, `D130`),
2. Evaluating resolution-sensitivity diagnostics (e.g., spot-spacing / neighborhood-radius scaling) alongside cross-organ transfer metrics,
3. Never attributing a cross-study performance drop purely to tissue biology when platform resolution differs across cohorts.

---

## 5. Non-Colliding Arm Naming Discipline (`09-3`)

Every model arm MUST be named strictly after the exact features and estimator it actually executes — never after an uncalled foundation model or an existing repository artifact:
- Good: `S1_SpotOnly_Ridge`, `S4_MultiScale_Laplacian_TDA_FGW_Ridge`, `S5_ContextOnly_Ridge`, `C2_SplitConformal_Residual`, `C5_UnclippedWCP_OverCovering`.
- Forbidden: Reusing existing model names (such as `OrgaGemma`) for a ridge/logistic baseline, or omitting `data_origin` and `model_identity` columns in output `.psv` tables.
