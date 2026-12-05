import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.Order.BigOperators.Ring.Finset
import Mathlib.Analysis.Real.Sqrt
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-!
# Finite-Sum (`Finset` / `ℝ`) Edge-Weighted Restriction-Map Discrepancy Energy and Perturbation Bounds

OrganonBio Reference Module #44 (adapted from D133 of the Organon Biosymbolicum 44-module lineage).

**Strict `17-1` / `18-4` mathematical scope statement:**
These are algebraic facts about a weighted finite sum of squared restriction-map
discrepancies over `ℝ`, not cellular sheaf cohomology or spectral-operator guarantees.
The filename and namespace `OrganonBio.FiniteEdgeRestrictionEnergy` reflect strictly
a finite-sum `Finset` / `ℝ` algebraic identity or bound. There are no matrices,
eigenvalues, inner-product spaces, cohomology complexes, or probabilistic assumptions in
this file; every object is an explicit `Finset` sum over `ℝ`.

## Public Definitions (7)
1. `edgeRestrDiff` — two-sided scalar edge restriction discrepancy `rU * xU - rV * xV`
2. `edgeRestrEnergy` — edge-weighted finite sum `∑ e ∈ E, w e * (edgeRestrDiff ...)^2`
3. `edgeRestrCross` — weighted finite-sum bilinear cross-form between two endpoint signal pairs
4. `edgeWeightL1Diff` — finite-sum L1 edge-weight perturbation total `∑ e ∈ E, |w e - w' e|`
5. `edgeRestrPerturbEnergy` — squared discrepancy energy induced by restriction-map perturbations
6. `edgeRescaledWeight` — edgewise weight rescaling `w e / (s e)^2`
7. `edgeEndpointQuadNorm` — weighted finite-sum combined endpoint squared-amplitude energy

## Public Theorems (20: 9 substantive multi-step + 11 short lemmas / corollaries)
- Group 1 (Core, Consistent-Section Characterization, Endpoint & Asymmetry Bounds): #1–#5
- Group 2 (Edge-Weight Domination & Perturbation Stability): #6–#9
- Group 3 (Signal-Perturbation Expansion, Cauchy–Schwarz, Convexity & Joint Stability): #10–#15
- Group 4 (Restriction-Map Perturbation & Edgewise Rescaling Invariance): #16–#18
- Group 5 (Edge-Partition Additivity & Subset Deletion Drop): #19–#20

All proofs use stable core Mathlib lemmas (`Finset.sum_le_sum`, `Finset.sum_nonneg`,
`Finset.abs_sum_le_sum_abs`, `Finset.sum_union`, `Finset.sum_mul_sq_le_sq_mul_sq`,
`linarith`, `nlinarith`, `ring`, `field_simp`) designed for cross-toolchain compatibility.
-/

namespace OrganonBio.FiniteEdgeRestrictionEnergy

open scoped BigOperators
open Finset

/-! ### Public Definitions (7) -/

/-- Two-sided scalar restriction-map discrepancy along an edge. -/
def edgeRestrDiff (rU rV xU xV : ℝ) : ℝ :=
  rU * xU - rV * xV

/-- Edge-weighted finite sum of squared two-sided restriction-map discrepancies over `E`. -/
def edgeRestrEnergy {ι : Type*} (E : Finset ι) (w rU rV xU xV : ι → ℝ) : ℝ :=
  ∑ e ∈ E, w e * (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) ^ 2

/-- Weighted finite-sum bilinear cross-form between two endpoint signal pairs on `E`. -/
def edgeRestrCross {ι : Type*} (E : Finset ι) (w rU rV xU xV yU yV : ι → ℝ) : ℝ :=
  ∑ e ∈ E,
    w e * edgeRestrDiff (rU e) (rV e) (xU e) (xV e) *
      edgeRestrDiff (rU e) (rV e) (yU e) (yV e)

/-- Finite-sum L1 distance between two edge-weight assignments on `E`. -/
def edgeWeightL1Diff {ι : Type*} (E : Finset ι) (w w' : ι → ℝ) : ℝ :=
  ∑ e ∈ E, |w e - w' e|

/-- Weighted finite sum of squared discrepancies induced by restriction-map perturbations. -/
def edgeRestrPerturbEnergy {ι : Type*} (E : Finset ι) (w drU drV xU xV : ι → ℝ) : ℝ :=
  ∑ e ∈ E, w e * (drU e * xU e - drV e * xV e) ^ 2

/-- Compensating edge weight under edgewise restriction-map scaling `s e`. -/
noncomputable def edgeRescaledWeight {ι : Type*} (w s : ι → ℝ) (e : ι) : ℝ :=
  w e / (s e) ^ 2

/-- Weighted finite-sum combined endpoint squared-amplitude energy over `E`. -/
def edgeEndpointQuadNorm {ι : Type*} (E : Finset ι) (w xU xV : ι → ℝ) : ℝ :=
  ∑ e ∈ E, w e * ((xU e) ^ 2 + (xV e) ^ 2)

/-! ### Group 1: Core Properties, Consistent-Section Characterization, and Asymmetry Bounds -/

/-- (Short) Non-negativity of the edge-weighted finite-sum discrepancy energy when edge weights
are non-negative. -/
theorem finset_edge_restr_energy_nonneg {ι : Type*} (E : Finset ι) (w rU rV xU xV : ι → ℝ)
    (hw : ∀ e ∈ E, 0 ≤ w e) :
    0 ≤ edgeRestrEnergy E w rU rV xU xV := by
  unfold edgeRestrEnergy
  refine Finset.sum_nonneg ?_
  intro e he
  exact mul_nonneg (hw e he) (sq_nonneg _)

/-- (Short) Any endpoint assignment satisfying `rU e * xU e = rV e * xV e` on every edge in `E`
has zero finite-sum restriction discrepancy energy. -/
theorem finset_edge_restr_energy_eq_zero_of_consistent {ι : Type*} (E : Finset ι)
    (w rU rV xU xV : ι → ℝ)
    (hcons : ∀ e ∈ E, rU e * xU e = rV e * xV e) :
    edgeRestrEnergy E w rU rV xU xV = 0 := by
  unfold edgeRestrEnergy edgeRestrDiff
  refine Finset.sum_eq_zero ?_
  intro e he
  have h0 : rU e * xU e - rV e * xV e = 0 := sub_eq_zero.mpr (hcons e he)
  rw [h0]
  ring

/-- (Substantive) Zero-energy characterization on strictly positive edge weights: the finite-sum
restriction discrepancy energy vanishes if and only if every edge in `E` satisfies the scalar
restriction consistency equation `rU e * xU e = rV e * xV e`. -/
theorem finset_edge_restr_energy_zero_iff_consistent {ι : Type*} (E : Finset ι)
    (w rU rV xU xV : ι → ℝ)
    (hw : ∀ e ∈ E, 0 < w e) :
    edgeRestrEnergy E w rU rV xU xV = 0 ↔ ∀ e ∈ E, rU e * xU e = rV e * xV e := by
  constructor
  · intro hE e he
    have hnonneg : ∀ j ∈ E, 0 ≤ w j * (edgeRestrDiff (rU j) (rV j) (xU j) (xV j)) ^ 2 := by
      intro j hj
      exact mul_nonneg (le_of_lt (hw j hj)) (sq_nonneg _)
    have hall : ∀ j ∈ E, w j * (edgeRestrDiff (rU j) (rV j) (xU j) (xV j)) ^ 2 = 0 :=
      (Finset.sum_eq_zero_iff_of_nonneg hnonneg).mp hE
    have hterm := hall e he
    have hwpos : w e ≠ 0 := ne_of_gt (hw e he)
    have hsq : (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) ^ 2 = 0 :=
      (mul_eq_zero.mp hterm).resolve_left hwpos
    have hdiff : edgeRestrDiff (rU e) (rV e) (xU e) (xV e) = 0 := sq_eq_zero_iff.mp hsq
    unfold edgeRestrDiff at hdiff
    linarith
  · intro hcons
    exact finset_edge_restr_energy_eq_zero_of_consistent E w rU rV xU xV hcons

/-- (Substantive) Uniform restriction-magnitude bound: when edge weights are non-negative and
`|rU e| ≤ R`, `|rV e| ≤ R` on every edge `e ∈ E`, the finite-sum restriction discrepancy energy
is bounded above by `2 * R ^ 2 * edgeEndpointQuadNorm E w xU xV`. -/
theorem finset_edge_restr_energy_le_two_mul_restr_bound {ι : Type*} (E : Finset ι)
    (w rU rV xU xV : ι → ℝ) (R : ℝ)
    (hw : ∀ e ∈ E, 0 ≤ w e)
    (hrU : ∀ e ∈ E, |rU e| ≤ R)
    (hrV : ∀ e ∈ E, |rV e| ≤ R) :
    edgeRestrEnergy E w rU rV xU xV ≤ 2 * R ^ 2 * edgeEndpointQuadNorm E w xU xV := by
  unfold edgeRestrEnergy edgeRestrDiff edgeEndpointQuadNorm
  rw [Finset.mul_sum]
  refine Finset.sum_le_sum ?_
  intro e he
  have hU_sq : (rU e) ^ 2 ≤ R ^ 2 := by
    have h1 : |rU e| ^ 2 ≤ R ^ 2 := sq_le_sq' (by linarith [abs_nonneg (rU e), hrU e he]) (hrU e he)
    simpa [sq_abs] using h1
  have hV_sq : (rV e) ^ 2 ≤ R ^ 2 := by
    have h1 : |rV e| ^ 2 ≤ R ^ 2 := sq_le_sq' (by linarith [abs_nonneg (rV e), hrV e he]) (hrV e he)
    simpa [sq_abs] using h1
  have hquad :
      (rU e * xU e - rV e * xV e) ^ 2 ≤ 2 * ((rU e) ^ 2 * (xU e) ^ 2 + (rV e) ^ 2 * (xV e) ^ 2) := by
    nlinarith [sq_nonneg (rU e * xU e + rV e * xV e)]
  have hterm :
      (rU e) ^ 2 * (xU e) ^ 2 + (rV e) ^ 2 * (xV e) ^ 2 ≤ R ^ 2 * ((xU e) ^ 2 + (xV e) ^ 2) := by
    have h1 : (rU e) ^ 2 * (xU e) ^ 2 ≤ R ^ 2 * (xU e) ^ 2 :=
      mul_le_mul_of_nonneg_right hU_sq (sq_nonneg _)
    have h2 : (rV e) ^ 2 * (xV e) ^ 2 ≤ R ^ 2 * (xV e) ^ 2 :=
      mul_le_mul_of_nonneg_right hV_sq (sq_nonneg _)
    linarith
  have hcombined :
      (rU e * xU e - rV e * xV e) ^ 2 ≤ 2 * R ^ 2 * ((xU e) ^ 2 + (xV e) ^ 2) := by
    linarith
  have hmul := mul_le_mul_of_nonneg_left hcombined (hw e he)
  linarith

/-- (Substantive) Asymmetry decomposition bound separating symmetric endpoint difference
`(xU e - xV e)^2` from restriction-map mismatch `(rU e - rV e)^2`: under non-negative edge
weights, `edgeRestrEnergy` is bounded by twice the weighted symmetric-difference energy plus
twice the weighted restriction-asymmetry energy. -/
theorem finset_edge_restr_energy_asymmetry_decomp {ι : Type*} (E : Finset ι)
    (w rU rV xU xV : ι → ℝ)
    (hw : ∀ e ∈ E, 0 ≤ w e) :
    edgeRestrEnergy E w rU rV xU xV ≤
      2 * (∑ e ∈ E, w e * (rU e) ^ 2 * (xU e - xV e) ^ 2) +
        2 * (∑ e ∈ E, w e * (rU e - rV e) ^ 2 * (xV e) ^ 2) := by
  unfold edgeRestrEnergy edgeRestrDiff
  rw [Finset.mul_sum, Finset.mul_sum, ← Finset.sum_add_distrib]
  refine Finset.sum_le_sum ?_
  intro e he
  have hsplit :
      rU e * xU e - rV e * xV e = rU e * (xU e - xV e) + (rU e - rV e) * xV e := by
    ring
  have hsq :
      (rU e * xU e - rV e * xV e) ^ 2 ≤
        2 * (rU e * (xU e - xV e)) ^ 2 + 2 * ((rU e - rV e) * xV e) ^ 2 := by
    rw [hsplit]
    nlinarith [sq_nonneg (rU e * (xU e - xV e) - (rU e - rV e) * xV e)]
  have hmul := mul_le_mul_of_nonneg_left hsq (hw e he)
  have hrhs :
      w e * (2 * (rU e * (xU e - xV e)) ^ 2 + 2 * ((rU e - rV e) * xV e) ^ 2) =
        2 * (w e * (rU e) ^ 2 * (xU e - xV e) ^ 2) +
          2 * (w e * (rU e - rV e) ^ 2 * (xV e) ^ 2) := by
    ring
  linarith

/-! ### Group 2: Edge-Weight Domination and Perturbation Stability -/

/-- (Short) Multiplicative edge-weight domination: if `w' e ≤ C * w e` on every edge `e ∈ E`,
then `edgeRestrEnergy E w' ... ≤ C * edgeRestrEnergy E w ...`. -/
theorem finset_edge_restr_energy_scale_and_mono {ι : Type*} (E : Finset ι)
    (w w' rU rV xU xV : ι → ℝ) (C : ℝ)
    (hle : ∀ e ∈ E, w' e ≤ C * w e) :
    edgeRestrEnergy E w' rU rV xU xV ≤ C * edgeRestrEnergy E w rU rV xU xV := by
  unfold edgeRestrEnergy
  rw [Finset.mul_sum]
  refine Finset.sum_le_sum ?_
  intro e he
  have hmul := mul_le_mul_of_nonneg_right (hle e he) (sq_nonneg (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)))
  linarith

/-- (Substantive) Exact finite-sum edge-weight perturbation bound: changing weights `w ↦ w'`
perturbs the discrepancy energy by at most the sum of `|w' e - w e|` weighted by each edge's
squared restriction discrepancy. -/
theorem finset_edge_weight_perturb_abs_le_weighted_sq {ι : Type*} (E : Finset ι)
    (w w' rU rV xU xV : ι → ℝ) :
    |edgeRestrEnergy E w' rU rV xU xV - edgeRestrEnergy E w rU rV xU xV| ≤
      ∑ e ∈ E, |w' e - w e| * (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) ^ 2 := by
  unfold edgeRestrEnergy
  rw [← Finset.sum_sub_distrib]
  have hrew :
      (∑ e ∈ E, (w' e * (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) ^ 2 -
          w e * (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) ^ 2)) =
        ∑ e ∈ E, (w' e - w e) * (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) ^ 2 := by
    refine Finset.sum_congr rfl ?_
    intro e _
    ring
  rw [hrew]
  calc
    |∑ e ∈ E, (w' e - w e) * (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) ^ 2|
        ≤ ∑ e ∈ E, |(w' e - w e) * (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) ^ 2| :=
      Finset.abs_sum_le_sum_abs _ _
    _ = ∑ e ∈ E, |w' e - w e| * (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) ^ 2 := by
      refine Finset.sum_congr rfl ?_
      intro e _
      rw [abs_mul, abs_of_nonneg (sq_nonneg (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)))]

/-- (Short corollary) Uniformly capped edge-weight L1 stability: if every edge discrepancy squared
is bounded by `M`, the energy perturbation is bounded by `M * edgeWeightL1Diff E w' w`. -/
theorem finset_edge_weight_perturb_cap_l1 {ι : Type*} (E : Finset ι)
    (w w' rU rV xU xV : ι → ℝ) (M : ℝ)
    (hM : ∀ e ∈ E, (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) ^ 2 ≤ M) :
    |edgeRestrEnergy E w' rU rV xU xV - edgeRestrEnergy E w rU rV xU xV| ≤
      M * edgeWeightL1Diff E w' w := by
  have h1 := finset_edge_weight_perturb_abs_le_weighted_sq E w w' rU rV xU xV
  have h2 :
      (∑ e ∈ E, |w' e - w e| * (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) ^ 2) ≤
        M * edgeWeightL1Diff E w' w := by
    unfold edgeWeightL1Diff
    rw [Finset.mul_sum]
    refine Finset.sum_le_sum ?_
    intro e he
    have hmul := mul_le_mul_of_nonneg_left (hM e he) (abs_nonneg (w' e - w e))
    linarith
  exact le_trans h1 h2

/-- (Substantive) Multiplicative edge-weight stability: if perturbed edge weights satisfy
`(1 - ε) * w e ≤ w' e ≤ (1 + ε) * w e` on every edge `e ∈ E` with `w e ≥ 0`, then the
finite-sum restriction discrepancy energy changes by at most a relative factor `ε`. -/
theorem finset_edge_weight_multiplicative_stability {ι : Type*} (E : Finset ι)
    (w w' rU rV xU xV : ι → ℝ) (ε : ℝ)
    (hw : ∀ e ∈ E, 0 ≤ w e)
    (hlo : ∀ e ∈ E, (1 - ε) * w e ≤ w' e)
    (hhi : ∀ e ∈ E, w' e ≤ (1 + ε) * w e) :
    |edgeRestrEnergy E w' rU rV xU xV - edgeRestrEnergy E w rU rV xU xV| ≤
      ε * edgeRestrEnergy E w rU rV xU xV := by
  have h1 := finset_edge_weight_perturb_abs_le_weighted_sq E w w' rU rV xU xV
  have h2 :
      (∑ e ∈ E, |w' e - w e| * (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) ^ 2) ≤
        ε * edgeRestrEnergy E w rU rV xU xV := by
    unfold edgeRestrEnergy
    rw [Finset.mul_sum]
    refine Finset.sum_le_sum ?_
    intro e he
    have habs : |w' e - w e| ≤ ε * w e := by
      refine abs_le.mpr ?_
      constructor
      · linarith [hlo e he]
      · linarith [hhi e he]
    have hmul :=
      mul_le_mul_of_nonneg_right habs (sq_nonneg (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)))
    have hzero : 0 ≤ w e := hw e he
    linarith
  exact le_trans h1 h2

/-! ### Group 3: Signal-Perturbation Expansion, Cauchy–Schwarz, Convexity, and Joint Stability -/

/-- (Short) Exact bilinear expansion of the finite-sum edge restriction discrepancy energy
under additive endpoint perturbations `(xU + dU, xV + dV)`. -/
theorem finset_edge_restr_energy_add_expansion {ι : Type*} (E : Finset ι)
    (w rU rV xU xV dU dV : ι → ℝ) :
    edgeRestrEnergy E w rU rV (fun e => xU e + dU e) (fun e => xV e + dV e) =
      edgeRestrEnergy E w rU rV xU xV +
        2 * edgeRestrCross E w rU rV xU xV dU dV +
        edgeRestrEnergy E w rU rV dU dV := by
  unfold edgeRestrEnergy edgeRestrCross edgeRestrDiff
  rw [Finset.mul_sum, ← Finset.sum_add_distrib, ← Finset.sum_add_distrib]
  refine Finset.sum_congr rfl ?_
  intro e _
  ring

/-- (Substantive) Finite-sum Cauchy–Schwarz inequality for the edge restriction bilinear cross-form
under non-negative edge weights, derived via `Finset.sum_mul_sq_le_sq_mul_sq` on square-root
weighted discrepancies. -/
theorem finset_edge_restr_cross_sq_le_energy_prod {ι : Type*} (E : Finset ι)
    (w rU rV xU xV yU yV : ι → ℝ)
    (hw : ∀ e ∈ E, 0 ≤ w e) :
    (edgeRestrCross E w rU rV xU xV yU yV) ^ 2 ≤
      edgeRestrEnergy E w rU rV xU xV * edgeRestrEnergy E w rU rV yU yV := by
  let f : ι → ℝ := fun e => Real.sqrt (w e) * edgeRestrDiff (rU e) (rV e) (xU e) (xV e)
  let g : ι → ℝ := fun e => Real.sqrt (w e) * edgeRestrDiff (rU e) (rV e) (yU e) (yV e)
  have hcs := Finset.sum_mul_sq_le_sq_mul_sq E f g
  have hfg : edgeRestrCross E w rU rV xU xV yU yV = ∑ e ∈ E, f e * g e := by
    unfold edgeRestrCross
    refine Finset.sum_congr rfl ?_
    intro e he
    have hsq : Real.sqrt (w e) * Real.sqrt (w e) = w e := Real.mul_self_sqrt (hw e he)
    dsimp [f, g]
    calc
      w e * edgeRestrDiff (rU e) (rV e) (xU e) (xV e) *
          edgeRestrDiff (rU e) (rV e) (yU e) (yV e)
          = (Real.sqrt (w e) * Real.sqrt (w e)) *
              edgeRestrDiff (rU e) (rV e) (xU e) (xV e) *
              edgeRestrDiff (rU e) (rV e) (yU e) (yV e) := by rw [hsq]
      _ = (Real.sqrt (w e) * edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) *
            (Real.sqrt (w e) * edgeRestrDiff (rU e) (rV e) (yU e) (yV e)) := by ring
  have hff : edgeRestrEnergy E w rU rV xU xV = ∑ e ∈ E, (f e) ^ 2 := by
    unfold edgeRestrEnergy
    refine Finset.sum_congr rfl ?_
    intro e he
    dsimp [f]
    rw [mul_pow, Real.sq_sqrt (hw e he)]
  have hgg : edgeRestrEnergy E w rU rV yU yV = ∑ e ∈ E, (g e) ^ 2 := by
    unfold edgeRestrEnergy
    refine Finset.sum_congr rfl ?_
    intro e he
    dsimp [g]
    rw [mul_pow, Real.sq_sqrt (hw e he)]
  rw [hfg, hff, hgg]
  exact hcs

/-- (Substantive) Parameterized relative-plus-additive signal-perturbation stability bound: for any
tradeoff parameter `t > 0` and non-negative edge weights, the absolute energy shift under adding
`(dU, dV)` to `(xU, xV)` is bounded by `t * E(x) + (1 + 1 / t) * E(d)`. -/
theorem finset_edge_restr_energy_signal_perturb_abs {ι : Type*} (E : Finset ι)
    (w rU rV xU xV dU dV : ι → ℝ) (t : ℝ)
    (hw : ∀ e ∈ E, 0 ≤ w e)
    (ht : 0 < t) :
    |edgeRestrEnergy E w rU rV (fun e => xU e + dU e) (fun e => xV e + dV e) -
        edgeRestrEnergy E w rU rV xU xV| ≤
      t * edgeRestrEnergy E w rU rV xU xV + (1 + 1 / t) * edgeRestrEnergy E w rU rV dU dV := by
  have hexp := finset_edge_restr_energy_add_expansion E w rU rV xU xV dU dV
  have hcs := finset_edge_restr_cross_sq_le_energy_prod E w rU rV xU xV dU dV hw
  have hEx : 0 ≤ edgeRestrEnergy E w rU rV xU xV :=
    finset_edge_restr_energy_nonneg E w rU rV xU xV hw
  have hEd : 0 ≤ edgeRestrEnergy E w rU rV dU dV :=
    finset_edge_restr_energy_nonneg E w rU rV dU dV hw
  set Ex := edgeRestrEnergy E w rU rV xU xV
  set Ed := edgeRestrEnergy E w rU rV dU dV
  set C := edgeRestrCross E w rU rV xU xV dU dV
  have hdiff : edgeRestrEnergy E w rU rV (fun e => xU e + dU e) (fun e => xV e + dV e) - Ex =
      2 * C + Ed := by
    linarith
  rw [hdiff]
  have h_amgm : (2 * C) ^ 2 ≤ (t * Ex + (1 / t) * Ed) ^ 2 := by
    have hprod : 4 * (t * Ex) * ((1 / t) * Ed) = 4 * (Ex * Ed) := by
      have htne : t ≠ 0 := ne_of_gt ht
      field_simp [htne]
    have hsqdiff : 0 ≤ (t * Ex - (1 / t) * Ed) ^ 2 := sq_nonneg _
    nlinarith
  have hrhs_nonneg : 0 ≤ t * Ex + (1 / t) * Ed := by
    have hinv : 0 ≤ 1 / t := le_of_lt (one_div_pos.mpr ht)
    exact add_nonneg (mul_nonneg (le_of_lt ht) hEx) (mul_nonneg hinv hEd)
  have h2C : |2 * C| ≤ t * Ex + (1 / t) * Ed := by
    have hsq_abs : |2 * C| ^ 2 ≤ (t * Ex + (1 / t) * Ed) ^ 2 := by
      rw [sq_abs]
      exact h_amgm
    nlinarith [abs_nonneg (2 * C)]
  have htri : |2 * C + Ed| ≤ |2 * C| + |Ed| := abs_add_le (2 * C) Ed
  rw [abs_of_nonneg hEd] at htri
  linarith

/-- (Short) Exact quadratic convexity identity with explicit Jensen excess along affine signal
interpolation `(1 - α) * x + α * y`. -/
theorem finset_edge_restr_energy_convex_exact_excess {ι : Type*} (E : Finset ι)
    (w rU rV xU xV yU yV : ι → ℝ) (α : ℝ) :
    edgeRestrEnergy E w rU rV
        (fun e => (1 - α) * xU e + α * yU e) (fun e => (1 - α) * xV e + α * yV e) +
      α * (1 - α) *
        edgeRestrEnergy E w rU rV (fun e => xU e - yU e) (fun e => xV e - yV e) =
      (1 - α) * edgeRestrEnergy E w rU rV xU xV + α * edgeRestrEnergy E w rU rV yU yV := by
  unfold edgeRestrEnergy edgeRestrDiff
  rw [Finset.mul_sum, Finset.mul_sum, Finset.mul_sum, ← Finset.sum_add_distrib,
    ← Finset.sum_add_distrib]
  refine Finset.sum_congr rfl ?_
  intro e _
  ring

/-- (Short corollary) Convexity of the finite-sum restriction discrepancy energy in endpoint
signals for `α ∈ [0, 1]` and non-negative edge weights. -/
theorem finset_edge_restr_energy_convex_comb_le {ι : Type*} (E : Finset ι)
    (w rU rV xU xV yU yV : ι → ℝ) (α : ℝ)
    (hw : ∀ e ∈ E, 0 ≤ w e)
    (hα0 : 0 ≤ α) (hα1 : α ≤ 1) :
    edgeRestrEnergy E w rU rV
        (fun e => (1 - α) * xU e + α * yU e) (fun e => (1 - α) * xV e + α * yV e) ≤
      (1 - α) * edgeRestrEnergy E w rU rV xU xV + α * edgeRestrEnergy E w rU rV yU yV := by
  have hex := finset_edge_restr_energy_convex_exact_excess E w rU rV xU xV yU yV α
  have hdiff_nn :
      0 ≤ edgeRestrEnergy E w rU rV (fun e => xU e - yU e) (fun e => xV e - yV e) :=
    finset_edge_restr_energy_nonneg E w rU rV (fun e => xU e - yU e) (fun e => xV e - yV e) hw
  have hcoeff_nn : 0 ≤ α * (1 - α) := mul_nonneg hα0 (sub_nonneg.mpr hα1)
  have hexcess_nn :
      0 ≤ α * (1 - α) *
        edgeRestrEnergy E w rU rV (fun e => xU e - yU e) (fun e => xV e - yV e) :=
    mul_nonneg hcoeff_nn hdiff_nn
  linarith

/-- (Short corollary) Simultaneous edge-weight and signal perturbation stability bound: under
multiplicative upper weight shift `w' e ≤ (1 + ε) * w e` (`ε ≥ -1`, `w e ≥ 0`) and additive
signal perturbation `(xU + dU, xV + dV)` with tradeoff parameter `t > 0`, the perturbed energy is
bounded by `(1 + ε) * ((1 + t) * E_w(x) + (1 + 1 / t) * E_w(d))`. -/
theorem finset_edge_joint_weight_signal_stability {ι : Type*} (E : Finset ι)
    (w w' rU rV xU xV dU dV : ι → ℝ) (ε t : ℝ)
    (hw : ∀ e ∈ E, 0 ≤ w e)
    (hε : 0 ≤ 1 + ε)
    (ht : 0 < t)
    (hhi : ∀ e ∈ E, w' e ≤ (1 + ε) * w e) :
    edgeRestrEnergy E w' rU rV (fun e => xU e + dU e) (fun e => xV e + dV e) ≤
      (1 + ε) *
        ((1 + t) * edgeRestrEnergy E w rU rV xU xV +
          (1 + 1 / t) * edgeRestrEnergy E w rU rV dU dV) := by
  have hwstep :
      edgeRestrEnergy E w' rU rV (fun e => xU e + dU e) (fun e => xV e + dV e) ≤
        (1 + ε) * edgeRestrEnergy E w rU rV (fun e => xU e + dU e) (fun e => xV e + dV e) :=
    finset_edge_restr_energy_scale_and_mono E w w' rU rV
      (fun e => xU e + dU e) (fun e => xV e + dV e) (1 + ε) hhi
  have hsig := finset_edge_restr_energy_signal_perturb_abs E w rU rV xU xV dU dV t hw ht
  have hsig_upper :
      edgeRestrEnergy E w rU rV (fun e => xU e + dU e) (fun e => xV e + dV e) ≤
        (1 + t) * edgeRestrEnergy E w rU rV xU xV +
          (1 + 1 / t) * edgeRestrEnergy E w rU rV dU dV := by
    have habs_le := (abs_le.mp hsig).2
    linarith
  have hmul := mul_le_mul_of_nonneg_left hsig_upper hε
  exact le_trans hwstep hmul

/-! ### Group 4: Restriction-Map Perturbation and Edgewise Rescaling Invariance -/

/-- (Short) Two-factor bound under additive perturbation of the edge restriction maps
`(rU, rV) ↦ (rU + drU, rV + drV)` at fixed endpoint signals `(xU, xV)`. -/
theorem finset_restr_map_perturb_two_factor {ι : Type*} (E : Finset ι)
    (w rU rV drU drV xU xV : ι → ℝ)
    (hw : ∀ e ∈ E, 0 ≤ w e) :
    edgeRestrEnergy E w (fun e => rU e + drU e) (fun e => rV e + drV e) xU xV ≤
      2 * edgeRestrEnergy E w rU rV xU xV + 2 * edgeRestrPerturbEnergy E w drU drV xU xV := by
  unfold edgeRestrEnergy edgeRestrPerturbEnergy edgeRestrDiff
  rw [Finset.mul_sum, Finset.mul_sum, ← Finset.sum_add_distrib]
  refine Finset.sum_le_sum ?_
  intro e he
  have hsq :
      ((rU e + drU e) * xU e - (rV e + drV e) * xV e) ^ 2 ≤
        2 * (rU e * xU e - rV e * xV e) ^ 2 + 2 * (drU e * xU e - drV e * xV e) ^ 2 := by
    nlinarith [sq_nonneg ((rU e * xU e - rV e * xV e) - (drU e * xU e - drV e * xV e))]
  have hmul := mul_le_mul_of_nonneg_left hsq (hw e he)
  linarith

/-- (Substantive) Parameterized relative-plus-additive restriction-map perturbation stability
bound: for any `t > 0` and non-negative edge weights, perturbing `(rU, rV)` by `(drU, drV)` at
fixed endpoint signals `(xU, xV)` shifts the finite-sum discrepancy energy by at most
`t * E(r, x) + (1 + 1 / t) * edgeRestrPerturbEnergy(dr, x)`. -/
theorem finset_restr_map_perturb_abs_param {ι : Type*} (E : Finset ι)
    (w rU rV drU drV xU xV : ι → ℝ) (t : ℝ)
    (hw : ∀ e ∈ E, 0 ≤ w e)
    (ht : 0 < t) :
    |edgeRestrEnergy E w (fun e => rU e + drU e) (fun e => rV e + drV e) xU xV -
        edgeRestrEnergy E w rU rV xU xV| ≤
      t * edgeRestrEnergy E w rU rV xU xV +
        (1 + 1 / t) * edgeRestrPerturbEnergy E w drU drV xU xV := by
  let C : ℝ :=
    ∑ e ∈ E, w e * edgeRestrDiff (rU e) (rV e) (xU e) (xV e) * (drU e * xU e - drV e * xV e)
  set Ex := edgeRestrEnergy E w rU rV xU xV
  set Ep := edgeRestrPerturbEnergy E w drU drV xU xV
  have hEx : 0 ≤ Ex := finset_edge_restr_energy_nonneg E w rU rV xU xV hw
  have hEp : 0 ≤ Ep := finset_edge_restr_energy_nonneg E w drU drV xU xV hw
  have hexp :
      edgeRestrEnergy E w (fun e => rU e + drU e) (fun e => rV e + drV e) xU xV - Ex =
        2 * C + Ep := by
    have hsum :
        edgeRestrEnergy E w (fun e => rU e + drU e) (fun e => rV e + drV e) xU xV =
          Ex + 2 * C + Ep := by
      unfold Ex Ep C edgeRestrEnergy edgeRestrPerturbEnergy edgeRestrDiff
      rw [Finset.mul_sum, ← Finset.sum_add_distrib, ← Finset.sum_add_distrib]
      refine Finset.sum_congr rfl ?_
      intro e _
      ring
    linarith
  have hcs : C ^ 2 ≤ Ex * Ep := by
    let f : ι → ℝ := fun e => Real.sqrt (w e) * edgeRestrDiff (rU e) (rV e) (xU e) (xV e)
    let g : ι → ℝ := fun e => Real.sqrt (w e) * (drU e * xU e - drV e * xV e)
    have hbase := Finset.sum_mul_sq_le_sq_mul_sq E f g
    have hfg : C = ∑ e ∈ E, f e * g e := by
      refine Finset.sum_congr rfl ?_
      intro e he
      have hsq : Real.sqrt (w e) * Real.sqrt (w e) = w e := Real.mul_self_sqrt (hw e he)
      dsimp [f, g]
      calc
        w e * edgeRestrDiff (rU e) (rV e) (xU e) (xV e) * (drU e * xU e - drV e * xV e)
            = (Real.sqrt (w e) * Real.sqrt (w e)) *
                edgeRestrDiff (rU e) (rV e) (xU e) (xV e) * (drU e * xU e - drV e * xV e) := by
              rw [hsq]
        _ = (Real.sqrt (w e) * edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) *
              (Real.sqrt (w e) * (drU e * xU e - drV e * xV e)) := by ring
    have hff : Ex = ∑ e ∈ E, (f e) ^ 2 := by
      unfold Ex edgeRestrEnergy
      refine Finset.sum_congr rfl ?_
      intro e he
      dsimp [f]
      rw [mul_pow, Real.sq_sqrt (hw e he)]
    have hgg : Ep = ∑ e ∈ E, (g e) ^ 2 := by
      unfold Ep edgeRestrPerturbEnergy
      refine Finset.sum_congr rfl ?_
      intro e he
      dsimp [g]
      rw [mul_pow, Real.sq_sqrt (hw e he)]
    rw [hfg, hff, hgg]
    exact hbase
  rw [hexp]
  have h_amgm : (2 * C) ^ 2 ≤ (t * Ex + (1 / t) * Ep) ^ 2 := by
    have hprod : 4 * (t * Ex) * ((1 / t) * Ep) = 4 * (Ex * Ep) := by
      have htne : t ≠ 0 := ne_of_gt ht
      field_simp [htne]
    have hsqdiff : 0 ≤ (t * Ex - (1 / t) * Ep) ^ 2 := sq_nonneg _
    nlinarith
  have hrhs_nonneg : 0 ≤ t * Ex + (1 / t) * Ep := by
    have hinv : 0 ≤ 1 / t := le_of_lt (one_div_pos.mpr ht)
    exact add_nonneg (mul_nonneg (le_of_lt ht) hEx) (mul_nonneg hinv hEp)
  have h2C : |2 * C| ≤ t * Ex + (1 / t) * Ep := by
    have hsq_abs : |2 * C| ^ 2 ≤ (t * Ex + (1 / t) * Ep) ^ 2 := by
      rw [sq_abs]
      exact h_amgm
    nlinarith [abs_nonneg (2 * C)]
  have htri : |2 * C + Ep| ≤ |2 * C| + |Ep| := abs_add_le (2 * C) Ep
  rw [abs_of_nonneg hEp] at htri
  linarith

/-- (Short) Edgewise restriction-map rescaling invariance: scaling both restriction coefficients
`rU e, rV e` by a nonzero edge factor `s e` while dividing the edge weight by `(s e)^2` preserves
the finite-sum discrepancy energy identically. -/
theorem finset_restr_edgewise_rescaling_invariant {ι : Type*} (E : Finset ι)
    (w s rU rV xU xV : ι → ℝ)
    (hs : ∀ e ∈ E, s e ≠ 0) :
    edgeRestrEnergy E (edgeRescaledWeight w s)
      (fun e => s e * rU e) (fun e => s e * rV e) xU xV =
      edgeRestrEnergy E w rU rV xU xV := by
  unfold edgeRestrEnergy edgeRescaledWeight edgeRestrDiff
  refine Finset.sum_congr rfl ?_
  intro e he
  have hne : s e ≠ 0 := hs e he
  field_simp [hne]

/-! ### Group 5: Edge-Partition Additivity and Subset Deletion Drop -/

/-- (Short) Exact additivity of the finite-sum restriction discrepancy energy across disjoint edge
sets `E1` and `E2`. -/
theorem finset_edge_partition_additivity {ι : Type*} [DecidableEq ι]
    (E1 E2 : Finset ι) (w rU rV xU xV : ι → ℝ)
    (hdisj : Disjoint E1 E2) :
    edgeRestrEnergy (E1 ∪ E2) w rU rV xU xV =
      edgeRestrEnergy E1 w rU rV xU xV + edgeRestrEnergy E2 w rU rV xU xV := by
  unfold edgeRestrEnergy
  exact Finset.sum_union hdisj

/-- (Substantive) Exact edge-subset deletion drop and cap bound: deleting a subset of edges
`S ⊆ E` reduces the finite-sum discrepancy energy by exactly `edgeRestrEnergy S w rU rV xU xV`,
which is non-negative and bounded above by `M * ∑ e ∈ S, w e` whenever edge weights are
non-negative and squared discrepancies on `S` are capped by `M`. -/
theorem finset_edge_subset_deletion_drop {ι : Type*} [DecidableEq ι]
    (E S : Finset ι) (w rU rV xU xV : ι → ℝ) (M : ℝ)
    (hSE : S ⊆ E)
    (hw : ∀ e ∈ E, 0 ≤ w e)
    (hM : ∀ e ∈ S, (edgeRestrDiff (rU e) (rV e) (xU e) (xV e)) ^ 2 ≤ M) :
    0 ≤ edgeRestrEnergy E w rU rV xU xV - edgeRestrEnergy (E \ S) w rU rV xU xV ∧
      edgeRestrEnergy E w rU rV xU xV - edgeRestrEnergy (E \ S) w rU rV xU xV ≤
        M * ∑ e ∈ S, w e := by
  have hunion : (E \ S) ∪ S = E := Finset.sdiff_union_of_subset hSE
  have hdisj : Disjoint (E \ S) S := Finset.sdiff_disjoint
  have hadd :
      edgeRestrEnergy E w rU rV xU xV =
        edgeRestrEnergy (E \ S) w rU rV xU xV + edgeRestrEnergy S w rU rV xU xV := by
    have hadd0 := finset_edge_partition_additivity (E \ S) S w rU rV xU xV hdisj
    rw [hunion] at hadd0
    exact hadd0
  have hdiff :
      edgeRestrEnergy E w rU rV xU xV - edgeRestrEnergy (E \ S) w rU rV xU xV =
        edgeRestrEnergy S w rU rV xU xV := by
    linarith
  rw [hdiff]
  constructor
  · refine finset_edge_restr_energy_nonneg S w rU rV xU xV ?_
    intro e he
    exact hw e (hSE he)
  · unfold edgeRestrEnergy
    rw [Finset.mul_sum]
    refine Finset.sum_le_sum ?_
    intro e he
    have hmul := mul_le_mul_of_nonneg_left (hM e he) (hw e (hSE he))
    linarith

end OrganonBio.FiniteEdgeRestrictionEnergy
