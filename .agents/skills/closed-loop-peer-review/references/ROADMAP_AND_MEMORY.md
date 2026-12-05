# Organon Biosymbolicum — Persistent Memory & Strategic Roadmap

*Updated: 2026-12-05 (`origin/main` @ `d6d3688` in companion research-package repository `SocrateAI-Scientific-Oncology-Epigenetics`, `133` merged `ext/D` packages, `19` review rounds `REV-01`–`REV-19`)*

---

## 1. Current Verified State (`origin/main` @ `d6d3688`)

| Dimension | Current Milestone | Exact Reference |
|---|---|---|
| **Merged Research Loops** | **`133` packages (`ext/D01`–`ext/D133`, PRs `#1`–`#177`)** | Companion repo `origin/main` @ `d6d3688` |
| **Review Loop Maturity** | **`19` rounds (`REV-2026-12-04-01` → `REV-2026-12-05-07`)**; Waves 34–36 (`D122`–`D133`) merged `4/4` atomically with **zero reappearing defects** in `REV-18` and `REV-19` | `REV-2026-12-05-06` (`18-1`–`18-5`) & `REV-2026-12-05-07` (`19-1`–`19-4`) |
| **Lean 4 Formal Backbone** | **`44` composable modules · `690` public theorems & lemmas · `197` public definitions**; last 3 consecutive upstream modules (`D125`, `D129`, `D133`) independently compiled `20/20` clean on pinned `v4.34.1` Mathlib | `lean/MODULE_REGISTRY.psv` + `lean/OrganonBio/` |
| **OrgaBench Open-Source Hub** | **v2.2.0 (`5` benchmark tracks in `BENCHMARK_SPEC.json`, backing the companion-repo dataset hub)** including `track_5_orgacell_spatial` (3 human tissues: HER2+ breast `Zenodo 4751624`, liver metastasis `Zenodo 18306028`, cutaneous SCC `NCBI GEO GSE144239`) | `orgabench/BENCHMARK_SPEC.json` + `orgabench/tracks/TRACK_CATALOG.md` |
| **Reusable Methodology Skills** | **5 portable agent skills** (`closed-loop-peer-review`, `neurosymbolic-ml-rigor`, `lean4-formal-hygiene`, `elephant-goldfish-critic`, `organon-ci-eval-harness`) + `loop_preflight.py` + `organon_ci.py` | `.agents/skills/` & `.agents/skills.json` |

---

## 2. Key Scientific & Methodological Insights Earned Through Wave 36 (`D122`–`D133`)

1. **Real Spatial Transcriptomics (`D122`, `D126`, `D130` — HER2+ Breast, Liver Metastasis & Cutaneous SCC):**
   - Spatial graph Laplacian smoothing (`S2`, pooled `Macro-F1 = 0.5014`, `+0.0334` vs spot-only `S1`) and Multi-Scale Expr+Laplacian+GUDHI TDA (`S4`, highest mean donor `0.3939`, beating `S1` in `6/8` donors, complement `2/8`, worst donor `F` `-0.0747`) deliver real cross-donor spatial gain on human breast cancer tissue (`Zenodo 4751624`, 8 donors).
   - Warm-start `POT FGW` (`G0 = pi_ref`) completely eliminated Frank–Wolfe upper-envelope violations (`5/10 → 0/10`, `max = 1.39e-17`); exact `8! = 40,320` donor permutation honestly showed `ρ(FGW_dist, F1)` is null (`p = 0.882`).
   - Across the 3 human spatial cohorts (`D130`: `16` pan-tissue sections, `13,826` spots), on the `12` platform-matched `100um ST` sections (`8` breast vs `4` cSCC, `C(12,4) = 495` exact permutations), `within_section_z` collapsed warm-start `POT FGW` separation from `Δ = +0.0401 (p = 0.002020)` under `global_z` to null `Δ = -0.0010 (p = 0.498990)`, while in cSCC conformal transfer all four non-split arms over-covered `0.90` by `> +0.04` (Rule `19-2`: `C2` `0.9417`, `C3` `0.9510`, `C4` `0.9530`, and unclipped `C5` `0.9982` with `21,777` infinite intervals).
2. **Beyond Split Conformal (`D123`, `D127`, `D131` CCLE + `D124`, `D128`, `D132` `METABRIC → CPTAC`):**
   - **Within-distribution CCLE (`D123`/`D131`):** `M2_CQR_QuantileGBR` beat `M1_Split` in `8/10` drugs on Winkler score (`q_BH = 0.0293 < 0.05`) and pushed `2/10` drugs below `W/Marg < 0.70` at `>= 0.90` coverage (`Dabrafenib 0.560`, `Afatinib-2 0.599`). Leak-free linear CQR (`M10`) lowered within-distribution Winkler vs `M2` (`0.5796` vs `0.6055`, `8/10`, `q_BH = 0.0410`) while remaining null under primary out-of-lineage shift (`5/10`, `q_BH = 1.0000`).
   - **Self-refutation (`D127` → `D131`, Rule `18-2`):** `M8_Jackknife+_Ridge` narrowed OOL `W/Marg` to `0.8787` only by under-covering (`0.8868` vs `0.90`); calibrating `M9_Jackknife+_CalibAlpha` restored coverage (`0.9094`) but widened to `0.9329`, losing to `M2` (`3/10`, `q_BH = 0.1099`).
   - **Real Cohort Shift (`D124`, `D128`, `D132`):** High-dimensional density-ratio `WCP` suffers Kish `ESS` collapse (`AUROC ≈ 1.0`), triggering unclipped infinite intervals (`p_{n+1}(x) > alpha`) or `99.5%–100%` lower-clip floor saturation. Context-only `F2_context_only` matched or beat full multi-gene models in `7–14/24` cells across 3 cohorts (`D132`: `13/24` wins yet negative mean `Δ = -0.2031`, illustrating Rule `19-3`).
3. **Closed-Loop Discipline (`REV-15`–`REV-19`):**
   - Atomic wave pushes + Zero-Context Goldfish pre-push critique (writer reports `12` critical defects intercepted across Waves 35–36; critic logs not committed, unverified) eliminated recurring defects across `REV-18` and `REV-19`.
   - `17-1` / `18-4` / `19-1` enforce strict finite-sum `finset_*` naming honesty and mandatory `shared proof pattern` columns in Lean 4 audits.

---

## 3. Active Roadmap (Waves 35 → 37+)

| Wave | Packages | Strategic Roadmap Focus |
|---|---|---|
| **Wave 35 (MERGED — `REV-18`)** | **`ext/D126`–`ext/D129`** | Merged `4/4` with zero reappearing defects (writer reports `6` Goldfish criticals fixed pre-push; unverified); `Organon-Bench v2.1.0`, `43` Lean modules / `670` thms + `190` defs (`D129` compiled `20/20` clean on `v4.34.1`). |
| **Wave 36 (MERGED — `REV-19`)** | **`ext/D130`–`ext/D133`** | Merged `4/4` with zero reappearing defects (writer reports `6` Goldfish criticals fixed pre-push; unverified); `Organon-Bench v2.2.0`, `44` Lean modules / `690` thms + `197` defs (`D133` compiled `20/20` clean on `v4.34.1`, `0/20` proof-skeleton leads `>= 0.40`). |
| **Protocol Release & Wave 37+** | **`OrganonBiosymbolicum` v1.0 & `ext/D134`+** | Open protocol repository (`OrgaBench`, `OrgaCell`, `OrganonBio` Lean 4 library, bilingual EN/FR modular whitepapers, 3-stage peer-review harness) + continued autonomous companion-repo research waves. |
