# Literature Review (2024–2026) & Empirical Synthesis — Confidence-Gated Residuals, DNA Methylation Identity, and Bimodal Ricci Boundaries

> **Scope:** Strictly exploratory computational research only. Zero clinical, diagnostic, prognostic, therapeutic, or dosing claims; zero NHANES data.

---

## 1. Selective / Confidence-Gated Residual Modeling (`CellGemma v2` & `OrgaGemma v4-Gated`)

### Literature Anchor
- **Ahlmann-Eltze, Huber & Anders (*Nature Methods*, 2025)**, *"Deep-learning-based gene perturbation effect prediction does not yet outperform simple linear baselines"*: systematically demonstrated that raw foundation models and graph neural networks suffer from mode collapse / generic mean-shift bias and fail to beat simple linear or leave-one-out (`LOO`) baselines on single-cell perturbation prediction.

### Our Convergent Empirical Evidence (`D186`, `D191`, `D194`, `D198`)
1. **`CellGemma` (`N = 244` K562 knockdowns, `D186`/`D191`):**
   - Raw `CellGemma` trails `LOO` by `-0.00549` (`p = 1.07e-3`), and both Spearman–Brown (`r_inf = 0.1956`) and `1/k` (`r_inf = 0.1951`) decode asymptotes remain below `LOO = 0.1990`, while `3cells - 3seeds = -0.000057`.
   - Yet `CellGemma` beats `WrongKnockdown` by `+0.0210` (`189/244 = 77.5%`), and post-hoc gene-specificity correlates `r = +0.8381` with beating `LOO` (`Q4: 58/61 = 95.1%`, `+0.0338`).
   - **Actionable GPU T4 Runner (`orgacell/t4_handoff/cellgemma_v2_t4_blend_gating_probe.py`, `--selftest PASS`):** Keeps the empirical `LOO` base and injects only `CellGemma`'s centered, zero-label confidence-gated residual `mu_LOO + w(s_g) * (CG(g) - CG_mean)`, plus `T in {0.0, 0.2, 0.4, 0.7}` and 1-pass hidden-state Ridge probe experiments.
2. **`OrgaGemma v4-Gated` (`D194`, `D198`, `orgagemma/v4_confidence_gated_pipeline.py`):**
   - Applying the exact same **"Simple Base (`Coarse + Fine + log A`) + Confidence-Filtered Epistatic Residual"** architecture externally on `MSK-CHORD 2024`-only (`n = 2,358`, `0` overlap, zero external refit):
     - `v4_Gated_Support_Mod` (mean gate `g = 0.782`) raises Macro-AUROC (`0.7876` vs `0.7872` `v4_Raw` & `0.7810` `H0`),
     - **Cuts the generic `Null_2` non-driver freedom share from `48.0%` down to `40.4%`** (increasing specific driver excess from `-0.00571` to `-0.00636`, `p <= 1/201`),
     - Trims `v4_Raw` noise on external clinical `brca_mbcproject_2022` (`ANYTIME_PRD p = 0.0474` vs `v4_Raw`, while honestly remaining a single-external-cohort lead vs `Base_Simple`).

---

## 2. DNA Methylation as the Strongest Histological / Lineage-Identity Layer

### Literature Anchor
- **`crossNN` (*Nature Cancer*, 2025):** Explainable neural pan-cancer DNA methylation classifier discriminating `> 170` tumor types (`~97.8%` pan-cancer / `~99.1%` CNS accuracy across arrays, targeted panels, and nanopore), showing DNA methylation encodes stable developmental / cell-of-origin memory that outperforms RNA-seq under transient transcriptional fluctuations and microenvironment noise.

### Our Convergent Empirical Evidence (`D188`, `D192`, `D195`, `D199`, `D200`)
- Across fresh, 0-prior-mention TCGA cohorts (`LAML`, `ESCA`, `TGCT`, `PCPG`, `THYM`, `UVM`, `KICH`, `UCS`), **`HM450` DNA methylation (`M1_Meth_Only`)** is repeatedly the #1 single modality for histological/lineage identity (`ESCA ESCC vs EAC: +0.865`, `TGCT Seminoma vs Non-Seminoma: +0.810`, `PCPG Pheo vs Para: +0.512`, `THYM Type A+AB vs B1-B3: AUROC 0.857`, `UVM Monosomy-3 vs Disomy-3: AUROC 0.905` with strict chr3 exclusion).
- Crucially, `D199` & `D200` also confirm that matched random CpG panels achieve high methylation accuracy (`> 0.85`), revealing that lineage identity is encoded as **global genome-wide methylome remodeling** rather than a tiny curated gene list, while `D195`'s `PCPG M3_RNA_Plus_CNA` pass does not replicate in `THYM`, `UVM`, `KICH`, or `UCS` (`4/4` fresh cohorts negative).

---

## 3. Discrete Ricci Curvature on Sharply Bimodal vs Continuous Tumor Manifolds

### Literature Anchor
- **Topping et al. (ICLR 2022)** (Balanced Forman Curvature Def. 1 with exact `gamma_max * max(d_i, d_j)` denominator), **`ORC-ManL` (late 2024)** (Ollivier–Ricci curvature detecting inter-manifold shortcut/bridge edges), and **`ORCO` (2025)** (*Ollivier-Ricci Curvature-Omics* multi-omics network robustness).

### Our Convergent Empirical Evidence (`D192`, `D195`, `D196`, `D199`, `D200`)
- Enforcing exact Topping Def. 1 (`gmax * dmax`, unit-tested to `0.00e+00` error on `C_4 = +1.0`, `5x5 Z^2 torus = 0.0`, `4x4 Z^2 torus = +0.5`) and exact Ollivier–Ricci `W_1` (`alpha = 0.5`, verified on `K_4 = +2/3`, `C_4 = +0.5`, `6x6/7x7 Z^2 = 0.0`) with `0/200` empty draws reveals a clean **bimodality regime boundary**:
  - **Sharply bimodal two-lineage tumors (`Delaunay` interior cross-subtype edges):**
    - `ESCA` (`D192`, `n = 181`, `ESCC` vs `EAC`): Balanced Forman `-0.6640` (`p <= 1/201`, `MWU p = 9.28e-5`, `q_6 = 0.0149`).
    - `TGCT` (`D195`, `n = 149`, `Seminoma` vs `Non-Seminoma`): Balanced Forman `-0.1111` (`p <= 1/201`, `MWU p = 6.37e-3`).
    - `THYM` (`D199`, `n = 107`, `Type A+AB` vs `B1-B3`): **BOTH** Balanced Forman (`-0.0970`, `p = 0.0348`) **AND** exact Ollivier–Ricci `W_1` (`-0.0520`, `p = 0.0199`).
  - **Continuous / imbalanced / small-sample manifolds (honest nulls):** `PCPG` (`D195`), `ACC` & `MESO` (`D196`), `UVM` (`D199`), and `KICH` & `UCS` (`D200`, `Ashman D = 0.35 / 0.66`) show null boundary curvature — delineating cleanly *where* discrete Ricci curvature works (bimodal lineage bottlenecks) and *where* it does not.

---

## 4. Formal Lean 4 Backbone (`OrganonBio`, `59` Modules, `990` Theorems / `338` Definitions)
- `D201` (`SocrateAI/NullShareGatingAndWave52Bounds.lean`, pinned `v4.34.1`, `59/59 PASS`, `60/60` std axioms, `0/10` `D101`) formally certifies the `03-2` null-share decomposition, confidence-gated residual convexity, Topping Def. 1 denominator attenuation, and `580/580` 5-stage mechanical verification (`14/14` live cBioPortal source totals + `4/4` negative 1-digit mutations `exit 1`).
