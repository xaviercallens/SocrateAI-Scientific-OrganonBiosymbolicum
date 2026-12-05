# Lessons Learned Compendium: 16 Review Rounds (`REV-2026-12-04-01` → `REV-2026-12-05-04`)

Synthesized from `program/WRITER-INSTRUCTIONS.md`, `program/REVIEW-ROUNDS.psv`, and all 12 written feedback files (`FEEDBACK-REV-2026-12-04-05.md` through `FEEDBACK-REV-2026-12-05-04.md`) spanning packages `D36`–`D121` and GPU protocol `PR #142`.

---

## Trajectory Summary

| Phase | Rounds | Packages | Defining Milestone |
|---|---|---|---|
| **Baseline (Unclosed Loop)** | `REV-01`–`REV-04` | `D77`–`D89` | 12 recurring defects across 60 packages; up to 11/20 Lean duplicates (`D89`). |
| **Loop Instantiation** | `REV-05`–`REV-08` | `D90`–`D105` | `WRITER-INSTRUCTIONS.md` + `writer_selfcheck.py` + `Feedback read:` line introduced; `D98` taught recomputable clauses; `D102` exposed wrong permutation null & unreachable floor. |
| **Neuro-Symbolic ML Transition** | `REV-09`–`REV-12` | `D106`–`D113`, `#142` | First ML/TDA/OT/conformal packages + first real GPU inference pass; `D108` proved `08-10` wrong with a range-matched counter-measurement (`09-1`); `D112` exposed target-feature scaling leakage (`|ρ|=0.57`). |
| **Self-Correction & Calibration** | `REV-13`–`REV-14` | `D114`–`D117`, `#142` | `#142` retracted its own VRAM excuse, ran the fidelity gate, and published its `FAIL` (`r=0.359` vs `0.95`) as headline; `REV-14` proved 4 reviewer instructions wrong and institutionalized `14-2` (recompute before instructing). |
| **Zero-Regression Closure** | `REV-15`–`REV-16` | `D118`–`D121`, `#142` | **First round with ZERO reappearing defects (`REV-15`)**: `D118` held predecessor benchmark byte-exact (`max|Δ|=0`), `D120` ran exact `3!=6` cohort permutation destroying its own `D116 naive 4.12e-4 [floor 0.3333] / D120 exact 3!=6 p=1.0000`, `D121` matched `9/9` independent Lean theorems; `#142` measured `1.693x` gate impossibility and piloted fixed-`K=250` fix (`r=0.983 → 0.174`). |

---

## The 8 Orthogonal Failure Families & Permanent Countermeasures

### Family 1 — Benchmark Comparability & Naming Integrity
1. **Moving comparator disguised as model gain (`D110→D114`, `13-1`):** `A5` dropped `0.9444 → 0.9330` while the comparator dropped `9x` further and changed arm identity (`A2 → A4`).
   - *Countermeasure (`D118`):* Hold benchmark seed & data byte-exact (`max |Δ| = 0.000000`), publish predecessor arm identity + full per-arm delta table (`A1`–`A5`) before reporting new arms (`A6`, `A7`).
2. **Weaker comparator substitution (`D106→D110`, `11-4`):** Reporting `+0.160` over a 1D feature while block-vs-block gain is `+0.0003` straddling zero.
   - *Countermeasure (`14-1`):* Publish BOTH best-block and best-single-feature comparators (CV and held-out) in the same sentence.
3. **Arm named after an uncalled model (`D106`, `09-2`/`09-3`):** Naming a logistic regression `OrgaGemma` when `OrgaGemma` already exists on `main` (`D26`–`D28`).
   - *Countermeasure:* `git grep` `origin/main` before naming anything; name arms strictly after what they consume (`A5_Full_MultiScale_CalibLogReg`), and put BOTH `data_origin` and `model_identity` on every PSV row.
4. **Synthetic / simulated ambiguity (`D86`, `D90`, `D106`):** Calling a random draw a "locked holdout" or omitting `SIMULATED` from table rows.
   - *Countermeasure:* Reserve `locked` exclusively for a committed file; put `SYNTHETIC / SIMULATED` in header, JSON, script docstring, and every PSV row.

### Family 2 — Data Leakage, Scaling & Covariate Proxies
5. **Per-sample scaling couples target `y` to features `X` (`D112`, `11-5`):** Standardizing `y` using the same per-patient mean/SD as `X` produced label-shuffled null `|ρ| = 0.57` and `3/12` coverage.
   - *Countermeasure (`D116`, `D120`):* Use `features_only_within_sample_z` (standardize ONLY input features `X`, leave target `y` cohort-z) and verify label-shuffled null `R² ≈ 0` and `10–12/12` nominal coverage.
6. **Group-holdout non-null shuffled control (`D107`, `09-16`):** Holding out whole lineages made shuffled-label controls return `-0.31` (`p = 1.7e-13`).
   - *Countermeasure:* Run the **no-model baseline** through the exact same shuffled-label control and print both side-by-side.
7. **Covariate block is a near-proxy of the target (`D116`, `13-14`, `15-2`):** `PTPRC+CD68` alone beat the full 5-gene block on `CD8A`.
   - *Countermeasure (`D120`, `15-2`):* Always fit `F2_context_only` standalone, publish BOTH favorable count AND complement (`10/24` matched/beaten by context-only), and name the single worst negative cell (`CDH1` on `CPTAC_PAAD`: `−2.4707` vs `+0.0235`).
8. **Positive control reads out the perturbed gene (`#142`, `10-8`):** Knocking down `MYC` and scoring a gene set containing `MYC`.
   - *Countermeasure:* Programmatically diff perturbation set against readout set (`assert set(perturbed).isdisjoint(readout)`).

### Family 3 — Statistical Power, Exchangeability & Permutation Floors
9. **Wrong exchangeability unit (`D116→D120`, `13-16`):** Cell-level `p = 4.12e-04` over 15 cells from only 3 cohorts is anti-conservative by 3 orders of magnitude.
   - *Countermeasure (`D120`):* Compute the exact `3! = 6` cohort-unit permutation (`attainable floor = 2/6 = 0.3333`, `alpha_005_unreachable_at_3_cohorts = True`), report the honest null (`p = 0.667 / 1.000`), and preserve the old number clearly labeled `anti_conservative_reference_only`.
10. **Wrong permutation null (`D102`):** Permuting component columns independently destroyed row pairing.
    - *Countermeasure:* Explicitly state what the permutation destroys and verify the null distribution varies appropriately across units.
11. **Unreachable permutation / sign-test floor (`D102`, `D115`, `13-6`, `13-18`, `13-20`):** Sign test with `n = 2..4` (`1/2^n >= 0.0625`) reported as "measured null"; BH-adjusted floor `m/(B+1)` vs attained `1/(B+1)` conflated.
    - *Countermeasure (`D118`, `D119`):* Print `min_attainable_p`, `pre_monotonicity_bh_floor = m/(B+1)`, `attained_floor = 1/(B+1)`, count on floor, and derive `underpowered_by_construction = (min_attainable_p >= 0.05)`.
12. **Duplicate screens & correlated drugs treated as independent (`D111`, `D115`, `11-7`, `13-24`):** Duplicate compounds inflated sign counts; median within-class `r = +0.346` inflated naive sign tests `125×`.
    - *Countermeasure (`D112`, `D115`, `D119`):* Deduplicate to distinct compounds (quantifying duplicate disagreement floor) and run correlation-preserving permutation coherence at `B >= 10,000` with Monte Carlo SEs.
13. **Cap applied to one side of a length-coupled statistic (`#142`, `12-4`, `16-1`, `16-2`, `16-6`):** `T` correlated `r = 0.983` with list length; 95th-percentile threshold (`15.14`) sat at `1.693x` the cap-compliant max (`8.94`), with `9.2x` repeat spread on identical input.
    - *Countermeasure (`#142` `b411e49`):* Score a fixed first `K` items (`K = 250`, where `0/19` fall short, dropping Pearson `0.983 → 0.174`), report BOTH Pearson and residual Spearman (`0.339`), publish the cap-vs-threshold ratio (`unsatisfiable_by_construction`), and publish within-input repeat spread beside any threshold.
14. **One-off criterion where it returns zero (`D112`, `11-6`):** Using `p < 0.01` in one audit when `q < 0.05` is used everywhere else.
    - *Countermeasure:* Fix criteria uniformly across the package and print nominal values beside every count.

### Family 4 — Conformal Efficiency, Calibration & Guard Design
15. **Conformal interval wider than no-model marginal (`D115`, `D116`, `13-15`, `13-24`):** Median ratio `0.964` (`28/96 > 1.00`); `Dasatinib` interval `1.051` vs `0.965` span.
    - *Countermeasure (`D119`, `D120`):* Compute and print `width_to_marginal_ratio` (`mapie_width / no_model_90pct_width`) and `width_to_span_ratio` on EVERY cell, flagging `>= 0.90` as `near_marginal_uninformative` and `q_hat == 1.0` / `set_size == K` as `vacuous_by_construction`.
16. **Uncalibrated or one-sided stochastic guard (`D106`, `D110`, `09-14`, `11-1`):** Guard calibrated at `p = 0.90` when non-randomized APS is conservative (`> 0.90`), giving `24.4%` false-failure rate at `0.97`.
    - *Countermeasure (`D114`, `D118`):* Use exact randomized APS (or publish the full false-failure curve across `[0.90, 0.99]`) and guard two-sided quantities on both sides.
17. **Vacuous / algebraic checks mixed with falsifiable tests (`D106`, `D110`, `#142`, `11-2`, `11-3`, `13-3`):** Algebraic identities returning `2.22e-16` or self-comparison checks (`None != None`) presented alongside empirical tests.
    - *Countermeasure (`D118`):* Strictly split `part_b1_falsifiable_empirical_checks` from `part_b2_nonfalsifiable_algebraic_and_smt_specs`; test every guard on real writer output (never hand-crafted dicts).

### Family 5 — Selection Transparency & API Reproducibility
18. **Asymmetric excluded-drug disclosure (`D115`, `13-19`):** Publishing stats for the excluded drug that helped while withholding `Foretinib` (which weakened `EGFR_ERBB` from `8/8` to `9/10`).
    - *Countermeasure (`D119`):* Publish full stats (`r`, `p`, `q`, `n`, `span`, `Target`) for EVERY excluded item and report class metrics WITH and WITHOUT exclusions; label filters honestly (`live regex + curated mechanistic exclusions`).
19. **Silent API pagination truncation & omitted scope parameters (`D116`, `D120`, `13-24`, `15-3`):** `pageSize=50000` silently dropped `1,528 / 51,528` rows; omitting `clinicalDataType=PATIENT` defaulted to `SAMPLE` (`27,868` rows).
    - *Countermeasure (`D120`, `15-3`):* Loop `pageNumber = 0, 1, ...` until empty/short page, record `pages_fetched`, `rows_fetched_total`, `truncated = False`, AND state every scope parameter (`clinicalDataType=PATIENT`, `pageSize=10000`) directly beside every row count.
20. **Silent class dropping (`D107`, `09-17`):** Silently dropping 5 of 7 predecessor classes.
    - *Countermeasure:* Re-enumerate all inherited classes or explicitly list every dropped class and why.
21. **Non-deterministic hash-order tie-breaking (`D91`) & unseeded generation (`#142`):** Counter/max over unordered set depended on `PYTHONHASHSEED`.
    - *Countermeasure:* Run with `PYTHONHASHSEED=0`, sort explicitly with documented tie-break keys, record all seeds and sampling parameters, and keep full scored outputs.

### Family 6 — Lean 4 Formal Verification Hygiene
22. **Statement/proof-level duplicates & renamed definitions (`D85`, `D89`, `D101`, `D105`, `D113`, `D117`, `13-13`):** Top-1 pairing hid a true skeleton match at `0.50` behind a `0.54` decoy; asymmetric floors (`0.50` vs `0.40`) missed exact-threshold overlaps.
    - *Countermeasure (`D121`):* Diff definitions AND theorems; publish **TOP-3 statement matches AND TOP-3 proof-skeleton matches** under a **uniform `0.40` floor in BOTH columns**, with per-pair `concrete_reading` for every lead `>= 0.40`.
23. **Re-proving Mathlib lemmas (`D117`, `13-12`):** 113-line hand proof collapsed to Mathlib's `Real.cosh_le_exp_half_sq`.
    - *Countermeasure (`D121`):* Search ALL of local `mathlib4` **by statement** (not subject area) before classifying theorems; cite unimported Mathlib counterparts explicitly; keep independent counts ultra-conservative (`D121`: `9/20` self-discounted = `9/9` verified).
24. **Conflating theorems with public definitions (`D121`, `15-4`):** Reporting `630 public declarations` when `6` public definitions were excluded.
    - *Countermeasure:* Report **`public theorems and lemmas`** and **`public definitions`** as separate explicit counts everywhere.
25. **Unbuildable root & unverified Mathlib compile (`D121`, `14-3`, `15-1`, `15-5`):** Root `SocrateAI.lean` imports `N` modules while only `1` is embedded; reviewing machine lacks built Mathlib.
    - *Countermeasure:* State in one explicit sentence in the body that a reader must first reconstruct `N-1` prior files from `origin/main` using the published SHA-256 hashes; mark environment `writer-reported` and defer Tier `[A]` to dual-env `sim/lean_gate_file.py` + owner decision.
26. **Docstring false-triggers (`REV-15` near-miss #3):** Writing `0 sorry, 0 admit, 0 norm_num` inside a Lean docstring triggered naive text scans.
    - *Countermeasure:* Keep forbidden-tactic words out of Lean docstrings (report zero-tactic counts in JSON/`_facts.md`, not as literal tactic names inside `.lean` comments), and strip comments in automated checkers.

### Family 7 — Prose, Interpolation & Retraction Discipline
27. **Unconditional pass strings & hardcoded disclosure counts (`D106`, `D115`, `09-12`, `13-17`):** Hard-coded `"sits astride 0.05"` contradicted the neighboring CI `[0.0431, 0.0489]`.
    - *Countermeasure:* Generate EVERY number AND EVERY characterising phrase via Python conditionals from the saved JSON, and assert `build_facts_markdown(reloaded_json) == facts_md`.
28. **Arithmetic contradicting own artifacts (`D109`, `09-15`):** `553` vs `550` from copying a stale catalog row instead of summing artifacts.
    - *Countermeasure:* Recompute EVERY cumulative total directly from hash-verified artifacts.
29. **Unread diagnostic flags & unfiled retractions (`D112`, `#142`, `12-9`, `13-21`):** Computing `lambda_gc` or `context_only` in JSON while omitting it from prose; retracting in `protocol/` while leaving the old claim in `_facts.md` and docstrings.
    - *Countermeasure:* Print every diagnostic computed in JSON; verify every retraction with `git grep` returning ONLY the retraction itself; quote verbatim or mark elisions explicitly.
30. **Listing off-`main` paths in `## Files opened` (`10-1`, `11-1`):** Triggers `writer_selfcheck.py` blocking failure.
    - *Countermeasure:* List ONLY paths verified on `origin/main` in `## Files opened`; note off-`main` remote branches in prose.

### Family 8 — Review Loop, Tooling & Operational Preconditions
31. **Reviewer writing an instruction before recomputing (`REV-13` → `REV-14`, `14-2`):** Four reviewer instructions in Round 13 were wrong; checking first in Round 15 caught 4 reviewer near-misses before shipping them.
    - *Countermeasure:* **Never relax `14-2`**: recompute every comparison directly against `origin/main` or the live API before filing any defect.
32. **Mid-round arrivals missed by single-sweep review (`REV-13`, `REV-15`, `REV-16`):** Late pushes arrived 12 minutes after opening sweep in 3 consecutive rounds.
    - *Countermeasure:* Always perform a closing re-sweep of BOTH branch lists AND every open PR's tip SHA before closing a round.
33. **Binary file crashing text-only selfcheck (`REV-16`, `16-5`):** First `.tar.gz` under `results/` raised `UnicodeDecodeError` in `writer_selfcheck.py`.
    - *Countermeasure:* Detect non-UTF-8/binary payloads explicitly and report them as a structured finding instead of crashing.
34. **Shared-resource collision & wrong inward diagnosis (`#142`, `16-3`, `17-2`):** Unread GPU lease + unread crontab broke two co-tenant scheduled jobs after resuming on an inward misdiagnosis; different host timezone/paths made remote verification impossible.
    - *Countermeasure:* Put shared-lease acquisition, co-tenant schedule inspection, AND pre-run host evidence (`date -u`, timezone, full `crontab -l`, `import gpu_lease` + `gpu_lease.status()`) into the run log before the first model call (`17-2`).

---

## Round 17 Update (`REV-2026-12-05-05`, `D122`–`D125` merged → `ee93980`)

- **Historic Milestones:**
  - All `4/4` packages (`D122`, `D123`, `D124`, `D125`) arrived atomically, answered `REV-15`/`REV-16` by number with exact recomputed figures, and merged cleanly in one pass (`PRs #163–#166`).
  - **Independent Lean 4 compilation achieved (`15-1` milestone):** Reviewing host located built Mathlib at pinned `v4.34.1` and independently compiled `D125` Module #42 with exit `0`, `0` errors, and `20/20` clean `[propext, Classical.choice, Quot.sound]` axioms.
- **Defect 12 Regression (`17-1`) — Theorem/Title Name Claiming More Than Statement Carries:**
  - `D125` named `Finset`-sum algebraic bounds `weyl_*` and `davis_kahan_*` (and put `Weyl / Davis–Kahan` in the title) despite having no matrix, eigenvalue, or inner-product subspace in the Lean statements.
  - *Permanent Countermeasure (`17-1`, automated in `loop_preflight.py`):* Name EVERY theorem AND module title strictly for the mathematical objects present in the Lean statement (e.g., `finset_weighted_quantile_*`, `finset_edge_dirichlet_energy_*`). If a theorem is a finite-sum `Finset` form over `ℝ` without matrices/eigenvalues/cohomology complexes, state that explicitly in the **title**, docstring, and facts file — NEVER borrow a classical matrix/operator/cohomology name unless those objects are formalized in the statement!

---

## Round 18 Update (`REV-2026-12-05-06`, `D126`–`D129` merged → `3d34e58`)

- **Zero-Regression + First Goldfish-Audited Wave Milestone:**
  - All `4/4` packages (`D126`–`D129`, PRs `#168`–`#171`) merged cleanly in one pass with **ZERO reappearing defects**; pre-push zero-context Goldfish audit caught and fixed 6 criticals before GitHub ever saw them.
  - **`D129` Module #43 compiled first time on pinned `v4.34.1` (`20/20` clean `[propext, Classical.choice, Quot.sound]`, zero `sorryAx`)** — two Lean packages in a row verified by independent compilation on `v4.34.1`.
- **Five Surgical Refinements (`18-1`–`18-5`):**
  - **`18-1` Strongest comparator first:** Always lead headlines with the contrast against the **strongest competitive baseline** (lowest Winkler at nominal coverage); relegate weak-baseline wins to a footnote.
  - **`18-2` Coverage beside every width claim:** Never state a width win without `(coverage X vs 0.90)` in the exact same sentence, naming arms below target.
  - **`18-3` Effective sample size in title/headline:** Write the true independent unit count beside every cell count (`6 cells from 2 sections`, `24 cells from 3 cohorts`).
  - **`18-4` Lean neighbour differentiation & algebraic scope sentence:** Explicitly classify high-similarity pairs (`same statement restated`, `genuinely different (how)`, or `corollary`) and state *"these are algebraic facts about a weighted finite sum, not [conformal/cohomology] guarantees."*
  - **`18-5` No untested cross-package conclusions:** Frame cross-package contrasts strictly as *"a pattern to examine"* unless formally tested with multiplicity correction.



---

## Round 19 Update (`REV-2026-12-05-07`, `D130`–`D133` merged → `d6d3688`)

- **Three Consecutive Zero-Regression Rounds & Three Consecutive `v4.34.1` Lean Compiles:** `D130`–`D133` merged cleanly; `D125`, `D129`, `D133` all compiled `20/20` clean on pinned `v4.34.1`.
- **Four Precision Rules (`19-1`–`19-4`):**
  - `19-1`: Add explicit `shared proof pattern` column in Lean audits; identical proof pattern differing only by index set is a `corollary`, not `genuinely different`.
  - `19-2`: Name arms **above** nominal coverage by `> +0.04` with the word `over-cover` (not just under-covering arms).
  - `19-3`: Put the headline's mean beside its win count whenever the two disagree in sign.
  - `19-4`: If a title names an entity missing from the main assay (e.g. `PSTK` `0/375` in CCLE MS proteomics), state `RNA-only` directly in the H1 title.
