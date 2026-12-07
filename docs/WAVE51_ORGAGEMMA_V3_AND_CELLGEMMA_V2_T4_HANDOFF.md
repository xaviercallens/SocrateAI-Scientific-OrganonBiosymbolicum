# Wave 51 Handoff — OrgaGemma v3 External Clinical Validation & CellGemma v2 CPU->GPU T4 Bridge

> **Scope:** Strictly exploratory research only. Zero clinical, diagnostic, prognostic, therapeutic, or dosing claims; zero NHANES data.
> **Originating Verified Packages (`SocrateAI-Scientific-Oncology-Epigenetics`, 4/4 Goldfish `pro` CLEAR):**
> - `ext/D190-orgagemma-v3-entropy-matched-null-and-external-clinical-anatprior` (`3070eb02`)
> - `ext/D191-cellgemma-v2-cpu-diagnostic-hdc-vsa-transfer-and-t4-gpu-handoff` (`4f739663`)
> - `ext/D192-dualscale-riesz-a2-and-esca-histology-epigenetic-multimodal` (`d9459161`)
> - `ext/D193-lean4-v4341-57module-cohort-count-and-dualscale-riesz-bounds` (`0a70162e`)

## 1. Flagship Breakthrough — OrgaGemma v2 -> v3 (External Multi-Cohort Metastatic Tropism)

- **Fine ontology + Biopsy/Clinical disentanglement (`D183`, `D187`, `D190`):** Separates `42` fine subtypes (`MSK-MET`) and resolves the `TV = 0.3195` biopsy-vs-clinical observable shift (`PhysBlend` `lambda* = 0.25` lowers `Biop -> Clin` TV to `0.1895`).
- **Genomic conditioning (`D184`):** On strictly disjoint `MSK-CHORD 2024` (`n = 2,358`, `0` overlap), macro AUROC climbs `0.7333 (v2) -> 0.7443 (v3-Fine) -> 0.7765 (v3-Genomic)` while weighted subtype TV drops `0.3906 (LOO) -> 0.1155 -> 0.1024 -> 0.0992`.
- **Zero-parameter vascular prior `A_{o->j}` & `12-1`/`12-2` audit (`D187`, `D190`):**
  - Beats the Sinkhorn/IPF marginal- & entropy-preserving wrong-drainage null (`Null_1 TV = 0.24398` > `LOO 0.25618`) by `+0.03939` TV (`AnatPrior TV = 0.20459`, paired Wilcoxon `p = 4.53e-4`, empirical `p <= 1/201`).
  - Transfers with zero external refit to fresh clinical-observable `brca_mbcproject_2022` (`ANYTIME_PRD n = 166`: `PhysBlend 0.0450`, `AnatPrior 0.0644`, `v3-Genomic 0.0665` vs `LOO 0.2729`, `p = 3.57e-22`; `ABST_MedR n = 242`: `v3-Genomic` ranks `#1` at `0.0807`, while `AnatPrior` drops to `#6/8` at `0.1544`) and Swedish registry `Riihimaki 2018` (`Expanded_12`, `184,449` events: `PhysBlend 0.1291`, `v3-Clin 0.1557`, `AnatPrior 0.1678` vs `LOO 0.3374`, exact Wilcoxon `p = 0.00488`).
  - Honest scope boundary: on biopsy cohorts `MET500+POG570`, `AnatPrior (lambda=0)` does not beat `LOO` (`p = 0.808`) and trails empirical `v3-Biop-Fine`.

## 2. CellGemma v2 — Ready-to-Run GPU T4 Handoff (`orgacell/t4_handoff/cellgemma_v2_t4_blend_gating_probe.py`)

- **SHA-256 (verified identical to `ext/D191`):** `f04c8de2d042b9fbfe0f41bbb73d9cd6bb156329685843134c76906c5eab250b`
- **Empirical motivation (`N = 244` merged K562 knockdowns):**
  - Both Spearman-Brown (`r_inf = 0.1956`) and `1/k` (`r_inf = 0.1951`) asymptotes remain below `LOO = 0.1990`, and `3cells - 3seeds = -0.000057`, proving raw `T = 0.7` decode averaging alone cannot catch `LOO`.
  - However, `CellGemma` beats `WrongKD` by `+0.0210` (`189/244 = 77.5%`), and post-hoc diagnostic gene-specificity correlates `r = +0.8381` with beating `LOO` (`Q4: 58/61 = 95.1%`, `+0.0338`).
- **Three pre-registered T4 experiments implemented in `cellgemma_v2_t4_blend_gating_probe.py`:**
  1. **T4-Exp 1 (Shrinkage Residual Blend):** Nested 5-fold CV over `w * (CG(g) - CG_mean) + mu_LOO` (`w in [0, 1]`) directly on `confirm_k562_v1.npz` (zero leakage).
  2. **T4-Exp 2 (Zero-Label Confidence Gating):** Strictly target-free inter-decode cosine + specificity-norm routing `w(s_g)`.
  3. **T4-Exp 3 (Temperature Sweep & 1-Pass Hidden-State Ridge Probe):** `T in {0.0, 0.2, 0.4, 0.7}` + single forward-pass Ridge probe (`3-10x` GPU speedup, zero autoregressive sampling noise).
- **Quick self-test (CPU):**
  ```bash
  python3 -B -P orgacell/t4_handoff/cellgemma_v2_t4_blend_gating_probe.py --selftest
  ```

## 3. CPU Integration of Multiscale Frameworks (`D191`, `D192`, `D193`)

- **`XHillock`-inspired bipolar HDC/VSA (`D191`):** Evaluated across `D in {1024, 4096} x K in {32, 64}` on fresh `brca_mbcproject_2022` RNA-seq (`n = 116`, `8` targets); inner-CV hybrid `M3b_Hybrid_Scalar_Plus_HDC` ranks `#1` in `4/4` universes while standalone `M2` reports its honest `10-2` empirical flip (`p = 0.04975` at `D=4096, K=64` vs `p = 0.134` at `D=1024, K=64`, Wilcoxon `p = 0.844`).
- **`DualScale` UV-IR & `triangular-universal-optimality-lean` Riesz `A_2` (`D192`):** Evaluated on fresh `esca_tcga_pan_can_atlas_2018` (`n = 181`: `94` ESCC + `87` EAC, `0` prior mentions) with strictly `0/200` degenerate null draws (`Delaunay` edge-level Balanced Forman `-0.6640`, `MWU p = 9.28e-5`, powered Wilcoxon `p = 0.03125`, `q_6 = 0.01493`; `M6_DualScale` honestly trails `M5_All3`).
- **Lean 4 `v4.34.1` Module `#57` & Four-Stage `12-3` Verifier (`D193`):** `57/57 PASS` (`950` cumulative theorems / `318` definitions, `60/60` std axioms, `0/10` `D101`), `355/355` mechanical checks (`Stage 0 CohortCounts 16/16 + Stage 1 PSV->JSON 66/66 + Stage 2 JSON->Lean 273/273`) + `3/3` negative 1-digit mutations failing `exit 1`.
