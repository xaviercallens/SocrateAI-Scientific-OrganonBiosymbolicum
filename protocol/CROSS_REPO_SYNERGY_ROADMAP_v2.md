# Cross-Repository Synergy & Unified Multiscale Roadmap (`OrganonBiosymbolicum v2`)

> **Status:** Open architectural specification (`2026-12-06`). Exploratory research only — zero clinical, diagnostic, prognostic, or therapeutic claims.

## 1. Three-Ecosystem Mathematical Synergies (Molecule → Cell → Niche → Tissue → Organ)

| Ecosystem (`xaviercallens/...`) | Upstream Assets Leveraged in Organon | Bidirectional Contribution Back Upstream |
| :--- | :--- | :--- |
| **1. `triangular-universal-optimality-lean`** | Lean 4 `D1`–`D4` (`Triangular/Riesz.lean`, `AnyDensity.lean`, `UniversalOptimality.lean` incl. `universal_optimum_not_unique`) + `physics/skyrmion_check.py` ($|\psi_6|$ hexatic order at $5.7\text{–}9.2\;\mu\text{m}$ scale). Directly defines the healthy epithelial / 10x Visium $A_2$ ground state, where 5–7 defects create Riesz excess $\Delta E_s$ and negative Ricci curvature (`a2_riesz_defect_index` in `orgacell/ricci_and_complex_primitives.py`). | **Physical Use Case `P2`** (`physics/p2_epithelial_tissue_check.py`, Tier X): apply the $|\psi_6|$ + `D2` Riesz energy bound protocol to public human spatial tissue coordinates ($5\text{–}15\;\mu\text{m}$) paired with Balanced Forman curvature. |
| **2. `SocrateAI-Lean-Lib` + `SocrateAI-Scientific-DualScaleSimulator`** | `Duality/DualScale.lean` ($L \cdot L^\vee = L_*^2$), `Duality/EffectiveScale.lean` (`ScaleHierarchy`), `Pregeometry/HypergraphK4.lean`, Mathesis Epistemic Tiers (`A/B/L/C/X`), and `E0` Aubry–André **Spectral IPR localization** (`Arm V` structured vs `Arm P` equal-variance random null — implemented in `spectral_ipr_localization`). | Integrate verified `OrganonBio` Lean 4 modules (`v4.34.1`+, `0 sorry`, 3 standard axioms) as `Lean/SocrateAI/Biology/` in `SocrateAI-Lean-Lib`, and share `23-2` (`200`-draw null) + `23-3` (unseen holdout) + Goldfish CI checks with `DualScaleSimulator`. |
| **3. `SocrateAI-Wolfram-Hypergraph` + `SocrateAI-Scientific-TNN-UniversModel`** | `bayesian_rewrite.py` discrete hypergraph rewriting (emergent $P(k)$ & curvature) and `TNN-UniversModel` 3-pillar Chimera (`EGNN`/`e3nn` $E(n)$-equivariance + `HNN` + `FNO` + `V-JEPA` Energy Critic + `NAMING_POLICY.md`) for $\text{SE}(2)$-equivariant multicellular niche encoders with a combined Entropy–Ricci Critic. | Contribute **Use Case #11** (non-Euclidean multicellular tissue Ricci/sheaf + `M22` conformal UQ) to `TNN-UniversModel` and exact `ORC`/`Balanced Forman`/`Hodge L1` observables to `Wolfram-Hypergraph`. |

## 2. Integrated Execution Roadmap (Waves 42–46 · `D154`–`D173`)

- **Wave 42 (`D154`–`D157`):**
  - `D154`: Spatial Discrete Ricci (`ORC` + `Balanced Forman` + `Forman-2`) + $A_2$ triplet (`|psi_6|`, 5–7 defects, $\Delta E_s$) + Spectral IPR on strictly unseen held-out slices (`23-3`) vs `200` degree/spatial nulls (`23-2`).
  - `D155`: Molecular Forman-Ricci vs network entropy (Baptista 2024 / Sandhu 2015) across CCLE / METABRIC / CPTAC vs native GTEx tissues vs `200` Maslov–Sneppen degree-preserving nulls.
  - `D156`: Prospective unseen spatial conformal holdout (`23-3`).
  - `D157`: Lean 4 Module **#48** `DiscreteRicciCurvatureBounds.lean` (`770` cum thms).
  - *Upstream PRs:* `OrganonBiosymbolicum` v2 geometry branch + `triangular-universal-optimality-lean` Physical Use Case `P2`.
- **Wave 43 (`D158`–`D161`):** Discrete Normalized Ricci Flow + Surgery (`D158`), $O(d)$ Cellular Sheaf Diffusion (`D159`), 2nd prospective CCLE holdout (`D160`), Lean 4 Module **#49** `DiscreteHodgeAndCombinatorialComplex.lean` (`D161`, `790` cum thms) + `Wolfram-Hypergraph` discrete Ricci observable PR.
- **Wave 44 (`D162`–`D165`):** 2-Parameter Bifiltration & Möbius Signed Barcodes (`D162`), `POT` Unbalanced FGW & Unbalanced COOT cross-organ / CCLE–CPTAC alignment (`D163`), Multicellular LR Hypergraphs & emergent $P(k)$ (`D164`), Lean 4 Module **#50** `FiniteMobiusAndDirectedSheafStability.lean` (`D165`, `810` cum thms) + `SocrateAI-Lean-Lib` `Biology/` domain PR.
- **Waves 45–46 (`D166`–`D173`):** Unified Dual-Scale `OrgaComplex v2` (`CellGemma` UV $\leftrightarrow$ `OrgaGemma` IR) with $\text{SE}(2)$ EGNN + V-JEPA Entropy–Ricci Critic + `M22`/CRC UQ (`D166`–`D168`), Lean 4 Modules **#51** (`A2RieszDefectAndDiscreteRicciBridge.lean`) & **#52** (`DualScaleCouplingAndFlowStability.lean`, `850` cum thms), `TNN-UniversModel` Use Case #11 PR, and `OrganonBiosymbolicum v2.0` bilingual release.
