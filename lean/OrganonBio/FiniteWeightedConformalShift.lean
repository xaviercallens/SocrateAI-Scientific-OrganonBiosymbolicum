import Mathlib.Algebra.BigOperators.Field
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.Order.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.Chebyshev
import Mathlib.Analysis.Real.Sqrt
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

/-!
# OrganonBio Reference Module #43 (adapted from D129) — Finite-Sum (`Finset` / `ℝ`) Weighted Conformal CDF Threshold-Attainment, Kish Effective Sample Size, and Weight-Clipping Algebra

Pure abstract finite-sum mathematics over `Finset` and `ℝ` formalizing:
- Group 1 (`G1_Simplex_Scaling`): `(n + 1)`-point test-augmented total weight `wcpTotal`,
  normalized calibration masses `wcpCalMass`, test-point mass `wcpTestMass`, weighted
  empirical CDF `wcpWeightedCDF`, simplex sum identity, `[0, 1]` bounds, positive
  scale invariance, uniform-weight reduction to `1 / (|s| + 1)`, and calibration-mass ceiling.
- Group 2 (`G2_Threshold_Attainment`): Exact finite-sum criterion for when no real threshold `q : ℝ`
  attains `wcpWeightedCDF ≥ 1 - α` (`α < wcpTestMass ↔ (α / (1 - α)) * ∑ w < wTest`),
  constructive converse via `s.sup' hs score` when `wcpTestMass ≤ α`, strict monotonicity
  gap identity in `wTest`, and `(n + 1)`-point augmented CDF/complementary-mass decomposition.
- Group 3 (`G3_Perturbation_Sensitivity`): Test-point weight sensitivity of `wcpWeightedCDF`
  (exact multiplicative scaling ratio, antitonicity, and drop identity), `(n + 1)`-point
  calibration-mass `L1` discrepancy `wcpCalL1Slack`, perturbed-weight CDF slack without
  requiring equal calibration mass sums, and multiplicative weight error propagation `(2 * ε) / (1 - ε)`.
- Group 4 (`G4_Clipping_ESS_Bridge`): Two-sided weight clipping `clipWeight lo hi`,
  bounds/monotonicity/idempotence/`1`-Lipschitz stability, clipped total-weight and test-mass
  upper bounds, exact sufficient clipping cap `hi / lo ≤ (α / (1 - α)) * |s|` securing real
  threshold attainment `∃ q₀ : ℝ, 1 - α ≤ wcpWeightedCDF`, bounded-ratio Kish Effective Sample
  Size sandwich `[(m/M)^2 * |s|, |s|]` (invoking Mathlib's `sq_sum_le_card_mul_sum_sq`),
  clipped ESS corollary, and the exact variance-dispersion (`1 + cvSq`) identity bridged with
  clipped threshold attainment.

SCOPE NOTE (17-1 / 18-4):
These are algebraic facts about a weighted finite sum over `Finset` and `ℝ`, not conformal coverage guarantees.
Every theorem and definition in this file is strictly a finite-sum algebraic statement
over `Finset` and `ℝ`. There is no measure space, Radon-Nikodym derivative, probability
distribution, conformal prediction interval, `±∞` extended real, or exchangeability
assumption in this Lean source. Motivation only: these finite-sum `Finset` / `ℝ` bounds
correspond to the finite-sample weight arithmetic observed empirically in `D123`/`D124`/`D128`.
All 20 public theorems and lemmas and 6 public definitions are abstract mathematics
making no empirical, biological, or clinical claims.
-/

namespace OrganonBio.FiniteWeightedConformalShift

open scoped BigOperators
open scoped Classical

/-! ### Public Definitions (`6` finite-sum operators over `Finset` and `ℝ`) -/

/-- Total `(n + 1)`-point likelihood-ratio weight combining a finite calibration set `s`
    with a test-point weight `wTest`. -/
def wcpTotal {ι : Type*} (s : Finset ι) (w : ι → ℝ) (wTest : ℝ) : ℝ :=
  (∑ i ∈ s, w i) + wTest

/-- Normalized `(n + 1)`-point calibration point mass `p_i = w_i / (∑_{j ∈ s} w_j + wTest)`. -/
noncomputable def wcpCalMass {ι : Type*} (s : Finset ι) (w : ι → ℝ) (wTest : ℝ) (i : ι) : ℝ :=
  w i / wcpTotal s w wTest

/-- Normalized `(n + 1)`-point test point mass `p_{test} = wTest / (∑_{j ∈ s} w_j + wTest)`. -/
noncomputable def wcpTestMass {ι : Type*} (s : Finset ι) (w : ι → ℝ) (wTest : ℝ) : ℝ :=
  wTest / wcpTotal s w wTest

/-- Finite-sum test-augmented weighted empirical CDF over `s` at threshold `q`:
    `∑_{i ∈ s, score i ≤ q} wcpCalMass s w wTest i`. -/
noncomputable def wcpWeightedCDF {ι : Type*}
    (s : Finset ι) (w : ι → ℝ) (wTest : ℝ) (score : ι → ℝ) (q : ℝ) : ℝ :=
  ∑ i ∈ s, if score i ≤ q then wcpCalMass s w wTest i else 0

/-- Two-sided weight-clipping operator clamping `x : ℝ` into `[lo, hi]`. -/
def clipWeight (lo hi x : ℝ) : ℝ :=
  min hi (max lo x)

/-- Finite-sum `L1` discrepancy between normalized `(n + 1)`-point calibration masses
    under estimated weights `(wHat, wHatTest)` and true weights `(wTrue, wTrueTest)`. -/
noncomputable def wcpCalL1Slack {ι : Type*}
    (s : Finset ι) (wHat wTrue : ι → ℝ) (wHatTest wTrueTest : ℝ) : ℝ :=
  ∑ i ∈ s, |wcpCalMass s wHat wHatTest i - wcpCalMass s wTrue wTrueTest i|

/-! ### Group 1: `(n + 1)`-Point Finite-Sum Simplex, Bounds & Invariance -/

/-- **Theorem 1** (short foundational lemma): Calibration masses plus test-point mass
    sum identically to `1` whenever total `(n + 1)`-point weight is positive. -/
theorem finset_wcp_simplex_sum_eq_one {ι : Type*}
    (s : Finset ι) (w : ι → ℝ) (wTest : ℝ)
    (hTot : 0 < wcpTotal s w wTest) :
    (∑ i ∈ s, wcpCalMass s w wTest i) + wcpTestMass s w wTest = 1 := by
  unfold wcpCalMass wcpTestMass
  rw [← Finset.sum_div, ← add_div]
  exact div_self (ne_of_gt hTot)

/-- **Theorem 2** (short foundational lemma): For non-negative weights with positive total,
    every calibration mass and the test-point mass lie in `[0, 1]`, and total calibration
    mass equals `1 - wcpTestMass`. -/
theorem finset_wcp_cal_and_test_mass_bounds {ι : Type*}
    (s : Finset ι) (w : ι → ℝ) (wTest : ℝ)
    (hw : ∀ i ∈ s, 0 ≤ w i) (hwt : 0 ≤ wTest)
    (hTot : 0 < wcpTotal s w wTest) :
    (∀ i ∈ s, 0 ≤ wcpCalMass s w wTest i ∧ wcpCalMass s w wTest i ≤ 1) ∧
      (0 ≤ wcpTestMass s w wTest ∧ wcpTestMass s w wTest ≤ 1) ∧
      (∑ i ∈ s, wcpCalMass s w wTest i = 1 - wcpTestMass s w wTest) := by
  have hsum_nonneg : 0 ≤ ∑ i ∈ s, w i := Finset.sum_nonneg hw
  have hsimp := finset_wcp_simplex_sum_eq_one s w wTest hTot
  refine ⟨?_, ?_, by linarith⟩
  · intro i hi
    unfold wcpCalMass
    have hwi_le_sum : w i ≤ ∑ j ∈ s, w j := by
      have hsub : w i = ∑ j ∈ s, if j = i then w j else 0 := by simp [hi]
      rw [hsub]
      apply Finset.sum_le_sum
      intro j hj
      split_ifs
      · exact le_rfl
      · exact hw j hj
    have hwi_le_tot : w i ≤ wcpTotal s w wTest := by
      unfold wcpTotal
      linarith
    exact ⟨div_nonneg (hw i hi) (le_of_lt hTot), (div_le_one hTot).mpr hwi_le_tot⟩
  · unfold wcpTestMass
    have hwt_le_tot : wTest ≤ wcpTotal s w wTest := by
      unfold wcpTotal
      linarith
    exact ⟨div_nonneg hwt (le_of_lt hTot), (div_le_one hTot).mpr hwt_le_tot⟩

/-- **Theorem 3** (short foundational lemma): Positive scalar rescaling `(w, wTest) ↦ (c * w, c * wTest)`
    (`c > 0`) leaves calibration masses, test mass, and the weighted empirical CDF invariant. -/
theorem finset_wcp_scale_invariance {ι : Type*}
    (s : Finset ι) (w : ι → ℝ) (wTest c : ℝ) (score : ι → ℝ) (q : ℝ)
    (hc : 0 < c) :
    (∀ i, wcpCalMass s (fun j => c * w j) (c * wTest) i = wcpCalMass s w wTest i) ∧
      wcpTestMass s (fun j => c * w j) (c * wTest) = wcpTestMass s w wTest ∧
      wcpWeightedCDF s (fun j => c * w j) (c * wTest) score q =
        wcpWeightedCDF s w wTest score q := by
  have hc_ne : c ≠ 0 := ne_of_gt hc
  have htot : wcpTotal s (fun j => c * w j) (c * wTest) = c * wcpTotal s w wTest := by
    unfold wcpTotal
    rw [← Finset.mul_sum, mul_add]
  have hcal : ∀ i, wcpCalMass s (fun j => c * w j) (c * wTest) i = wcpCalMass s w wTest i := by
    intro i
    unfold wcpCalMass
    rw [htot, mul_div_mul_left _ _ hc_ne]
  refine ⟨hcal, ?_, ?_⟩
  · unfold wcpTestMass
    rw [htot, mul_div_mul_left _ _ hc_ne]
  · unfold wcpWeightedCDF
    apply Finset.sum_congr rfl
    intro i _
    split_ifs
    · exact hcal i
    · rfl

/-- **Theorem 4** (short foundational lemma): Under uniform positive weights `w i = c` and
    `wTest = c` (`c > 0`), the test mass reduces to `1 / (|s| + 1)` and the weighted CDF
    reduces to `|s.filter (score ≤ q)| / (|s| + 1)`. -/
theorem finset_wcp_uniform_weights_reduction {ι : Type*}
    (s : Finset ι) (w : ι → ℝ) (wTest c : ℝ) (score : ι → ℝ) (q : ℝ)
    (hc : 0 < c) (hw : ∀ i ∈ s, w i = c) (hwt : wTest = c) :
    wcpTestMass s w wTest = 1 / ((s.card : ℝ) + 1) ∧
      wcpWeightedCDF s w wTest score q =
        ((s.filter (fun i => score i ≤ q)).card : ℝ) / ((s.card : ℝ) + 1) := by
  have hc_ne : c ≠ 0 := ne_of_gt hc
  have htot : wcpTotal s w wTest = c * ((s.card : ℝ) + 1) := by
    unfold wcpTotal
    have hsum : ∑ i ∈ s, w i = (s.card : ℝ) * c := by
      rw [Finset.sum_congr rfl (fun i hi => hw i hi), Finset.sum_const, nsmul_eq_mul]
    rw [hsum, hwt]
    ring
  constructor
  · unfold wcpTestMass
    rw [htot, hwt]
    field_simp [hc_ne]
  · unfold wcpWeightedCDF wcpCalMass
    rw [← Finset.sum_filter]
    have hcongr : ∑ i ∈ s.filter (fun i => score i ≤ q), w i / wcpTotal s w wTest =
        ∑ _i ∈ s.filter (fun i => score i ≤ q), 1 / ((s.card : ℝ) + 1) := by
      apply Finset.sum_congr rfl
      intro i hi
      rw [hw i (Finset.mem_filter.mp hi).1, htot]
      have hcard_ne : c * ((s.card : ℝ) + 1) ≠ 0 := by
        have hpos : (0 : ℝ) < (s.card : ℝ) + 1 := by positivity
        exact mul_ne_zero hc_ne (ne_of_gt hpos)
      field_simp [hc_ne]
    rw [hcongr, Finset.sum_const, nsmul_eq_mul]
    ring

/-- **Theorem 5** (short foundational lemma): For any finite threshold `q`, the finite-sum
    weighted CDF is bounded in `[0, 1 - wcpTestMass]`. -/
theorem finset_wcp_cdf_le_one_sub_test_mass {ι : Type*}
    (s : Finset ι) (w : ι → ℝ) (wTest : ℝ) (score : ι → ℝ) (q : ℝ)
    (hw : ∀ i ∈ s, 0 ≤ w i) (hwt : 0 ≤ wTest)
    (hTot : 0 < wcpTotal s w wTest) :
    0 ≤ wcpWeightedCDF s w wTest score q ∧
      wcpWeightedCDF s w wTest score q ≤ 1 - wcpTestMass s w wTest := by
  have hb := finset_wcp_cal_and_test_mass_bounds s w wTest hw hwt hTot
  unfold wcpWeightedCDF
  constructor
  · apply Finset.sum_nonneg
    intro i hi
    split_ifs
    · exact (hb.1 i hi).1
    · exact le_rfl
  · rw [← hb.2.2]
    apply Finset.sum_le_sum
    intro i hi
    split_ifs
    · exact le_rfl
    · exact (hb.1 i hi).1

/-! ### Group 2: Exact Finite-Sum CDF Threshold-Attainment Criterion -/

/-- **Theorem 6** (substantive_independent): Exact finite-sum criterion for when no real
    threshold `q : ℝ` attains `wcpWeightedCDF s w wTest score q ≥ 1 - α`. Establishes the
    exact algebraic equivalence `α < wcpTestMass s w wTest ↔ (α / (1 - α)) * (∑ i ∈ s, w i) < wTest`,
    and shows that whenever `α < wcpTestMass`, every `q : ℝ` satisfies `wcpWeightedCDF < 1 - α`.
    Scope (`17-1`): this is purely a `Finset`-sum inequality over `ℝ`; no conformal prediction
    interval or extended-real `±∞` object is defined in Lean. -/
theorem finset_wcp_cdf_threshold_unattainable_iff {ι : Type*}
    (s : Finset ι) (w : ι → ℝ) (wTest α : ℝ) (score : ι → ℝ)
    (hw : ∀ i ∈ s, 0 ≤ w i) (hwt : 0 ≤ wTest)
    (hTot : 0 < wcpTotal s w wTest)
    (hα1 : α < 1) :
    (α < wcpTestMass s w wTest ↔ (α / (1 - α)) * (∑ i ∈ s, w i) < wTest) ∧
      (α < wcpTestMass s w wTest → ∀ q : ℝ, wcpWeightedCDF s w wTest score q < 1 - α) := by
  have h1mα : 0 < 1 - α := by linarith
  constructor
  · unfold wcpTestMass
    rw [lt_div_iff₀ hTot]
    unfold wcpTotal
    constructor
    · intro h
      have hstep : α * (∑ i ∈ s, w i) < (1 - α) * wTest := by linarith
      have hdiv := (div_lt_iff₀ h1mα).mpr (by linarith : α * (∑ i ∈ s, w i) < wTest * (1 - α))
      calc (α / (1 - α)) * (∑ i ∈ s, w i)
          = (α * (∑ i ∈ s, w i)) / (1 - α) := by ring
        _ < wTest := hdiv
    · intro h
      have hmul : (α * (∑ i ∈ s, w i)) / (1 - α) < wTest := by
        calc (α * (∑ i ∈ s, w i)) / (1 - α)
            = (α / (1 - α)) * (∑ i ∈ s, w i) := by ring
          _ < wTest := h
      have hstep := (div_lt_iff₀ h1mα).mp hmul
      linarith
  · intro hgt q
    have hcdf := (finset_wcp_cdf_le_one_sub_test_mass s w wTest score q hw hwt hTot).2
    linarith

/-- **Theorem 7** (short_lemma_or_corollary): Constructive finite-sum converse of threshold
    unattainability: whenever `wcpTestMass ≤ α` on a nonempty finite set `s`, the explicit
    real threshold `q₀ = s.sup' hs score` attains `1 - α ≤ wcpWeightedCDF s w wTest score q₀`. -/
theorem finset_wcp_finite_threshold_attained_of_test_mass_le_alpha {ι : Type*}
    (s : Finset ι) (hs : s.Nonempty) (w : ι → ℝ) (wTest α : ℝ) (score : ι → ℝ)
    (hw : ∀ i ∈ s, 0 ≤ w i) (hwt : 0 ≤ wTest)
    (hTot : 0 < wcpTotal s w wTest)
    (hle : wcpTestMass s w wTest ≤ α) :
    ∃ q₀ : ℝ, 1 - α ≤ wcpWeightedCDF s w wTest score q₀ := by
  refine ⟨s.sup' hs score, ?_⟩
  have hcdf_eq : wcpWeightedCDF s w wTest score (s.sup' hs score) =
      ∑ i ∈ s, wcpCalMass s w wTest i := by
    unfold wcpWeightedCDF
    apply Finset.sum_congr rfl
    intro i hi
    have hle_sup : score i ≤ s.sup' hs score := Finset.le_sup' score hi
    simp [hle_sup]
  have hb := (finset_wcp_cal_and_test_mass_bounds s w wTest hw hwt hTot).2.2
  rw [hcdf_eq, hb]
  linarith

/-- **Theorem 8** (substantive_independent): Exact gap identity and strict monotonicity of
    test-point mass `wcpTestMass` in `wTest` when calibration weight `∑ i ∈ s, w i > 0`. -/
theorem finset_wcp_test_mass_strict_mono_in_wTest {ι : Type*}
    (s : Finset ι) (w : ι → ℝ) {w₁ w₂ : ℝ}
    (hS : 0 < ∑ i ∈ s, w i) (hw1 : 0 ≤ w₁) (hlt : w₁ < w₂) :
    wcpTestMass s w w₂ - wcpTestMass s w w₁ =
      (w₂ - w₁) * (∑ i ∈ s, w i) / (wcpTotal s w w₁ * wcpTotal s w w₂) ∧
      wcpTestMass s w w₁ < wcpTestMass s w w₂ := by
  have hT1 : 0 < wcpTotal s w w₁ := by unfold wcpTotal; linarith
  have hT2 : 0 < wcpTotal s w w₂ := by unfold wcpTotal; linarith
  have hT1_ne : wcpTotal s w w₁ ≠ 0 := ne_of_gt hT1
  have hT2_ne : wcpTotal s w w₂ ≠ 0 := ne_of_gt hT2
  have hgap : wcpTestMass s w w₂ - wcpTestMass s w w₁ =
      (w₂ - w₁) * (∑ i ∈ s, w i) / (wcpTotal s w w₁ * wcpTotal s w w₂) := by
    unfold wcpTestMass
    rw [div_sub_div _ _ hT2_ne hT1_ne]
    unfold wcpTotal
    ring
  have hpos : 0 < (w₂ - w₁) * (∑ i ∈ s, w i) / (wcpTotal s w w₁ * wcpTotal s w w₂) :=
    div_pos (mul_pos (by linarith) hS) (mul_pos hT1 hT2)
  exact ⟨hgap, by linarith⟩

/-- **Theorem 9** (substantive_independent): Finite-sum `(n + 1)`-point augmented CDF and
    complementary-mass decomposition: if `1 - α ≤ wcpWeightedCDF s w wTest score q`,
    then (a) adding the test-point indicator keeps the augmented sum `≥ 1 - α`,
    (b) when `scoreTest ≤ q` it is `≥ 1 - α + wcpTestMass`, and (c) the complementary
    mass `(∑_{score i > q} wcpCalMass) + wcpTestMass` is `≤ α`. -/
theorem finset_wcp_augmented_cdf_lower_bound {ι : Type*}
    (s : Finset ι) (w : ι → ℝ) (wTest α : ℝ) (score : ι → ℝ) (scoreTest q : ℝ)
    (hw : ∀ i ∈ s, 0 ≤ w i) (hwt : 0 ≤ wTest)
    (hTot : 0 < wcpTotal s w wTest)
    (hcal : 1 - α ≤ wcpWeightedCDF s w wTest score q) :
    1 - α ≤ wcpWeightedCDF s w wTest score q + (if scoreTest ≤ q then wcpTestMass s w wTest else 0) ∧
      (scoreTest ≤ q → 1 - α + wcpTestMass s w wTest ≤
        wcpWeightedCDF s w wTest score q + (if scoreTest ≤ q then wcpTestMass s w wTest else 0)) ∧
      (∑ i ∈ s, if ¬ score i ≤ q then wcpCalMass s w wTest i else 0) + wcpTestMass s w wTest ≤ α := by
  have hb := finset_wcp_cal_and_test_mass_bounds s w wTest hw hwt hTot
  have htm_nonneg : 0 ≤ wcpTestMass s w wTest := hb.2.1.1
  have hsplit :
      wcpWeightedCDF s w wTest score q +
        (∑ i ∈ s, if ¬ score i ≤ q then wcpCalMass s w wTest i else 0) =
          ∑ i ∈ s, wcpCalMass s w wTest i := by
    unfold wcpWeightedCDF
    rw [← Finset.sum_add_distrib]
    apply Finset.sum_congr rfl
    intro i _
    split_ifs <;> linarith
  have hsimp := finset_wcp_simplex_sum_eq_one s w wTest hTot
  refine ⟨?_, ?_, ?_⟩
  · split_ifs
    · linarith
    · linarith
  · intro hst
    simp only [hst, ite_true]
    linarith
  · linarith

/-! ### Group 3: Test-Weight Sensitivity, Calibration-Mass `L1` Slack & Ratio Perturbation -/

/-- **Theorem 10** (substantive_independent): Exact test-point weight sensitivity of `wcpWeightedCDF`:
    holding calibration weights `w` fixed while varying `wTest` from `w₁` to `w₂` (`0 ≤ w₁ ≤ w₂`),
    establishes:
    (a) exact multiplicative scaling `wcpWeightedCDF s w w₂ score q = (wcpTotal s w w₁ / wcpTotal s w w₂) * wcpWeightedCDF s w w₁ score q`,
    (b) exact drop identity `wcpWeightedCDF s w w₁ score q - wcpWeightedCDF s w w₂ score q = ((w₂ - w₁) / wcpTotal s w w₂) * wcpWeightedCDF s w w₁ score q`, and
    (c) antitonicity `wcpWeightedCDF s w w₂ score q ≤ wcpWeightedCDF s w w₁ score q`. -/
theorem finset_wcp_cdf_test_weight_sensitivity {ι : Type*}
    (s : Finset ι) (w : ι → ℝ) {w₁ w₂ : ℝ} (score : ι → ℝ) (q : ℝ)
    (hw : ∀ i ∈ s, 0 ≤ w i) (hw1 : 0 ≤ w₁) (hle : w₁ ≤ w₂)
    (hT1 : 0 < wcpTotal s w w₁) :
    wcpWeightedCDF s w w₂ score q =
        (wcpTotal s w w₁ / wcpTotal s w w₂) * wcpWeightedCDF s w w₁ score q ∧
      wcpWeightedCDF s w w₁ score q - wcpWeightedCDF s w w₂ score q =
        ((w₂ - w₁) / wcpTotal s w w₂) * wcpWeightedCDF s w w₁ score q ∧
      wcpWeightedCDF s w w₂ score q ≤ wcpWeightedCDF s w w₁ score q := by
  have hT2 : 0 < wcpTotal s w w₂ := by unfold wcpTotal at *; linarith
  have hT1_ne : wcpTotal s w w₁ ≠ 0 := ne_of_gt hT1
  have hT2_ne : wcpTotal s w w₂ ≠ 0 := ne_of_gt hT2
  have hscale : wcpWeightedCDF s w w₂ score q =
      (wcpTotal s w w₁ / wcpTotal s w w₂) * wcpWeightedCDF s w w₁ score q := by
    unfold wcpWeightedCDF wcpCalMass
    rw [Finset.mul_sum]
    apply Finset.sum_congr rfl
    intro i _
    split_ifs
    · field_simp [hT1_ne, hT2_ne]
    · ring
  have hdrop : wcpWeightedCDF s w w₁ score q - wcpWeightedCDF s w w₂ score q =
      ((w₂ - w₁) / wcpTotal s w w₂) * wcpWeightedCDF s w w₁ score q := by
    rw [hscale]
    have hdiff_tot : wcpTotal s w w₂ - wcpTotal s w w₁ = w₂ - w₁ := by
      unfold wcpTotal
      ring
    have hcoeff : 1 - wcpTotal s w w₁ / wcpTotal s w w₂ = (w₂ - w₁) / wcpTotal s w w₂ := by
      rw [← hdiff_tot]
      field_simp [hT2_ne]
    calc wcpWeightedCDF s w w₁ score q - (wcpTotal s w w₁ / wcpTotal s w w₂) * wcpWeightedCDF s w w₁ score q
        = (1 - wcpTotal s w w₁ / wcpTotal s w w₂) * wcpWeightedCDF s w w₁ score q := by ring
      _ = ((w₂ - w₁) / wcpTotal s w w₂) * wcpWeightedCDF s w w₁ score q := by rw [hcoeff]
  have hcdf1_nonneg : 0 ≤ wcpWeightedCDF s w w₁ score q :=
    (finset_wcp_cdf_le_one_sub_test_mass s w w₁ score q hw hw1 hT1).1
  have hdrop_nonneg : 0 ≤ ((w₂ - w₁) / wcpTotal s w w₂) * wcpWeightedCDF s w w₁ score q :=
    mul_nonneg (div_nonneg (by linarith) (le_of_lt hT2)) hcdf1_nonneg
  exact ⟨hscale, hdrop, by linarith⟩

/-- **Theorem 11** (substantive_independent): Perturbed-weight finite-sum CDF slack
    (without requiring equal calibration mass sums): if a real threshold `q` achieves
    `1 - α ≤ wcpWeightedCDF s wHat wHatTest score q` under perturbed weights `(wHat, wHatTest)`,
    then under reference weights `(wTrue, wTrueTest)` the weighted CDF satisfies
    `|wcpWeightedCDF_hat - wcpWeightedCDF_true| ≤ wcpCalL1Slack` and
    `1 - α - wcpCalL1Slack s wHat wTrue wHatTest wTrueTest ≤ wcpWeightedCDF s wTrue wTrueTest score q`. -/
theorem finset_wcp_perturbed_weight_cdf_slack {ι : Type*}
    (s : Finset ι) (wHat wTrue : ι → ℝ) (wHatTest wTrueTest α : ℝ)
    (score : ι → ℝ) (q : ℝ)
    (hcal : 1 - α ≤ wcpWeightedCDF s wHat wHatTest score q) :
    |wcpWeightedCDF s wHat wHatTest score q - wcpWeightedCDF s wTrue wTrueTest score q| ≤
        wcpCalL1Slack s wHat wTrue wHatTest wTrueTest ∧
      1 - α - wcpCalL1Slack s wHat wTrue wHatTest wTrueTest ≤
        wcpWeightedCDF s wTrue wTrueTest score q := by
  have hdiff :
      wcpWeightedCDF s wHat wHatTest score q - wcpWeightedCDF s wTrue wTrueTest score q =
        ∑ i ∈ s, if score i ≤ q then
          wcpCalMass s wHat wHatTest i - wcpCalMass s wTrue wTrueTest i else 0 := by
    unfold wcpWeightedCDF
    rw [← Finset.sum_sub_distrib]
    apply Finset.sum_congr rfl
    intro i _
    split_ifs <;> ring
  have habs :
      |wcpWeightedCDF s wHat wHatTest score q - wcpWeightedCDF s wTrue wTrueTest score q| ≤
        wcpCalL1Slack s wHat wTrue wHatTest wTrueTest := by
    rw [hdiff]
    calc |∑ i ∈ s, if score i ≤ q then
            wcpCalMass s wHat wHatTest i - wcpCalMass s wTrue wTrueTest i else 0|
        ≤ ∑ i ∈ s, |if score i ≤ q then
            wcpCalMass s wHat wHatTest i - wcpCalMass s wTrue wTrueTest i else 0| :=
          Finset.abs_sum_le_sum_abs _ _
      _ ≤ ∑ i ∈ s, |wcpCalMass s wHat wHatTest i - wcpCalMass s wTrue wTrueTest i| := by
          apply Finset.sum_le_sum
          intro i _
          split_ifs
          · exact le_rfl
          · rw [abs_zero]; exact abs_nonneg _
      _ = wcpCalL1Slack s wHat wTrue wHatTest wTrueTest := rfl
  have hsub := (abs_le.mp habs).2
  exact ⟨habs, by linarith⟩

/-- **Theorem 12** (substantive_independent): Multiplicative weight perturbation propagates
    to an explicit `L1` bound on normalized calibration masses: if `(1 - ε) * wTrue ≤ wHat ≤ (1 + ε) * wTrue`
    on `s` and for `wTest` with `0 ≤ ε < 1`, then `wcpCalL1Slack` is at most `(2 * ε) / (1 - ε)`. -/
theorem finset_wcp_multiplicative_weight_l1_bound {ι : Type*}
    (s : Finset ι) (wHat wTrue : ι → ℝ) (wHatTest wTrueTest ε : ℝ)
    (hw : ∀ i ∈ s, 0 ≤ wTrue i) (hwt : 0 ≤ wTrueTest)
    (hTotTrue : 0 < wcpTotal s wTrue wTrueTest)
    (hε0 : 0 ≤ ε) (hε1 : ε < 1)
    (hlo : ∀ i ∈ s, (1 - ε) * wTrue i ≤ wHat i)
    (hhi : ∀ i ∈ s, wHat i ≤ (1 + ε) * wTrue i)
    (htlo : (1 - ε) * wTrueTest ≤ wHatTest)
    (hthi : wHatTest ≤ (1 + ε) * wTrueTest) :
    wcpCalL1Slack s wHat wTrue wHatTest wTrueTest ≤
      (2 * ε) / (1 - ε) := by
  set T := wcpTotal s wTrue wTrueTest
  set Th := wcpTotal s wHat wHatTest
  have h1mε : 0 < 1 - ε := by linarith
  have hTh_lo : (1 - ε) * T ≤ Th := by
    have hsum_lo : (1 - ε) * ∑ i ∈ s, wTrue i ≤ ∑ i ∈ s, wHat i := by
      rw [Finset.mul_sum]
      exact Finset.sum_le_sum hlo
    dsimp only [T, Th]
    unfold wcpTotal
    linarith
  have hTh_hi : Th ≤ (1 + ε) * T := by
    have hsum_hi : ∑ i ∈ s, wHat i ≤ (1 + ε) * ∑ i ∈ s, wTrue i := by
      rw [Finset.mul_sum]
      exact Finset.sum_le_sum hhi
    dsimp only [T, Th]
    unfold wcpTotal
    linarith
  have hTh_pos : 0 < Th := lt_of_lt_of_le (mul_pos h1mε hTotTrue) hTh_lo
  have hpt : ∀ i ∈ s,
      |wcpCalMass s wHat wHatTest i - wcpCalMass s wTrue wTrueTest i| ≤
        ((2 * ε) / (1 - ε)) * (wTrue i / T) := by
    intro i hi
    have hwi : 0 ≤ wTrue i := hw i hi
    have hT_ne : T ≠ 0 := ne_of_gt hTotTrue
    have hTh_ne : Th ≠ 0 := ne_of_gt hTh_pos
    have hnum_abs : |wHat i * T - wTrue i * Th| ≤ (2 * ε) * (wTrue i * T) := by
      apply abs_le.mpr
      constructor
      · have h1 : (1 - ε) * wTrue i * T ≤ wHat i * T :=
          mul_le_mul_of_nonneg_right (hlo i hi) (le_of_lt hTotTrue)
        have h2 : wTrue i * Th ≤ wTrue i * ((1 + ε) * T) :=
          mul_le_mul_of_nonneg_left hTh_hi hwi
        linarith
      · have h1 : wHat i * T ≤ (1 + ε) * wTrue i * T :=
          mul_le_mul_of_nonneg_right (hhi i hi) (le_of_lt hTotTrue)
        have h2 : wTrue i * ((1 - ε) * T) ≤ wTrue i * Th :=
          mul_le_mul_of_nonneg_left hTh_lo hwi
        linarith
    have hsub_eq : wcpCalMass s wHat wHatTest i - wcpCalMass s wTrue wTrueTest i =
        (wHat i * T - wTrue i * Th) / (Th * T) := by
      unfold wcpCalMass
      change wHat i / Th - wTrue i / T = (wHat i * T - wTrue i * Th) / (Th * T)
      rw [div_sub_div _ _ hTh_ne hT_ne]
      ring
    rw [hsub_eq, abs_div, abs_of_pos (mul_pos hTh_pos hTotTrue)]
    have hden_ge : (1 - ε) * (T * T) ≤ Th * T := by
      calc (1 - ε) * (T * T) = ((1 - ε) * T) * T := by ring
        _ ≤ Th * T := mul_le_mul_of_nonneg_right hTh_lo (le_of_lt hTotTrue)
    calc |wHat i * T - wTrue i * Th| / (Th * T)
        ≤ ((2 * ε) * (wTrue i * T)) / (Th * T) :=
          div_le_div_of_nonneg_right hnum_abs (le_of_lt (mul_pos hTh_pos hTotTrue))
      _ ≤ ((2 * ε) * (wTrue i * T)) / ((1 - ε) * (T * T)) :=
          div_le_div_of_nonneg_left (mul_nonneg (by linarith) (mul_nonneg hwi (le_of_lt hTotTrue)))
            (mul_pos h1mε (mul_pos hTotTrue hTotTrue)) hden_ge
      _ = ((2 * ε) / (1 - ε)) * (wTrue i / T) := by
          have h1mε_ne : 1 - ε ≠ 0 := ne_of_gt h1mε
          field_simp [hT_ne, h1mε_ne]
  have hsum_le : ∑ i ∈ s, wTrue i / T ≤ 1 := by
    rw [← Finset.sum_div]
    have hle_T : ∑ i ∈ s, wTrue i ≤ T := by unfold T wcpTotal; linarith
    exact (div_le_one hTotTrue).mpr hle_T
  unfold wcpCalL1Slack
  calc ∑ i ∈ s, |wcpCalMass s wHat wHatTest i - wcpCalMass s wTrue wTrueTest i|
      ≤ ∑ i ∈ s, ((2 * ε) / (1 - ε)) * (wTrue i / T) := Finset.sum_le_sum hpt
    _ = ((2 * ε) / (1 - ε)) * ∑ i ∈ s, wTrue i / T := by rw [← Finset.mul_sum]
    _ ≤ ((2 * ε) / (1 - ε)) * 1 :=
        mul_le_mul_of_nonneg_left hsum_le (div_nonneg (by linarith) (le_of_lt h1mε))
    _ = (2 * ε) / (1 - ε) := mul_one _

/-! ### Group 4: Two-Sided Weight Clipping, Bounded-Ratio ESS & Infinite-Interval Elimination -/

/-- **Theorem 13** (short foundational lemma): For `lo ≤ hi`, `clipWeight lo hi x`
    always lies inside `[lo, hi]`. -/
theorem finset_clipWeight_bounds {lo hi : ℝ} (hle : lo ≤ hi) (x : ℝ) :
    lo ≤ clipWeight lo hi x ∧ clipWeight lo hi x ≤ hi := by
  unfold clipWeight
  exact ⟨le_min hle (le_max_left lo x), min_le_left hi _⟩

/-- **Theorem 14** (short foundational lemma): For `lo ≤ hi`, `clipWeight lo hi` is
    monotone, idempotent, and `1`-Lipschitz on `ℝ`. -/
theorem finset_clipWeight_mono_idempotent_lipschitz {lo hi : ℝ} (hle : lo ≤ hi) (x y : ℝ) :
    (x ≤ y → clipWeight lo hi x ≤ clipWeight lo hi y) ∧
      clipWeight lo hi (clipWeight lo hi x) = clipWeight lo hi x ∧
      |clipWeight lo hi x - clipWeight lo hi y| ≤ |x - y| := by
  have hb := finset_clipWeight_bounds hle x
  refine ⟨?_, ?_, ?_⟩
  · intro hxy
    unfold clipWeight
    exact min_le_min_left hi (max_le_max_left lo hxy)
  · change min hi (max lo (clipWeight lo hi x)) = clipWeight lo hi x
    rw [max_eq_right hb.1, min_eq_right hb.2]
  · unfold clipWeight
    have h1 : ∀ a b : ℝ, min hi (max lo a) - min hi (max lo b) ≤ |a - b| := by
      intro a b
      by_cases h1a : a ≤ lo
      · have hmax : max lo a = lo := max_eq_left h1a
        rw [hmax, min_eq_right hle]
        have hlo_le : lo ≤ min hi (max lo b) := (finset_clipWeight_bounds hle b).1
        linarith [abs_nonneg (a - b)]
      · by_cases h2a : hi ≤ a
        · have hmax : max lo a = a := max_eq_right (le_trans hle h2a)
          rw [hmax, min_eq_left h2a]
          by_cases h2b : hi ≤ b
          · rw [max_eq_right (le_trans hle h2b), min_eq_left h2b]
            linarith [abs_nonneg (a - b)]
          · have hminb : b ≤ min hi (max lo b) := le_min (le_of_not_ge h2b) (le_max_right lo b)
            have hab : a - b ≤ |a - b| := le_abs_self (a - b)
            linarith
        · have hcl_a : min hi (max lo a) = a := by
            rw [max_eq_right (le_of_not_ge h1a), min_eq_right (le_of_not_ge h2a)]
          rw [hcl_a]
          by_cases h2b : hi ≤ b
          · rw [max_eq_right (le_trans hle h2b), min_eq_left h2b]
            linarith [abs_nonneg (a - b)]
          · have hminb : b ≤ min hi (max lo b) := le_min (le_of_not_ge h2b) (le_max_right lo b)
            have hab : a - b ≤ |a - b| := le_abs_self (a - b)
            linarith
    exact abs_le.mpr ⟨by have := h1 y x; rw [abs_sub_comm] at this; linarith, h1 x y⟩

/-- **Theorem 15** (short foundational lemma): Two-sided clipping into `[lo, hi]`
    sandwiches the `(n + 1)`-point total weight strictly in `[(|s| + 1) * lo, (|s| + 1) * hi]`. -/
theorem finset_clipWeight_total_bounds {ι : Type*}
    (s : Finset ι) (w : ι → ℝ) (wTest lo hi : ℝ) (hle : lo ≤ hi) :
    ((s.card : ℝ) + 1) * lo ≤
      wcpTotal s (fun i => clipWeight lo hi (w i)) (clipWeight lo hi wTest) ∧
    wcpTotal s (fun i => clipWeight lo hi (w i)) (clipWeight lo hi wTest) ≤
      ((s.card : ℝ) + 1) * hi := by
  unfold wcpTotal
  have hsum_lo : (s.card : ℝ) * lo ≤ ∑ i ∈ s, clipWeight lo hi (w i) := by
    calc (s.card : ℝ) * lo = ∑ _i ∈ s, lo := by rw [Finset.sum_const, nsmul_eq_mul]
      _ ≤ ∑ i ∈ s, clipWeight lo hi (w i) :=
          Finset.sum_le_sum (fun i _ => (finset_clipWeight_bounds hle (w i)).1)
  have hsum_hi : ∑ i ∈ s, clipWeight lo hi (w i) ≤ (s.card : ℝ) * hi := by
    calc ∑ i ∈ s, clipWeight lo hi (w i)
        ≤ ∑ _i ∈ s, hi := Finset.sum_le_sum (fun i _ => (finset_clipWeight_bounds hle (w i)).2)
      _ = (s.card : ℝ) * hi := by rw [Finset.sum_const, nsmul_eq_mul]
  have hwt_b := finset_clipWeight_bounds hle wTest
  constructor <;> linarith

/-- **Theorem 16** (short foundational lemma): Under `[lo, hi]` clipping (`0 < lo ≤ hi`),
    the normalized test-point mass is universally bounded above by `hi / (|s| * lo + hi)`. -/
theorem finset_clipped_test_mass_upper_bound {ι : Type*}
    (s : Finset ι) (w : ι → ℝ) (wTest lo hi : ℝ)
    (hlo : 0 < lo) (hle : lo ≤ hi) :
    wcpTestMass s (fun i => clipWeight lo hi (w i)) (clipWeight lo hi wTest) ≤
      hi / ((s.card : ℝ) * lo + hi) := by
  set wc := fun i => clipWeight lo hi (w i)
  set wt := clipWeight lo hi wTest
  have hS_lo : (s.card : ℝ) * lo ≤ ∑ i ∈ s, wc i := by
    calc (s.card : ℝ) * lo = ∑ _i ∈ s, lo := by rw [Finset.sum_const, nsmul_eq_mul]
      _ ≤ ∑ i ∈ s, wc i := Finset.sum_le_sum (fun i _ => (finset_clipWeight_bounds hle (w i)).1)
  have hwt_b := finset_clipWeight_bounds hle wTest
  have hS_nonneg : 0 ≤ ∑ i ∈ s, wc i := le_trans (mul_nonneg (Nat.cast_nonneg _) (le_of_lt hlo)) hS_lo
  have hT_pos : 0 < wcpTotal s wc wt := by unfold wcpTotal; linarith
  have hden_pos : 0 < (s.card : ℝ) * lo + hi := by
    have : 0 ≤ (s.card : ℝ) * lo := mul_nonneg (Nat.cast_nonneg _) (le_of_lt hlo)
    linarith
  unfold wcpTestMass
  rw [div_le_div_iff₀ hT_pos hden_pos]
  unfold wcpTotal
  have h1 : wt * ((s.card : ℝ) * lo) ≤ hi * ∑ i ∈ s, wc i := by
    calc wt * ((s.card : ℝ) * lo)
        ≤ hi * ((s.card : ℝ) * lo) :=
          mul_le_mul_of_nonneg_right hwt_b.2 (mul_nonneg (Nat.cast_nonneg _) (le_of_lt hlo))
      _ ≤ hi * ∑ i ∈ s, wc i := mul_le_mul_of_nonneg_left hS_lo (by linarith)
  nlinarith

/-- **Theorem 17** (substantive_independent): Sufficient clipping-cap criterion securing
    real CDF threshold attainment: for `0 < lo ≤ hi`, `0 < α < 1`, and `s.Nonempty`, if
    `hi / lo ≤ (α / (1 - α)) * |s|`, then for EVERY raw weight profile `(w, wTest)` the
    clipped test-point mass satisfies `wcpTestMass ≤ α` AND there exists a real threshold
    `q₀ : ℝ` attaining `1 - α ≤ wcpWeightedCDF s (clipWeight lo hi ∘ w) (clipWeight lo hi wTest) score q₀`.
    Scope (`17-1`): this is purely a `Finset`-sum real-threshold existence theorem over `ℝ`;
    no conformal prediction interval or measure-theoretic density is defined in Lean. -/
theorem finset_clipped_wcp_attains_finite_cdf_threshold {ι : Type*}
    (s : Finset ι) (hs : s.Nonempty) (w : ι → ℝ) (wTest lo hi α : ℝ) (score : ι → ℝ)
    (hlo : 0 < lo) (hle : lo ≤ hi) (hα1 : α < 1)
    (hcap : hi / lo ≤ (α / (1 - α)) * (s.card : ℝ)) :
    wcpTestMass s (fun i => clipWeight lo hi (w i)) (clipWeight lo hi wTest) ≤ α ∧
      ∃ q₀ : ℝ, 1 - α ≤
        wcpWeightedCDF s (fun i => clipWeight lo hi (w i)) (clipWeight lo hi wTest) score q₀ := by
  have h1mα : 0 < 1 - α := by linarith
  have hden_pos : 0 < (s.card : ℝ) * lo + hi := by
    have : 0 < (s.card : ℝ) * lo := mul_pos (by exact_mod_cast hs.card_pos) hlo
    linarith
  have hhi_le : (1 - α) * hi ≤ α * ((s.card : ℝ) * lo) := by
    have hmul : hi ≤ ((α / (1 - α)) * (s.card : ℝ)) * lo := (div_le_iff₀ hlo).mp hcap
    have h2 : (1 - α) * hi ≤ (1 - α) * (((α / (1 - α)) * (s.card : ℝ)) * lo) :=
      mul_le_mul_of_nonneg_left hmul (le_of_lt h1mα)
    have hsimp : (1 - α) * (((α / (1 - α)) * (s.card : ℝ)) * lo) = α * ((s.card : ℝ) * lo) := by
      have hne : 1 - α ≠ 0 := ne_of_gt h1mα
      field_simp [hne]
    linarith
  have hfrac_le : hi / ((s.card : ℝ) * lo + hi) ≤ α := by
    rw [div_le_iff₀ hden_pos]
    linarith
  have htm_le : wcpTestMass s (fun i => clipWeight lo hi (w i)) (clipWeight lo hi wTest) ≤ α :=
    le_trans (finset_clipped_test_mass_upper_bound s w wTest lo hi hlo hle) hfrac_le
  have hwc_nonneg : ∀ i ∈ s, 0 ≤ clipWeight lo hi (w i) :=
    fun i _ => le_trans (le_of_lt hlo) (finset_clipWeight_bounds hle (w i)).1
  have hwt_nonneg : 0 ≤ clipWeight lo hi wTest :=
    le_trans (le_of_lt hlo) (finset_clipWeight_bounds hle wTest).1
  have hTot_pos : 0 < wcpTotal s (fun i => clipWeight lo hi (w i)) (clipWeight lo hi wTest) := by
    have hlo_tot := (finset_clipWeight_total_bounds s w wTest lo hi hle).1
    have hcard_pos : (0 : ℝ) < (s.card : ℝ) + 1 := by
      have : (0 : ℝ) < (s.card : ℝ) := by exact_mod_cast hs.card_pos
      linarith
    linarith [mul_pos hcard_pos hlo]
  exact ⟨htm_le, finset_wcp_finite_threshold_attained_of_test_mass_le_alpha
    s hs (fun i => clipWeight lo hi (w i)) (clipWeight lo hi wTest) α score
    hwc_nonneg hwt_nonneg hTot_pos htm_le⟩

/-- **Theorem 18** (substantive_independent): Bounded-ratio Kish Effective Sample Size sandwich over
    `Finset`: if `0 < m ≤ w i ≤ M` on nonempty `s`, then
    `(m / M)^2 * |s| ≤ (∑ i ∈ s, w i)^2 / (∑ i ∈ s, (w i)^2) ≤ |s|`.
    Upper bound invokes Mathlib's `sq_sum_le_card_mul_sum_sq` (`Mathlib.Algebra.Order.Chebyshev`);
    note `(∑ w)^2 / ∑ w^2` matches Module #37's `effDim` while this theorem establishes the
    new bounded-ratio lower bound `(m / M)^2 * |s|`. -/
theorem finset_bounded_weights_ess_sandwich {ι : Type*}
    (s : Finset ι) (hs : s.Nonempty) (w : ι → ℝ) (m M : ℝ)
    (hm : 0 < m) (hM : m ≤ M)
    (hlo : ∀ i ∈ s, m ≤ w i) (hhi : ∀ i ∈ s, w i ≤ M) :
    (m / M) ^ 2 * (s.card : ℝ) ≤ (∑ i ∈ s, w i) ^ 2 / (∑ i ∈ s, (w i) ^ 2) ∧
      (∑ i ∈ s, w i) ^ 2 / (∑ i ∈ s, (w i) ^ 2) ≤ (s.card : ℝ) := by
  have hcard_pos : (0 : ℝ) < (s.card : ℝ) := by exact_mod_cast hs.card_pos
  have hM_pos : 0 < M := lt_of_lt_of_le hm hM
  have hsum_lo : (s.card : ℝ) * m ≤ ∑ i ∈ s, w i := by
    calc (s.card : ℝ) * m = ∑ _i ∈ s, m := by rw [Finset.sum_const, nsmul_eq_mul]
      _ ≤ ∑ i ∈ s, w i := Finset.sum_le_sum hlo
  have hsum_sq_lo : (s.card : ℝ) * m ^ 2 ≤ ∑ i ∈ s, (w i) ^ 2 := by
    calc (s.card : ℝ) * m ^ 2 = ∑ _i ∈ s, m ^ 2 := by rw [Finset.sum_const, nsmul_eq_mul]
      _ ≤ ∑ i ∈ s, (w i) ^ 2 := by
          apply Finset.sum_le_sum
          intro i hi
          have h1 := hlo i hi
          nlinarith
  have hsum_sq_hi : ∑ i ∈ s, (w i) ^ 2 ≤ (s.card : ℝ) * M ^ 2 := by
    calc ∑ i ∈ s, (w i) ^ 2
        ≤ ∑ _i ∈ s, M ^ 2 := by
          apply Finset.sum_le_sum
          intro i hi
          have h1 := hlo i hi
          have h2 := hhi i hi
          nlinarith
      _ = (s.card : ℝ) * M ^ 2 := by rw [Finset.sum_const, nsmul_eq_mul]
  have hden_pos : 0 < ∑ i ∈ s, (w i) ^ 2 := lt_of_lt_of_le (mul_pos hcard_pos (pow_pos hm 2)) hsum_sq_lo
  constructor
  · rw [le_div_iff₀ hden_pos]
    have hnum_ge : ((s.card : ℝ) * m) ^ 2 ≤ (∑ i ∈ s, w i) ^ 2 := by
      have hpos_l : 0 ≤ (s.card : ℝ) * m := mul_nonneg (le_of_lt hcard_pos) (le_of_lt hm)
      nlinarith
    have hprod_le : (m / M) ^ 2 * (s.card : ℝ) * (∑ i ∈ s, (w i) ^ 2) ≤ ((s.card : ℝ) * m) ^ 2 := by
      calc (m / M) ^ 2 * (s.card : ℝ) * (∑ i ∈ s, (w i) ^ 2)
          ≤ (m / M) ^ 2 * (s.card : ℝ) * ((s.card : ℝ) * M ^ 2) :=
            mul_le_mul_of_nonneg_left hsum_sq_hi (mul_nonneg (sq_nonneg _) (le_of_lt hcard_pos))
        _ = ((s.card : ℝ) * m) ^ 2 := by
            have hM_ne : M ≠ 0 := ne_of_gt hM_pos
            field_simp [hM_ne]
    linarith
  · rw [div_le_iff₀ hden_pos]
    simpa [Nat.cast_id] using (sq_sum_le_card_mul_sum_sq (s := s) (f := w))

/-- **Theorem 19** (short corollary of `finset_bounded_weights_ess_sandwich`): Two-sided
    clipping into `[lo, hi]` (`0 < lo ≤ hi`) universally guarantees Kish effective sample
    size in `[(lo / hi)^2 * |s|, |s|]` for ANY arbitrary real weight function `w`. -/
theorem finset_clipped_weights_ess_guarantee {ι : Type*}
    (s : Finset ι) (hs : s.Nonempty) (w : ι → ℝ) (lo hi : ℝ)
    (hlo : 0 < lo) (hle : lo ≤ hi) :
    (lo / hi) ^ 2 * (s.card : ℝ) ≤
      (∑ i ∈ s, clipWeight lo hi (w i)) ^ 2 / (∑ i ∈ s, (clipWeight lo hi (w i)) ^ 2) ∧
    (∑ i ∈ s, clipWeight lo hi (w i)) ^ 2 / (∑ i ∈ s, (clipWeight lo hi (w i)) ^ 2) ≤
      (s.card : ℝ) :=
  finset_bounded_weights_ess_sandwich s hs (fun i => clipWeight lo hi (w i)) lo hi hlo hle
    (fun i _ => (finset_clipWeight_bounds hle (w i)).1)
    (fun i _ => (finset_clipWeight_bounds hle (w i)).2)

/-- **Theorem 20** (substantive_independent — CROSS-GROUP BRIDGE): Exact variance-dispersion
    identity for Kish Effective Sample Size AND simultaneous real-threshold attainment + ESS
    floor under `[lo, hi]` clipping. Establishes:
    (a) For any positive-sum profile `w` on nonempty `s` with mean `μ = (∑ w) / |s|` and
        squared coefficient of variation `cvSq = (∑ (w i - μ)^2) / (|s| * μ^2)`,
        `(∑ i ∈ s, w i)^2 / (∑ i ∈ s, (w i)^2) = (s.card : ℝ) / (1 + cvSq)`; and
    (b) Under `[lo, hi]` clipping with `hi / lo ≤ (α / (1 - α)) * |s|`, BOTH real-threshold
        attainment (`∃ q₀ : ℝ, 1 - α ≤ wcpWeightedCDF`) AND the explicit Kish ESS lower floor
        `(lo / hi)^2 * |s|` hold simultaneously. -/
theorem finset_ess_cv_identity_and_clipped_wcp_bridge {ι : Type*}
    (s : Finset ι) (hs : s.Nonempty) (w : ι → ℝ) (wTest lo hi α : ℝ) (score : ι → ℝ)
    (hsum_pos : 0 < ∑ i ∈ s, w i)
    (hlo : 0 < lo) (hle : lo ≤ hi) (hα1 : α < 1)
    (hcap : hi / lo ≤ (α / (1 - α)) * (s.card : ℝ)) :
    let μ := (∑ i ∈ s, w i) / (s.card : ℝ)
    let cvSq := (∑ i ∈ s, (w i - μ) ^ 2) / ((s.card : ℝ) * μ ^ 2)
    (∑ i ∈ s, w i) ^ 2 / (∑ i ∈ s, (w i) ^ 2) = (s.card : ℝ) / (1 + cvSq) ∧
      (lo / hi) ^ 2 * (s.card : ℝ) ≤
        (∑ i ∈ s, clipWeight lo hi (w i)) ^ 2 / (∑ i ∈ s, (clipWeight lo hi (w i)) ^ 2) ∧
      ∃ q₀ : ℝ, 1 - α ≤
        wcpWeightedCDF s (fun i => clipWeight lo hi (w i)) (clipWeight lo hi wTest) score q₀ := by
  intro μ cvSq
  have hcard_pos : (0 : ℝ) < (s.card : ℝ) := by exact_mod_cast hs.card_pos
  have hcard_ne : (s.card : ℝ) ≠ 0 := ne_of_gt hcard_pos
  have hμ_pos : 0 < μ := div_pos hsum_pos hcard_pos
  have hμ_ne : μ ≠ 0 := ne_of_gt hμ_pos
  have hsum_eq_nμ : ∑ i ∈ s, w i = (s.card : ℝ) * μ := by
    dsimp only [μ]
    field_simp [hcard_ne]
  have hvar_expand : ∑ i ∈ s, (w i - μ) ^ 2 = (∑ i ∈ s, (w i) ^ 2) - (s.card : ℝ) * μ ^ 2 := by
    have hterm : ∀ i ∈ s, (w i - μ) ^ 2 = (w i) ^ 2 - 2 * μ * w i + μ ^ 2 := fun i _ => by ring
    rw [Finset.sum_congr rfl hterm, Finset.sum_add_distrib, Finset.sum_sub_distrib,
        ← Finset.mul_sum, Finset.sum_const, nsmul_eq_mul, hsum_eq_nμ]
    ring
  have hvar_nonneg : 0 ≤ ∑ i ∈ s, (w i - μ) ^ 2 := Finset.sum_nonneg (fun i _ => sq_nonneg _)
  have hsum_sq_eq : ∑ i ∈ s, (w i) ^ 2 = (s.card : ℝ) * μ ^ 2 * (1 + cvSq) := by
    dsimp only [cvSq]
    have hden_ne : (s.card : ℝ) * μ ^ 2 ≠ 0 := ne_of_gt (mul_pos hcard_pos (pow_pos hμ_pos 2))
    field_simp [hden_ne]
    linarith
  have hcv_nonneg : 0 ≤ cvSq := div_nonneg hvar_nonneg (le_of_lt (mul_pos hcard_pos (pow_pos hμ_pos 2)))
  have h1cv_ne : 1 + cvSq ≠ 0 := ne_of_gt (by linarith)
  have hid : (∑ i ∈ s, w i) ^ 2 / (∑ i ∈ s, (w i) ^ 2) = (s.card : ℝ) / (1 + cvSq) := by
    rw [hsum_eq_nμ, hsum_sq_eq]
    field_simp [hcard_ne, hμ_ne, h1cv_ne]
  have hess := (finset_clipped_weights_ess_guarantee s hs w lo hi hlo hle).1
  have hfin := (finset_clipped_wcp_attains_finite_cdf_threshold s hs w wTest lo hi α score hlo hle hα1 hcap).2
  exact ⟨hid, hess, hfin⟩

end OrganonBio.FiniteWeightedConformalShift
