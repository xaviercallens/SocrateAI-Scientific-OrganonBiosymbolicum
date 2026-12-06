import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.Order.BigOperators.Ring.Finset
import Mathlib.Analysis.Real.Sqrt
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-!
# Finite-Sum (`Finset` / `ℝ`) Discrete Ricci Curvature, Hodge Energy & 2D Mobius Primitives

OrganonBio Reference Module #3 (multiscale geometry & topology blueprint for Modules #48-#50).

**Strict `17-1` / `18-4` mathematical scope statement:**
These are explicit algebraic identities and finite-sum (`Finset` / `ℝ`) inequalities for
Ollivier-Ricci contraction ratios, augmented/balanced Forman combinatorial curvature,
Ricci-flow edge-length updates, discrete Hodge gradient+curl energy, 2D grid Mobius
inclusion-exclusion, and density-normalized `A2` Riesz defect averages. There are no
Riemannian manifolds, continuous PDEs, or measure-space probability assumptions here.

## Literature References (`21-2`)
- Ollivier, Y. (2009). *Ricci curvature of Markov chains on metric spaces*, J. Funct. Anal. 256(3).
- Sreejith, R. P., Mohanraj, K., Jost, J., Saucan, E., & Samal, A. (2016). *Forman curvature for complex networks*, JSTAT.
- Ni, C.-C., Lin, Y.-Y., Luo, F., & Gao, J. (2019). *Community detection on networks with Ricci flow*, Sci. Rep. 9.
- Topping, J., Di Giovanni, F., Chamberlain, B. P., Dong, X., & Bronstein, M. M. (2022). *Understanding over-squashing and bottlenecks on graphs via curvature*, ICLR 2022.
- Hajij, M., Zamzmi, G., Papamarkou, T., et al. (2022/2024). *Topological Deep Learning: Going Beyond Graph Data*, arXiv:2206.06060.
- Loiseaux, D., Schreiber, H., Oudot, S., Carriere, M., & Blumberg, A. J. (2023). *Stable vectorization of multiparameter persistent homology using signed barcodes as measures*, arXiv:2306.03801.
- Cohn, H., Kumar, A., Miller, S. D., Radchenko, D., & Viazovska, M. (2022). *Universal optimality of the E8 and Leech lattices and interpolation formulas*, Annals of Math. 196(3).
-/

namespace OrganonBio.DiscreteRicciAndHodgePrimitives

open Finset

/-! ## Public Definitions (6) -/

/-- Coarse Ollivier-Ricci curvature ratio `1 - w1 / d` (Ollivier 2009, Def. 3). -/
noncomputable def ollivierRicciRatio (w1 d : ℝ) : ℝ :=
  1 - w1 / d

/-- Discrete Ricci-flow edge-length update `w * (1 - eta * kappa)` (Ni et al. 2019). -/
def ricciFlowLengthUpdate (w eta kappa : ℝ) : ℝ :=
  w * (1 - eta * kappa)

/-- Two-complex triangle-augmented Forman-Ricci curvature `4 - du - dv + 3 * tri` (Sreejith et al. 2016). -/
def augmentedFormanCurv (du dv tri : ℝ) : ℝ :=
  4 - du - dv + 3 * tri

/-- Triangle-only Balanced Forman lower expression (Topping et al. ICLR 2022, Def. 1 without 4-cycles). -/
noncomputable def balancedFormanTriPart (du dv dMin dMax tri : ℝ) : ℝ :=
  2 / du + 2 / dv - 2 + 2 * tri / dMax + tri / dMin

/-- Finite-sum discrete Hodge 1-Laplacian energy `∑ e ∈ E, ((grad e)^2 + (curl e)^2)`. -/
def hodgeEdgeEnergy {ι : Type*} (E : Finset ι) (grad curl : ι → ℝ) : ℝ :=
  ∑ e ∈ E, ((grad e) ^ 2 + (curl e) ^ 2)

/-- Exact 2D grid Mobius signed-barcode difference on a cell `(r00, r10, r01, r11)` (Loiseaux et al. 2023). -/
def mobius2DCell (r00 r10 r01 r11 : ℝ) : ℝ :=
  r11 - r10 - r01 + r00

/-! ## Public Theorems (12) -/

/-- #1 (Ollivier 2009): Nonnegative Wasserstein-1 distance implies `ollivierRicciRatio w1 d <= 1`. -/
theorem ollivierRicci_le_one {w1 d : ℝ} (hw1 : 0 ≤ w1) (hd : 0 < d) :
    ollivierRicciRatio w1 d ≤ 1 := by
  unfold ollivierRicciRatio
  have hdiv : 0 ≤ w1 / d := div_nonneg hw1 (le_of_lt hd)
  linarith

/-- #2 (Ollivier 2009): Positive Ollivier-Ricci curvature holds iff `w1 < d` (strict W1 contraction). -/
theorem ollivierRicci_pos_iff_contraction {w1 d : ℝ} (hd : 0 < d) :
    0 < ollivierRicciRatio w1 d ↔ w1 < d := by
  unfold ollivierRicciRatio
  constructor
  · intro h
    have hlt : w1 / d < 1 := by linarith
    exact (div_lt_one hd).mp hlt
  · intro h
    have hlt : w1 / d < 1 := (div_lt_one hd).mpr h
    linarith

/-- #3 (Ollivier 2009): Curvature lower bound `kappa <= ollivierRicciRatio w1 d` implies `w1 <= (1 - kappa) * d`. -/
theorem ollivierRicci_wasserstein_contraction {w1 d kappa : ℝ} (hd : 0 < d)
    (hkap : kappa ≤ ollivierRicciRatio w1 d) :
    w1 ≤ (1 - kappa) * d := by
  unfold ollivierRicciRatio at hkap
  have hdiv : w1 / d ≤ 1 - kappa := by linarith
  exact (div_le_iff₀ hd).mp hdiv

/-- #4 (Ni et al. 2019): Positively curved intra-compartment edges strictly contract under Ricci flow. -/
theorem ricciFlow_step_shrinks_pos_curvature {w eta kappa : ℝ}
    (hw : 0 < w) (heta : 0 < eta) (hkap : 0 < kappa) :
    ricciFlowLengthUpdate w eta kappa < w := by
  unfold ricciFlowLengthUpdate
  have hprod : 0 < w * (eta * kappa) := mul_pos hw (mul_pos heta hkap)
  nlinarith

/-- #5 (Ni et al. 2019): Negatively curved inter-compartment boundary bridges strictly stretch under Ricci flow. -/
theorem ricciFlow_step_stretches_neg_curvature {w eta kappa : ℝ}
    (hw : 0 < w) (heta : 0 < eta) (hkap : kappa < 0) :
    w < ricciFlowLengthUpdate w eta kappa := by
  unfold ricciFlowLengthUpdate
  have hneg : w * (eta * kappa) < 0 := mul_neg_of_pos_of_neg hw (mul_neg_of_pos_of_neg heta hkap)
  nlinarith

/-- #6 (Sreejith et al. 2016): Augmented Forman-Ricci curvature is negative iff `du + dv > 4 + 3 * tri`. -/
theorem augmentedForman_neg_bottleneck_iff (du dv tri : ℝ) :
    augmentedFormanCurv du dv tri < 0 ↔ 4 + 3 * tri < du + dv := by
  unfold augmentedFormanCurv
  constructor <;> intro h <;> linarith

/-- #7 (Sreejith et al. 2016): Adding shared niche triangles increases augmented Forman curvature by `3 * (t2 - t1)`. -/
theorem augmentedForman_triangle_shift (du dv t1 t2 : ℝ) :
    augmentedFormanCurv du dv t2 - augmentedFormanCurv du dv t1 = 3 * (t2 - t1) := by
  unfold augmentedFormanCurv
  ring

/-- #8 (Topping et al. ICLR 2022): Zero-triangle bridge edges with `du >= 2, dv >= 2` satisfy `balancedFormanTriPart <= 0`. -/
theorem balancedForman_zero_tri_nonpos {du dv dMin dMax : ℝ}
    (hdu : 2 ≤ du) (hdv : 2 ≤ dv) :
    balancedFormanTriPart du dv dMin dMax 0 ≤ 0 := by
  unfold balancedFormanTriPart
  have hdu_pos : 0 < du := by linarith
  have hdv_pos : 0 < dv := by linarith
  have h1 : 2 / du ≤ 1 := (div_le_one hdu_pos).mpr hdu
  have h2 : 2 / dv ≤ 1 := (div_le_one hdv_pos).mpr hdv
  simp only [mul_zero, zero_div, add_zero]
  linarith

/-- #9 (Hajij & Papamarkou 2022/2024): Discrete Hodge 1-Laplacian edge energy is nonnegative. -/
theorem hodge_edge_dirichlet_nonneg {ι : Type*} (E : Finset ι) (grad curl : ι → ℝ) :
    0 ≤ hodgeEdgeEnergy E grad curl := by
  unfold hodgeEdgeEnergy
  apply Finset.sum_nonneg
  intro e _
  have hg : 0 ≤ (grad e) ^ 2 := sq_nonneg (grad e)
  have hc : 0 ≤ (curl e) ^ 2 := sq_nonneg (curl e)
  linarith

/-- #10 (Hajij & Papamarkou 2022/2024): Discrete Hodge 1-energy vanishes iff gradient and curl vanish on every edge. -/
theorem hodge_harmonic_iff_grad_and_curl_zero {ι : Type*} (E : Finset ι) (grad curl : ι → ℝ) :
    hodgeEdgeEnergy E grad curl = 0 ↔ ∀ e ∈ E, grad e = 0 ∧ curl e = 0 := by
  unfold hodgeEdgeEnergy
  constructor
  · intro hsum e he
    have hterm_nonneg : ∀ x ∈ E, 0 ≤ (grad x) ^ 2 + (curl x) ^ 2 := by
      intro x _
      have hg : 0 ≤ (grad x) ^ 2 := sq_nonneg (grad x)
      have hc : 0 ≤ (curl x) ^ 2 := sq_nonneg (curl x)
      linarith
    have hzero : (grad e) ^ 2 + (curl e) ^ 2 = 0 :=
      (Finset.sum_eq_zero_iff_of_nonneg hterm_nonneg).mp hsum e he
    have hg : 0 ≤ (grad e) ^ 2 := sq_nonneg (grad e)
    have hc : 0 ≤ (curl e) ^ 2 := sq_nonneg (curl e)
    have hg0 : (grad e) ^ 2 = 0 := by linarith
    have hc0 : (curl e) ^ 2 = 0 := by linarith
    exact ⟨sq_eq_zero_iff.mp hg0, sq_eq_zero_iff.mp hc0⟩
  · intro hall
    apply Finset.sum_eq_zero
    intro e he
    rcases hall e he with ⟨hg, hc⟩
    simp [hg, hc]

/-- #11 (Loiseaux, Carriere & Blumberg 2023): Exact 2D grid Mobius reconstruction identity. -/
theorem mobius_2d_exact_cell_identity (r00 r10 r01 r11 : ℝ) :
    r10 + r01 - r00 + mobius2DCell r00 r10 r01 r11 = r11 := by
  unfold mobius2DCell
  ring

/-- #12 (Cohn-Kumar-Viazovska 2022 / A2 lattice excess): If every interior spot meets or exceeds
    the A2 reference Riesz energy `eA2`, total A2 Riesz defect excess over `S` is nonnegative. -/
theorem a2_riesz_total_excess_nonneg {ι : Type*} (S : Finset ι) (eLoc : ι → ℝ) (eA2 : ℝ)
    (hmin : ∀ i ∈ S, eA2 ≤ eLoc i) :
    0 ≤ ∑ i ∈ S, (eLoc i - eA2) := by
  apply Finset.sum_nonneg
  intro i hi
  have h := hmin i hi
  linarith

end OrganonBio.DiscreteRicciAndHodgePrimitives
