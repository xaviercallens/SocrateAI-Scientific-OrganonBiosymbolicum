# Empirical Epistemic Defect Taxonomy (`REV-01`–`REV-19`)

*Synthesized from 19 numbered review rounds (`REV-2026-12-04-01` through `REV-2026-12-05-07`), 133 research packages (`D01`–`D133`, `origin/main` @ `d6d3688`), and GPU protocol `PR #142`.*

---

## 1. Empirical Convergence Trajectory

| Phase | Review Rounds | Packages | Key Empirical Outcome |
|---|---|---|---|
| **Baseline (Unclosed Loop)** | `REV-01`–`REV-04` | `D77`–`D89` | `12` recurring defects across prior packages; up to `11/20` Lean theorem duplicates (`D89`). |
| **Loop Instantiation** | `REV-05`–`REV-08` | `D90`–`D105` | `WRITER-INSTRUCTIONS.md`, `writer_selfcheck.py`, and `Feedback read:` line introduced; `D98` introduced recomputable clauses; `D102` exposed wrong permutation nulls & unreachable floors. |
| **Neuro-Symbolic ML Transition** | `REV-09`–`REV-12` | `D106`–`D113`, `#142` | First TDA/OT/conformal packages & GPU inference runs; `D108` disproved `08-10` via range-matched counter-measurement (`09-1`); `D112` exposed target-feature scaling leakage (`|ρ| = 0.57`). |
| **Self-Correction & `14-2`** | `REV-13`–`REV-14` | `D114`–`D117`, `#142` | `#142` published its own fidelity gate `FAIL` (`r = 0.359` vs `0.95`); `REV-13` issued 24 instructions partly on the strength of agent reports, four of whose framings proved wrong; `REV-14` recomputed four instructions (all exact) and institutionalized **Rule `14-2`** (recompute before instructing). |
| **Zero-Regression Closure** | `REV-15`–`REV-16` | `D118`–`D121`, `#142` | First round with **zero reappearing defects (`REV-15`)**: `D118` predecessor parity `max|Δ| = 0`, `D120` exact `3! = 6` cohort permutation (`p = 1.0000`/`0.6667`, irreducible floor `2/6 = 0.3333`, contrasting `D116`'s naive `4.12e-4`), `D121` `9/9` verified Lean theorems. |
| **Independent Lean Compile & `17-1`** | `REV-17` (`2026-12-05-05`) | `D122`–`D125` | `4/4` atomic packages answered feedback; independent Lean compile of `D125` on pinned `v4.34.1` (`20/20` clean axioms; `D121` had already been compiled independently in the owner session, and `D117` fails on this toolchain); caught Defect 12 regression (`17-1`: `weyl_*`/`davis_kahan_*` naming overclaim in `D125`). |
| **Goldfish Pre-Push Audit & `18-1`–`18-5`** | `REV-18` (`2026-12-05-06`) | `D126`–`D129` | `4/4` merged cleanly with **zero reappearing defects** (writer reports `6` criticals intercepted pre-push by Goldfish; logs not committed, unverified); `D129` compiled `20/20` clean on `v4.34.1` answering `17-1`; `D127` exact parity `max|Δ| = 0.000000` over `80` shared rows. |
| **Self-Refutation & `19-1`–`19-4`** | `REV-19` (`2026-12-05-07`) | `D130`–`D133` | `4/4` merged cleanly with **zero reappearing defects** (writer reports `6` more criticals intercepted pre-push; logs not committed, unverified); `D131` tested & refuted `D127`'s `M8` width claim; `D133` compiled `20/20` clean on `v4.34.1` (with `D121`, `D125`, `D129`: four modules compiled by the reviewer). |

---

## 2. The 8 Orthogonal Failure Families & Permanent Countermeasures

### Family 1 — Benchmark Comparability & Naming Integrity

| ID | Failure Mode | Historical Instance | Permanent Countermeasure |
|---|---|---|---|
| **F1.1** | Moving comparator disguised as model gain (`13-1`) | `D110→D114`: `A5` dropped `0.9444 → 0.9330` while comparator shifted `9×` further and changed arm identity (`A2 → A4`). | Hold benchmark data & seed byte-exact; rerun predecessor arms and verify `max |Δ| == 0.000000` (`D118`, `D127`, `D131`). |
| **F1.2** | Weakest comparator spotlighted (`11-4`, `14-1`, `18-1`) | `D127` led with `M7a_clip3` beating weak `M3_WCP` (`10/10`) while vs competitive `M2_CQR` it was `6/10` (`-0.0022`, `q = 0.93`). | **Rule `18-1`**: Always put the contrast with the **strongest baseline in the table's own column** (lowest Winkler at nominal coverage) first; relegate weak-baseline wins to a footnote. |
| **F1.3** | Arm named after an uncalled model (`09-2`, `09-3`) | `D106` named a logistic regression `OrgaGemma`, colliding with `D26`–`D28` on `origin/main`. | `git grep` `origin/main` before naming; name arms strictly after what they consume (`A5_Full_MultiScale_CalibLogReg`), and put `data_origin` + `model_identity` on every PSV row. |
| **F1.4** | Synthetic vs real ambiguity (`D86`, `D90`) | Calling a random split a "locked holdout" or omitting `SIMULATED` from PSV rows. | Reserve `locked` strictly for a committed file; stamp `SYNTHETIC / SIMULATED` in header, JSON, script docstring, and every PSV row. |

### Family 2 — Data Leakage, Scaling & Covariate Proxies

| ID | Failure Mode | Historical Instance | Permanent Countermeasure |
|---|---|---|---|
| **F2.1** | Per-sample scaling couples target `y` to features `X` (`11-5`) | `D112` standardized `y` using the same per-patient mean/SD as `X`, producing shuffled-label null `|ρ| = 0.57` and `3/12` coverage. | Enforce `features_only_within_sample_z(X)` (standardize ONLY input features `X`, leave `y` cohort-z) and verify shuffled-label null `R² ≈ 0` (`D116`, `D120`). |
| **F2.2** | Group-holdout non-null shuffled control (`09-16`) | `D107` lineage holdouts produced `-0.31` (`p = 1.7e-13`) under shuffled labels. | Run the no-model baseline through the identical shuffled-label control and print both side-by-side. |
| **F2.3** | Context proxy beats full model (`13-14`, `15-2`) | `D116` `PTPRC+CD68` context block alone beat the full 5-gene block on `CD8A`. | Always fit standalone `F2_context_only`; report positive count, **complement count**, median/min/max, and **single worst cell** (`D120`, `D124`, `D128`, `D132`). |
| **F2.4** | Positive control reads out perturbed gene (`10-8`) | `#142` scored a gene set containing the knocked-down gene `MYC`. | Assert programmatically `set(perturbed_genes).isdisjoint(set(readout_genes))`. |

### Family 3 — Statistical Power, Exchangeability & Effective Sample Size

| ID | Failure Mode | Historical Instance | Permanent Countermeasure |
|---|---|---|---|
| **F3.1** | Wrong exchangeability unit (`13-16`) | `D116` cell-level `p = 4.12e-4` over `15` cells from only `3` cohorts. | Compute exact `C!` cohort-unit permutation (`3! = 6`, floor `2/6 = 0.333333`, `alpha_005_unreachable = True`); label cell-level `p` `anti_conservative_reference_only` (`D120`). |
| **F3.2** | Unreachable permutation / sign-test floor (`13-6`, `13-18`, `13-20`) | `D102`/`D115` reported underpowered sign tests (`1/2^n >= 0.0625`) or conflated BH floor `m/(B+1)` with `1/(B+1)`. | Print `min_attainable_p`, `pre_monotonicity_bh_floor`, `attained_floor`, count on floor, and `underpowered_by_construction = (min_attainable_p >= 0.05)`. |
| **F3.3** | Effective sample hidden behind cell count (`18-3`) | `D126` headlined `6/6` and `2/6` without disclosing that all `6` cells came from `2` tissue sections. | **Rule `18-3`**: Write the effective independent unit count in every title/headline (`6 cells from 2 sections`, `18 cells from 6 patients`, `24 cells from 3 cohorts`). |
| **F3.4** | Win count contradicting mean (`19-3`) | `D130` `S4` beat `S5` in `11/18` cells while losing on average (`-0.0434`); `D131` reported Winkler/`Recall@50` win counts without means. | **Rule `19-3`**: Print the headline mean directly beside the win count whenever the two disagree (and extend to all primary metric contrasts). |
| **F3.5** | Duplicate screens & correlated drugs (`11-7`, `13-24`) | `D111`/`D115` within-class `r = +0.346` inflated naive sign tests `125×`. | Deduplicate to distinct compounds and run correlation-preserving permutation coherence (`B >= 10,000`) with Monte Carlo SEs. |
| **F3.6** | Length-coupled statistic & untested cross-package contrast (`12-4`, `16-1`, `18-5`) | `#142` `T` correlated `r = 0.983` with list length; `D128` contrasted `17/24` vs `D124`'s `10/24` across two gene sets and 3 cohorts. | Fix score length `K = 250` (`#142`); **Rule `18-5`**: frame untested cross-package contrasts strictly as *"a pattern to examine"*, never as a finding. |

### Family 4 — Conformal Efficiency, Coverage Balance & Guard Design

| ID | Failure Mode | Historical Instance | Permanent Countermeasure |
|---|---|---|---|
| **F4.1** | Interval wider than no-model marginal (`13-15`, `13-24`) | `D115`/`D116` median `width_to_marginal_ratio = 0.964` (`28/96 > 1.00`). | Print `width_to_marginal_ratio`, `width_to_span_ratio`, and Winkler score on every cell; flag `>= 0.90` as `near_marginal_uninformative` and `q_hat == 1.0` as `vacuous_by_construction`. |
| **F4.2** | Width win without coverage beside it (`18-2`) | `D127` `M8_Jackknife+` narrowed width in `9/10` drugs while under-covering (`0.8868` vs `0.90`). | **Rule `18-2`**: Print `(coverage X vs 0.90)` in the same sentence as every width claim, explicitly naming every arm below nominal target. |
| **F4.3** | Unreported over-coverage buying coverage with width (`19-2`) | `D130` unclipped weighted `C5` hit `0.9982` coverage (`C3` `0.9510`, `C4` `0.9530`) without improving Winkler over `C2`. | **Rule `19-2`**: Explicitly name every arm exceeding nominal coverage by **`> +0.04`** (`> 0.94` at `1 - α = 0.90`) using the word **`over-cover`**. |
| **F4.4** | Vacuous algebraic checks mixed with falsifiable tests (`11-2`, `11-3`) | `D106`/`D110` mixed `2.22e-16` algebraic identities with empirical tests. | Strictly partition `part_b1_falsifiable_empirical_checks` and `part_b2_nonfalsifiable_algebraic_and_smt_specs`. |
| **F4.5** | Floor saturation & infinite intervals under WCP (`D128`, `D132`) | Extreme likelihood-ratio weights collapse Kish `ESS` or push test-point mass `p_test > α`, yielding `±∞` intervals. | Report Kish `ESS`, `cal_floor_saturated_frac`, and exact finite-threshold attainment (`hi / lo <= (α / (1 - α)) * |s|`, formalized in Module #43). |

### Family 5 — Selection Transparency & API Reproducibility

| ID | Failure Mode | Historical Instance | Permanent Countermeasure |
|---|---|---|---|
| **F5.1** | Asymmetric excluded-item disclosure (`13-19`) | `D115` omitted stats for excluded `Foretinib` (which changed `EGFR_ERBB` `8/8 → 9/10`). | Publish complete stats for every excluded item and report metrics both WITH and WITHOUT exclusions. |
| **F5.2** | Silent pagination truncation & omitted API scope (`13-24`, `15-3`) | `pageSize=50000` dropped `1,528 / 51,528` rows; omitted `clinicalDataType=PATIENT` defaulted to `SAMPLE`. | Loop `pageNumber` until short/empty page, record `truncated = False`, and echo `clinicalDataType` + `pageSize` beside every row count. |
| **F5.3** | Non-deterministic tie-breaking (`D91`) | Mode/max over unordered Python sets depended on `PYTHONHASHSEED`. | Enforce `PYTHONHASHSEED=0` and explicit deterministic sort keys. |

### Family 6 — Lean 4 Formal Verification Hygiene

| ID | Failure Mode | Historical Instance | Permanent Countermeasure |
|---|---|---|---|
| **F6.1** | Theorem/title name claiming more than statement carries (`17-1`, `18-4`) | `D125` named `Finset`/`ℝ` sums `weyl_*` and `davis_kahan_*` with no matrices, eigenvalues, or subspaces. | **Rules `17-1` & `18-4`**: Name every theorem AND module title strictly for the objects defined in Lean (`finset_*`, *"Finite-Sum"*), and include an explicit scope disclaimer sentence in header and facts. |
| **F6.2** | Unclassified proof-skeleton overlap (`13-13`, `18-4`, `19-1`) | `D133` classified `finset_edge_restr_energy_nonneg` vs `laplacianQuad_nonneg` (`0.86` match, identical 4-line proof) as *genuinely different*. | **Rules `13-13`, `18-4`, `19-1`**: Audit **top-3 statement AND top-3 proof-skeleton** matches at uniform `0.40` floor, adding an explicit **`shared proof pattern`** column; identical proof pattern on a new index set = **`corollary`**, not *genuinely different*. |
| **F6.3** | Re-proving Mathlib lemmas (`13-12`) | `D117` wrote 113 lines re-proving `Real.cosh_le_exp_half_sq`. | Run statement-level search over local `mathlib4` BEFORE writing any theorem; cite Mathlib counterparts directly. |
| **F6.4** | Conflating theorems with public definitions (`15-4`) | `D121` reported `630` declarations excluding `6` public definitions. | Count **`public theorems and lemmas`** (`690`) and **`public definitions`** (`197`) separately everywhere. |
| **F6.5** | Toolchain-fragile lemmas & docstring false-triggers (`D117`, `REV-15`) | `D117` used `Finset.single_le_sum` (breaking `v4.34.1`); `REV-15` hit `"0 sorry"` in a docstring. | Avoid `Finset.single_le_sum`; keep forbidden tactic tokens (`sorry`, `admit`, `norm_num`, `private`) out of Lean source AND docstrings; verify on pinned `v4.34.1` (`20/20` clean `[propext, Classical.choice, Quot.sound]`). |

### Family 7 — Prose, Title Honesty & Retraction Discipline

| ID | Failure Mode | Historical Instance | Permanent Countermeasure |
|---|---|---|---|
| **F7.1** | Prose contradicting JSON (`09-12`, `09-15`, `13-17`) | Hardcoded `"sits astride 0.05"` contradicted CI `[0.0431, 0.0489]`; stale catalog sums (`553` vs `550`). | Enforce `build_facts_markdown(reloaded_json) == facts_md` and recompute all sums directly from artifacts. |
| **F7.2** | Title naming an entity absent from primary assay (`19-4`) | `D132` title named `PSTK` despite `0/375` mass-spec lines in `ccle_broad_2019_protein_quantification`. | **Rule `19-4`**: Disclose primary-axis data absence directly in the **H1 title** (e.g., *"`PSTK` RNA-only"*). |
| **F7.3** | Unfiled retractions & off-`main` `Files opened` (`10-1`, `11-1`, `12-9`, `13-21`) | Old claim left in `_facts.md` after retraction; off-`main` branch path listed in `Files opened`. | Verify retractions with `git grep`; list only `origin/main` paths in `## Files opened`. |

### Family 8 — Review Loop, Tooling & Operational Preconditions

| ID | Failure Mode | Historical Instance | Permanent Countermeasure |
|---|---|---|---|
| **F8.1** | Reviewer instructing before recomputing (`14-2`) | Round 13 issued instructions on agent reports, four of whose framings proved wrong (found in Round 14). | **Rule `14-2`**: Recompute from source / `origin/main` / live API BEFORE filing any numbered instruction. |
| **F8.2** | Mid-round push skew & binary checker crash (`16-5`) | Late pushes split waves across sweeps; `.tar.gz` crashed text-only selfcheck. | Atomic Wave Push (`<= 30s` window), closing reviewer re-sweep of branch & PR tip SHAs, and binary-safe file guards. |
| **F8.3** | Unlogged host schedule / shared GPU lease (`16-3`, `17-2`) | Co-tenant cron collision and unverified remote host clock/lease path. | Log `date -u`, timezone, full `crontab -l`, and `gpu_lease.status()` before the first model call. |
