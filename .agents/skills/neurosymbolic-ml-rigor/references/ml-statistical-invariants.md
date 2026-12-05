# ML, Conformal & Statistical Invariants Reference

Exact quantitative checks to embed directly into every Organon Biosymbolicum Python script before exporting `*_facts.md`, `*.json`, and `*_summary.psv`.

---

## 1. Conformal Informativeness & Vacuousness (`13-15`, `13-24`, `D118`–`D120`)

For every regression conformal cell (test targets `y_test`, intervals `[lo, hi]` at nominal `1 - alpha = 0.90`):
```python
no_model_90pct_width = float(np.quantile(y_train, 0.95) - np.quantile(y_train, 0.05))
mapie_mean_width = float(np.mean(hi - lo))
width_to_marginal_ratio = mapie_mean_width / no_model_90pct_width
span_q99_q01 = float(np.quantile(y_train, 0.99) - np.quantile(y_train, 0.01))
width_to_span_ratio = mapie_mean_width / span_q99_q01
near_marginal_uninformative = bool(width_to_marginal_ratio >= 0.90)
```
For every multiclass classification conformal cell (`K` classes):
```python
vacuous_by_construction = bool(q_hat >= 1.0 - 1e-12 or mean_set_size >= n_classes - 1e-12)
```
**Prose rule:** Report median, `[min, max]`, count `>= 0.90`, and count `> 1.00` (for regression), or exact vacuous cell count `v / total` with triggering condition (for classification).

---

## 2. Exact `C! = 6` Cohort-Unit Permutation (`13-16`, `D120`)

When testing `ρ(cohort_n, |shift|)` across `C = 3` cohorts (`N` cells per cohort):
- Permute ONLY the 3 cohort labels (`itertools.permutations(cohort_ns)` -> `6` relabelings).
- Because reversing the 3-element vector flips sign, `6` permutations yield `3` distinct `|ρ|` values, so two-sided exact `p ∈ {2/6, 4/6, 6/6}` and `min_attainable_p = 2/6 = 0.333333`.
- Always store `exact_cohort_perm_attainable_abs_rhos` (length 3), `exact_cohort_perm_p`, `exact_cohort_perm_floor = 2/6`, and `alpha_005_unreachable_at_3_cohorts = True`.

---

## 3. Exact `F2_context_only` Contrast & Complement (`13-14`, `15-2`)

For every `(target, cohort, model)` cell:
```python
delta_r2 = r2_full - r2_context_only
```
Publish in the **same paragraph**:
- `n_full_beats_context` (`delta_r2 > 0`) **AND** its complement `n_context_matches_or_beats_full` (`delta_r2 <= 0`),
- `median_delta_r2`, `[min_delta_r2, max_delta_r2]`,
- The **exact identity and raw `R²` pair of the single worst negative cell** (e.g., `CDH1` on `CPTAC_PAAD_zeroshot_140` under `RidgeCV`: context-only `+0.0235` vs full `−2.4707`, `Δ = −2.4942`).

---

## 4. Exact cBioPortal Paginated Clinical Fetch (`13-24`, `15-3`)

```python
rows = []
page = 0
page_size = 10000
clinical_data_type = "PATIENT"
while True:
    url = (
        f"https://www.cbioportal.org/api/studies/{study_id}/clinical-data"
        f"?clinicalDataType={clinical_data_type}&pageSize={page_size}&pageNumber={page}"
    )
    chunk = fetch_json(url, headers={"User-Agent": "Python-urllib/3.11"})
    if not chunk:
        break
    rows.extend(chunk)
    page += 1
    if len(chunk) < page_size:
        break
```
Always emit in JSON AND prose beside the row count: `study_id`, `clinicalDataType=PATIENT`, `pageSize=10000`, `pages_fetched=page`, `rows_fetched_total=len(rows)`, `truncated=False`.

---

## 5. Length-Coupled Score Guard (`12-4`, `16-1`, `16-2`, `16-6`)

Whenever scoring variable-length lists or model emissions:
- Check BOTH Pearson `r(T, length)` AND Spearman `ρ(T, length)`.
- If capped on one side, compute `cap_threshold_ratio = threshold / max_cap_compliant_T`; if `> 1.0`, flag **`unsatisfiable_by_construction`**.
- Fix length coupling by scoring a **fixed first `K` distinct items** where **0 rows fall short of `K`**, and publish BOTH Pearson AND residual Spearman alongside within-input repeat spread.
