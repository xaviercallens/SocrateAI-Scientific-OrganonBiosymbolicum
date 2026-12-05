---
name: neurosymbolic-ml-rigor
description: >-
  Apply rigorous neuro-symbolic modeling, conformal calibration, topological data
  analysis (GUDHI), optimal transport (POT FGW), and multi-omics cross-cohort ML
  invariants for Organon Biosymbolicum ext/D## benchmarks and empirical audits.
  Use when designing, executing, or auditing synthetic graph-ML benchmarks,
  CCLE pharmacogenomic scans, or METABRIC/CPTAC/GTEx multi-cohort transfer runs.
---

# Neuro-Symbolic Computational Biology ML & Multi-Omics Rigor

Operational standards for **Organon Biosymbolicum** neuro-symbolic modeling (`GUDHI 3.13`, `POT 0.9.7`, `scikit-learn 1.9.1`, `MAPIE 1.6.0`, `SymPy 1.14`, `Z3 5.4`, `CCLE`/`METABRIC`/`CPTAC`/`GTEx v8`), hardened across `D102`–`D120`.

> **Hard Research Boundary:** Exploratory research and hypothesis generation only. Zero medical/clinical/dose/safety claims, zero NHANES data, zero host paths or personal identifiers.

---

## Track 1 — Synthetic Multi-Scale Graph / TDA / OT / Conformal Benchmarks (`D106` → `D118`+)

1. **Fixed-Benchmark Comparability (`13-1`, `D118`):**
   - When evaluating new models (`A6`, `A7`, ...) against a predecessor benchmark, **hold the exact seed and generated benchmark fixed** and verify `max |Δ| == 0.000000` across ALL predecessor arms (`A1`–`A5`) before reporting deltas.
   - Publish **both** best-block AND best-single-feature comparators (CV and held-out) in the same sentence (`14-1`).
2. **Strict Naming & Disclosure (`09-2`–`09-5`):**
   - NEVER name synthetic ablation arms after real or collided models (`CellGemma`, `OrgaGemma`). Grep `origin/main` first.
   - Put `SYNTHETIC / SIMULATED` in title, header, JSON, script docstring, and BOTH `data_origin` and `model_identity` columns on every PSV row.
3. **Conformal Exactness & Vacuousness Audit (`11-1`, `13-15`, `13-24`, `D118`):**
   - Use **exact randomized APS** for classification conformal sets (or publish the full false-failure rate curve across `[0.90, 0.99]` if conservative).
   - Flag any cell with `q_hat == 1.0` or `mean_set_size == n_classes` as `vacuous_by_construction` in BOTH JSON and prose.
   - Guard two-sided coverage on BOTH sides and publish the exact binomial false-failure rate beside the threshold.
4. **POT FGW Numerical Hygiene (`D114`/`D118`):**
   - Warm-start `ot.gromov.fused_gromov_wasserstein2(..., G0=pi_ref)` to eliminate Frank–Wolfe local-optimum upper-envelope violations, and capture/report all `RuntimeWarning`s via `warnings.catch_warnings(record=True)`.
5. **Falsifiable vs Algebraic Separation (`11-3`, `13-3`, `D118`):**
   - Strictly separate `part_b1_falsifiable_empirical_checks` (tests that can fail on real data) from `part_b2_nonfalsifiable_algebraic_and_smt_specs` (`SymPy` identities and `Z3` bounds).

---

## Track 2 — Live CCLE Pharmacogenomics & Conformal Regression (`D103` → `D119`+)

1. **Canonical Multi-Axis Residualization (`R1`–`R4`):**
   - Calibrate across the 3 orthogonal axes (`Prolif_6g`, `EMT_6g`, `Ribo_6g`) and compute effective dimension `M_eff`.
2. **Transparent Drug Class Curation (`13-19`, `13-20`, `D119`):**
   - Label filtering honestly: `live regex inclusion + explicit curated mechanistic exclusions`.
   - Publish full stats (`r`, `p`, `q`, `n`, `span`, `Target`) for **EVERY** excluded compound (both those that help and those that hurt), and report class coherence **WITH and WITHOUT** exclusions.
   - Deduplicate multiple screens of the same compound; run correlation-preserving permutation coherence at `B >= 10,000` with Monte Carlo SEs.
   - Compute `min_attainable_sign_p = 1 / 2^n` and derive `underpowered_by_construction = (min_attainable_sign_p >= 0.05)` for EVERY class (`D119`).
3. **Uniform `flat_band`, Floor & Conformal Width Efficiency (`13-15`, `13-18`, `13-24`):**
   - Apply `flat_band` (`q99 - q01`) consistently across ALL parts and rows.
   - Print `pre_monotonicity_bh_floor = m/(B+1)` AND `attained_floor = 1/(B+1)` plus bootstrap floor counts.
   - Print `width_to_marginal_ratio` (`mapie_width / no_model_90pct_width`) and `width_to_span_ratio` for every drug/cell, flagging `>= 0.90` as `near_marginal_uninformative`.
   - Surface every computed `lambda_gc` value in prose (never leave diagnostics unread in JSON, `13-21`).

---

## Track 3 — Live Multi-Omics Cross-Cohort Transfer (`METABRIC`, `CPTAC`, `GTEx v8`, `D104` → `D120`+)

1. **Leak-Free Single-Sample Scaling (`11-5`, `D116`/`D120`):**
   - Use **`features_only_within_sample_z`** (standardize ONLY input feature vector `X` per patient; leave target `y` strictly cohort-standardized). Never couple `y` to `X` scaling!
   - Always run `F0_label_shuffled_null` AND the no-model baseline through the exact same split/scaling path.
2. **Mandatory Context-Only Baseline + Complement & Worst Cell (`13-14`, `15-2`):**
   - Whenever modeling `CD8A` or `CDH1` with immune/stromal covariates (`PTPRC+CD68`, `COL1A1+FAP`), ALWAYS fit **`F2_context_only`** standalone.
   - Report BOTH positive count AND complement (`context-only matches or beats full model in X/24 cells`) AND name the single worst negative cell (`15-2`).
3. **Exchangeability-Unit Exact Permutations (`13-16`, `D120`):**
   - For cohort-level associations across `C` cohorts (e.g., `C = 3`), run the exact `C! = 6` cohort-unit permutation, publish `exact_cohort_perm_attainable_abs_rhos`, `floor = 2/6 = 0.3333`, and `alpha_005_unreachable_at_3_cohorts = True`. Label any cell-level p strictly `anti_conservative_reference_only`.
   - Report `09-1` absorption range + predictor SD in the same sentence as `ρ(target_R², shift)`.
4. **Live API Pagination & Scope Provenance (`13-24`, `15-3`):**
   - Paginate cBioPortal `clinical-data` with `pageNumber = 0, 1, ...` (`pageSize = 10000`) until empty/short page; record `pages_fetched`, `rows_fetched_total`, `truncated = False`, and **`User-Agent: Python-urllib/3.11`**.
   - **State every API scope parameter (`clinicalDataType=PATIENT`, `pageSize=10000`) directly beside every row count in `_facts.md` (`15-3`)!**
   - Separate **`52` native GTEx v8 organs** strictly from the **`2` cultured cell lines** (`Cells - Cultured fibroblasts`, `Cells - EBV-transformed lymphocytes`).

See [ML & Statistical Invariants Reference](./references/ml-statistical-invariants.md) for exact formulas and Python verification snippets.
