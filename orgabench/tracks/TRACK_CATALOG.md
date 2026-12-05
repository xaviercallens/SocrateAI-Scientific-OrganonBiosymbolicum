# OrgaBench Track Catalog (v2.2)

*All biological measurements below are strictly non-clinical research-only demonstrations from public datasets, published together with their negative controls, complement counts, and documented failures to show how the protocol operates.*

---

## Overview of the 5 Benchmark Tracks

| Track | Domain | Public Data Sources | Exchangeability Unit | Core Anti-Leakage / Epistemic Guard |
|---|---|---|---|---|
| **Track 1** | Pharmacogenomic Conformal Efficiency (`CCLE`) | Live cBioPortal `ccle_broad_2019` (`40,978` `SAMPLE` rows, `5,506` `PATIENT` rows; `688` cell lines, `10` drugs, `16`–`28` lineages) | Distinct cell-line lineage (Leave-One-Lineage-Out / group holdout) | Exact predecessor parity (`max |Δ| = 0.000000`), strongest comparator first (`18-1`), coverage beside width (`18-2`, `19-2`). |
| **Track 2** | Cross-Cohort Multi-Omics Transfer & Tissue Specificity | `METABRIC` (`51,528` `PATIENT` rows), `CPTAC-LUAD`, `CPTAC-PAAD`, `GTEx v8` (`54` tissues = **`52` native organs + `2` cultured lines**), `CCLE` MS proteomics (`375` lines) | Independent cohort (`C = 3`, exact `3! = 6` floor `2/6 = 0.333333`) | `features_only_within_sample_z(X)` (`11-5`), standalone `F2_context_only` + complement & worst cell (`15-2`), title-level assay gaps (`19-4`). |
| **Track 3** | Synthetic Graph-ML & Conformal Calibration (`SynthGraphBench`) | Deterministic seeded synthetic spatial/graph generators (stamped `SYNTHETIC / SIMULATED` on every row) | Independent graph instance / split | Strict separation of falsifiable empirical checks (`part_b1`) from algebraic identities (`part_b2`); parity lock (`D118`: `max |Δ| = 0.000000`). |
| **Track 4** | Composable Lean 4 Formalization Invariants (`OrganonBio`) | `44` composable Lean 4 modules (`D17`–`D133`; `690` public theorems & lemmas, `197` public definitions) | Individual theorem + proof skeleton | Statement-level Mathlib4 grep (`13-12`), uniform `0.40` top-3 dual-column audit (`13-13`), `shared proof pattern` (`19-1`), `17-1` naming honesty, pinned `v4.34.1` compilation (`D125`, `D129`, `D133` `20/20` clean). |
| **Track 5** | Real Human Spatial Transcriptomics Geometry (`OrgaCell`) | `Zenodo 4751624` (HER2+ breast, `8` donors), `Zenodo 18306028` (liver met 10x Visium, `2` sections), `NCBI GEO GSE144239` (cSCC, `6` patients, `7,292` spots; `16` sections / `13,826` spots total) | Independent human donor / patient / tissue section (`LODO` / `LOPO`) | Effective sample in headline (`18-3`), warm-start `POT FGW` (`G0 = pi_ref`) upper-envelope guard, platform-matched confounding test (`100 μm ST` vs `55 μm Visium`), mean beside win count (`19-3`). |

---

## Illustrative Demonstrations & Documented Negative Controls

### Track 1 — `CCLE` Conformal Efficiency (`D123`, `D127`, `D131`)
- **Exact Parity Lock:** `D127` matched `D123` across `80` shared rows (`max |Δ| = 0.000000`), and `D131` matched both `D127` (`80` rows) and `D123` (`60` rows) with `max |Δ| = 0.000000`.
- **Self-Refutation Demonstration (`D127 → D131`):** In `D127`, `M8_Jackknife+` narrowed width-to-marginal in `9/10` drugs relative to `M1_Split`, but under-covered out-of-lineage (`0.8868` vs `0.90` target; flagged by `18-2`). When `D131` added calibrated-alpha `M9`, coverage recovered (`0.8868 → 0.9094`, below-nominal drugs `6 → 1`), **but the width advantage disappeared** (`width_to_marginal` `0.8787 → 0.9329`) and `M9` remained worse than competitive baseline `M2_CQR` (Winkler `0.6895` vs `0.6300` at coverage `0.9039`).
- **Comparator Discipline (`18-1`):** `M7a_clip3` beat weak near-marginal `M3_WCP` in `10/10` drugs, yet against competitive `M2_CQR` achieved `6/10` (`Δ = -0.0022`, family-adjusted `q = 0.93`). Under OrgaBench v2.2, `M2_CQR` is always reported first.

### Track 2 — Cross-Cohort Multi-Omics Transfer (`D120`, `D124`, `D128`, `D132`)
- **Negative Control on Leakage (`D112 → D116/D120`):** Removing joint target-feature within-sample scaling (`features_only_within_sample_z`) collapsed label-shuffled null `|ρ|` from `0.57` back to `≈ 0` and restored nominal coverage (`10–12/12`).
- **Honest Context-Only Contrasts (`15-2`, `18-3`, `18-5`):**
  - Lipogenesis 5-gene block (`D124`, `24 cells from 3 cohorts`): positive over `F2_context_only` in `10/24` cells, **complement `14/24` not positive** (median `-0.023`, min `-8.11669`, max `+0.18882`).
  - Polyamine / urea-cycle block (`D128`, `24 cells from 3 cohorts`): positive in `17/24`, **complement `7/24`**, worst cell `CD8A` / `CPTAC_LUAD` (`-1.06972`).
  - Selenocysteine / redox block (`D132`, `24 cells from 3 cohorts`, **`PSTK` RNA-only** with `0/375` CCLE MS proteomics lines per `19-4`): positive in `13/24 (mean Δ = -0.2031 disagrees with win count per 19-3)`, **complement `11/24`**, worst cell `-3.47976`.
  - Exact cohort-unit permutation floor across `3` cohorts is `2 / 3! = 0.333333` (`alpha = 0.05` unreachable by construction), so cross-package contrasts remain strictly *"patterns to examine"* (`18-5`).
- **GTEx v8 Tissue Accounting:** Always distinguishes **`52` native human tissues** from **`2` cultured cell lines** (`54` total entries).

### Track 3 — `SynthGraphBench` (`D106`–`D118`)
- Demonstrated that uncalibrated APS guards suffer `24.4%` false-failure rates at `0.97` (`D110`), motivating exact randomized APS and full false-failure curves (`D114`, `D118`).
- Locked synthetic parity at `max |Δ| = 0.000000` (`D118`) and strictly separated falsifiable empirical checks (`part_b1`) from algebraic identities (`part_b2`).

### Track 4 — Lean 4 `OrganonBio` Invariants (`D17`–`D133`)
- Full lineage: `44` composable modules, `690` public theorems & lemmas, `197` public definitions (registry in [`../../lean/MODULE_REGISTRY.psv`](../../lean/MODULE_REGISTRY.psv)).
- Last three modules (`D125`, `D129`, `D133`) independently compiled **`20/20` clean on pinned `v4.34.1`** with axioms strictly `[propext, Classical.choice, Quot.sound]`, zero `sorryAx`, zero `Finset.single_le_sum`, and zero `17-1` naming overclaims in `D129`/`D133`.

### Track 5 — Real Human Spatial Transcriptomics (`D122`, `D126`, `D130`)
- **`Zenodo 4751624` (HER2+ breast, `8` donors, `D122`):** Full multi-scale `S4` beat spot-only `S1` in `6/8 (while `S2_Spatial_Laplacian_Smooth_LogReg` holds higher pooled LODO Macro-F1 `0.5014` vs `S4` `0.4929`, `18-1`/`19-3`)` donors (complement `2/8`; worst donor `F`: `0.395739` vs `0.321062`, `Δ = -0.074677`), while `S5` beat `S4` in `1/8` (worst `A`: `-0.119117`).
- **`Zenodo 18306028` (liver met, `6 cells from 2 sections`, `D126`):** `S4` beat `S1` in only `2/6` cells, while context-only `S5` matched or beat `S4` in `6/6` cells (worst `ALB__B_0069229_to_A_0069226`, `-0.4966`).
- **3-Organ Pan-Tissue (`GSE144239` `18 cells from 6 patients` + `16` total sections / `13,826` spots, `D130`):** `S4` beat `S5` in `11/18` cells **yet lost on average (`mean Δ = -0.0434`, `S5` mean `R² = 0.1162`)** — illustrating Rule `19-3`! On conformal calibration, `C2` (over-cover `0.9417`, along with `C3` `0.9510`, `C4` `0.9530`, and `C5` `0.9982` all exceeding `0.94` per `19-2`; `C3` Winkler `3.8151` loses to `C2` `3.8410` in `12/18` paired cells) achieved median Winkler `3.8410` at coverage `0.9417`, whereas unclipped weighted `C5` **over-covered** at `0.9982` (`C3` `0.9510`, `C4` `0.9530`) without improving Winkler (`19-2`).
