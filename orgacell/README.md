# OrgaCell — Open Spatial Geometry, TDA & Optimal Transport Specification

> **Method First — Modesty on Results:** OrgaCell specifies an open, leak-free multi-scale spatial transcriptomics geometry pipeline evaluated on **real public human tissue datasets**. Empirical spatial transfers summarized here include explicit negative outcomes (such as context-only baselines matching or outperforming multi-scale models on liver metastasis sections, or win-count/mean disagreement across cSCC patients) to demonstrate honest model diagnostics rather than claiming clinical or biological finality.

---

## 1. Public Human Spatial Transcriptomics Reference Cohorts

| Study / Dataset | Public Accession | Tissue & Platform | Effective Units | Reference Packages |
|---|---|---|---|---|
| **HER2+ Breast Cancer** (Andersson et al. 2021) | `Zenodo 4751624` (`almaan/her2st`) | Primary human HER2+ breast (`100 μm` Spatial Transcriptomics) | `8` independent human donors | `D122`, `D126`, `D130` |
| **Breast Cancer Liver Metastasis** | `Zenodo 18306028` | Human liver metastasis (`55 μm` 10x Genomics Visium) | `2` tissue sections (`6` transfer cells from `2` sections) | `D126`, `D130` |
| **Cutaneous Squamous Cell Carcinoma (cSCC)** | `NCBI GEO GSE144239` | Human skin cSCC (`ST` / `Visium` matched sections) | `6` independent patients (`7,292` spots; `18` transfer cells from `6` patients; `16` total pan-tissue sections / `13,826` spots) | `D130` |

---

## 2. Core Pipeline Components

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the complete mathematical and engineering specification:
1. **Deterministic Spatial kNN Graphs:** Symmetric distance-weighted spatial neighbor graphs with explicit tie-breaking.
2. **Normalized Graph Laplacian Smoothing:** Multi-scale neighborhood aggregation using symmetric normalized Laplacian `L_sym = I - D^{-1/2} A D^{-1/2}`.
3. **Edge Restriction-Map Dirichlet Energy:** Two-sided weighted finite-sum discrepancy `∑_e w_e (r_u x_u - r_v x_v)^2`, directly paired with the machine-checked `Finset`/`ℝ` perturbation bounds in [`../lean/OrganonBio/FiniteEdgeRestrictionEnergy.lean`](../lean/OrganonBio/FiniteEdgeRestrictionEnergy.lean).
4. **Persistent Homology (`GUDHI` `H0`/`H1`):** Topological summaries of spatial point clouds and expression sublevel sets.
5. **Warm-Start Fused Gromov–Wasserstein Optimal Transport (`POT FGW`):** Initializing FGW with `G0 = pi_ref` and asserting the upper-envelope invariant (`cost(G_warm) <= cost(pi_ref) + tol`).
6. **Leak-Free Donor/Patient Holdouts & Confounding Audits:** Strict `LODO`/`LOPO` disjointness (`outer_group_overlap == 0`), platform-matched confounding test (`100 μm ST` vs `55 μm Visium`), and non-colliding arm naming (`09-3`).

---

## 3. Quick Verification

```bash
python3 -B -P orgacell/spatial_pipeline_spec.py --selftest
```

Expected output: `ORGACELL_SPATIAL_SELFTEST: PASS (8/8 checks verified)`.
