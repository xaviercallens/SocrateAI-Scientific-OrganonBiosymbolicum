import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import Mathlib.Data.Rat.Defs
import Mathlib.Algebra.Order.Field.Rat

/-!
# Decision Arithmetic Behind the Ten Research Directions of the Organon Paper (Section 8)

OrganonBio module written for paper v1.1.0 (not inherited from the 44-module lineage).

**Scope statement (read first).**
This file checks *arithmetic of decision rules over `ℚ`*, nothing more.
1. A generic part (`interval_*`, `exclusion_*`, `empRankP`, `rank_*`, `allCaughtProb`, `miss_rate_*`,
   `passesOwnerRule`) states, for any rational numbers, what an interval, a rank among random sets,
   a run of caught planted defects or a registered threshold lets one conclude. These are proofs.
2. A specific part (`d01_` to `d10_`) restates, as rational comparisons, numbers that a registered test
   printed in a log of the non-public source repository (see `paper/data/directions_evidence.psv`: log,
   line, SHA-256 of the log, source commit). The kernel checks that the comparison holds.
   **It does not check that the number printed in the log is right.** That stays computed-and-audited
   by AI agents, not read by a person. No biological or clinical statement is proved here.

Every comparison is closed by `decide +kernel` (kernel evaluation of rational literals; it uses nothing
beyond the three standard foundations that `#print axioms` reports for every theorem here) or by
`linarith`.

## Public Definitions (3)
`empRankP`, `allCaughtProb`, `passesOwnerRule`

## Public Theorems (37: 12 generic, 25 specific)
- Generic (12): `interval_excludes_upward`, `interval_excludes_downward`, `exclusion_upward_closed`,
  `exclusion_downward_closed`, `rank_p_in_unit`, `rank_monotone`, `rank_ge_11_not_significant`,
  `rank_le_10_significant`, `min_attainable_p`, `miss_rate_excluded`, `all_caught_prob_zero_misses`,
  `nonpositive_estimate_fails`
- Specific (25): `d01_*` to `d10_*`, one to five per direction (ten directions of paper Section 8)
-/

namespace OrganonBio.DirectionEvidence

/-! ### Generic decision rules -/

/-- Empirical rank p-value `rank / (nullSize + 1)` of one observed value among `nullSize` random draws
(rank 1 = largest). -/
def empRankP (rank nullSize : ℕ) : ℚ := (rank : ℚ) / ((nullSize : ℚ) + 1)

/-- Probability that every one of `n` independent planted defects is caught when each is missed with
probability `m`. -/
def allCaughtProb (m : ℚ) (n : ℕ) : ℚ := (1 - m) ^ n

/-- The rule the owner fixed for perturbation models: pass only if the lower limit of the interval of
"model minus mean shift" lies above zero. -/
def passesOwnerRule (lowerLimit : ℚ) : Prop := 0 < lowerLimit

/-- An interval with upper limit `u` below a bar `b` excludes every effect at or above the bar. -/
theorem interval_excludes_upward (u b θ : ℚ) (hu : u < b) (hθ : b ≤ θ) : ¬ θ ≤ u := by
  intro h
  linarith

/-- An interval with lower limit `l` above a bar `b` excludes every effect at or below the bar. -/
theorem interval_excludes_downward (l b θ : ℚ) (hl : b < l) (hθ : θ ≤ b) : ¬ l ≤ θ := by
  intro h
  linarith

/-- Exclusion curve, upper side: if effects at or above `b` are excluded by upper limit `u < b`, so are
effects at or above any larger bar `b'`. -/
theorem exclusion_upward_closed (u b b' : ℚ) (hu : u < b) (hb : b ≤ b') : u < b' := by
  linarith

/-- Exclusion curve, lower side: the mirror statement for a lower limit `l` above a bar `b`. -/
theorem exclusion_downward_closed (l b b' : ℚ) (hl : b < l) (hb : b' ≤ b) : b' < l := by
  linarith

/-- An empirical p-value is nonnegative and at most `1` when the rank lies in `1 .. nullSize + 1`. -/
theorem rank_p_in_unit (rank nullSize : ℕ) (h1 : 1 ≤ rank) (h2 : rank ≤ nullSize + 1) :
    0 < empRankP rank nullSize ∧ empRankP rank nullSize ≤ 1 := by
  unfold empRankP
  have hr : (1 : ℚ) ≤ (rank : ℚ) := by exact_mod_cast h1
  have hr2 : (rank : ℚ) ≤ (nullSize : ℚ) + 1 := by exact_mod_cast h2
  have hpos : (0 : ℚ) < (nullSize : ℚ) + 1 := by positivity
  constructor
  · exact div_pos (by linarith) hpos
  · rw [div_le_one hpos]
    exact hr2

/-- A worse rank never gives a smaller p-value. -/
theorem rank_monotone (r r' nullSize : ℕ) (h : r ≤ r') : empRankP r nullSize ≤ empRankP r' nullSize := by
  unfold empRankP
  have hr : (r : ℚ) ≤ (r' : ℚ) := by exact_mod_cast h
  have hpos : (0 : ℚ) < (nullSize : ℚ) + 1 := by positivity
  exact div_le_div_of_nonneg_right hr hpos.le

/-- With `200` random sets, rank `11` or worse is not below `0.05`. -/
theorem rank_ge_11_not_significant (r : ℕ) (h : 11 ≤ r) : (1 : ℚ) / 20 < empRankP r 200 := by
  unfold empRankP
  have hr : (11 : ℚ) ≤ (r : ℚ) := by exact_mod_cast h
  have hpos : (0 : ℚ) < ((200 : ℕ) : ℚ) + 1 := by positivity
  rw [lt_div_iff₀ hpos]
  push_cast
  linarith

/-- With `200` random sets, rank `10` or better is below `0.05`. -/
theorem rank_le_10_significant (r : ℕ) (h : r ≤ 10) : empRankP r 200 < 1 / 20 := by
  unfold empRankP
  have hr : (r : ℚ) ≤ 10 := by exact_mod_cast h
  have hpos : (0 : ℚ) < ((200 : ℕ) : ℚ) + 1 := by positivity
  rw [div_lt_iff₀ hpos]
  push_cast
  linarith

/-- The smallest p-value `200` random sets can give is `1 / 201`. -/
theorem min_attainable_p : empRankP 1 200 = 1 / 201 := by
  unfold empRankP
  push_cast
  norm_cast

/-- Zero misses among `n` planted defects has probability at most `(1 - m)^n` when the true miss rate is
at least `m`; here the case that matters for a design: `150` defects, miss rate `2 %` or more, the chance
of a clean run is below `5 %`. -/
theorem miss_rate_excluded (m : ℚ) (hm : 2 / 100 ≤ m) (hm1 : m ≤ 1) :
    allCaughtProb m 150 < 1 / 20 := by
  unfold allCaughtProb
  have h0 : (0 : ℚ) ≤ 1 - m := by linarith
  have h1 : 1 - m ≤ 98 / 100 := by linarith
  have h2 : (1 - m) ^ 150 ≤ ((98 : ℚ) / 100) ^ 150 := pow_le_pow_left₀ h0 h1 150
  have h3 : ((98 : ℚ) / 100) ^ 150 < 1 / 20 := by decide +kernel
  exact lt_of_le_of_lt h2 h3

/-- With no miss at all the clean run has probability `1`. -/
theorem all_caught_prob_zero_misses (n : ℕ) : allCaughtProb 0 n = 1 := by
  unfold allCaughtProb
  simp

/-- A point estimate at or below zero cannot pass the owner's rule, whatever the interval: the lower limit
of a valid interval is at most the point estimate. -/
theorem nonpositive_estimate_fails (lower est : ℚ) (hle : lower ≤ est) (hest : est ≤ 0) :
    ¬ passesOwnerRule lower := by
  unfold passesOwnerRule
  intro h
  linarith

/-! ### Direction 1: very low (and very high) lymphocyte counts, test E42 -/

/-- E42 `P1`: rate ratio of cancer death for a count under `1.1`: `1.59 [1.21, 2.10]`; lower limit above `1`. -/
theorem d01_low_tail_lower_above_one : (1 : ℚ) < 121 / 100 := by decide +kernel

/-- The published point estimate `1.67` lies inside the interval recomputed in E42. -/
theorem d01_published_inside : (121 : ℚ) / 100 ≤ 167 / 100 ∧ (167 : ℚ) / 100 ≤ 210 / 100 := by
  constructor <;> decide +kernel

/-- Count `3.8` or more: `1.68 [1.22, 2.32]`: the high tail is elevated too (not only the low tail). -/
theorem d01_high_tail_lower_above_one : (1 : ℚ) < 122 / 100 := by decide +kernel

/-- Band `1.5-1.9`: `0.96 [0.83, 1.12]` contains `1` (no excess inside the normal range). -/
theorem d01_mid_band_contains_one : (83 : ℚ) / 100 < 1 ∧ (1 : ℚ) < 112 / 100 := by
  constructor <;> decide +kernel

/-- Cancer minus other causes, on the log scale: `-0.115 [-0.419, +0.189]` contains `0`: the excess is not
shown to be specific to cancer. -/
theorem d01_cancer_minus_other_contains_zero : (-419 : ℚ) / 1000 < 0 ∧ (0 : ℚ) < 189 / 1000 := by
  constructor <;> decide +kernel

/-! ### Direction 2: environmental exposures and antibody-specific immune function, test E44 -/

/-- E44 `C1`: rubella titre per doubling of summed PFAS: `-8.8 % [-12.3, -5.1]`; upper limit below `0`. -/
theorem d02_rubella_upper_below_zero : (-51 : ℚ) / 10 < 0 := by decide +kernel

/-- The interval is ordered as printed. -/
theorem d02_rubella_interval_ordered : (-123 : ℚ) / 10 < -88 / 10 ∧ (-88 : ℚ) / 10 < -51 / 10 := by
  constructor <;> decide +kernel

/-- E44 `C2`: hepatitis B antibody, one-sided `p = 0.9419`, not below `0.05`: the registered prediction is
refuted. -/
theorem d02_hepb_p_not_below_alpha : ¬ ((9419 : ℚ) / 10000 < 5 / 100) := by decide +kernel

/-! ### Direction 3: tobacco recorded by methylation, tests E5 and E6 -/

/-- Hazard ratios per standard deviation of GrimAge2 acceleration, in the order they were adjusted:
`1.482` (alone), `1.337` (declared tobacco and cotinine), `1.068` (also the pack-years estimate). -/
theorem d03_hazard_ratio_chain :
    (1068 : ℚ) / 1000 < 1337 / 1000 ∧ (1337 : ℚ) / 1000 < 1482 / 1000 := by
  constructor <;> decide +kernel

/-- E6 `N3`: `1.068 [0.847, 1.345]` contains `1`. -/
theorem d03_adjusted_interval_contains_one : (847 : ℚ) / 1000 < 1 ∧ (1 : ℚ) < 1345 / 1000 := by
  constructor <;> decide +kernel

/-- E5 `M3`: `1.482 [1.316, 1.668]` has its lower limit above `1` (the unadjusted link is there). -/
theorem d03_unadjusted_lower_above_one : (1 : ℚ) < 1316 / 1000 := by decide +kernel

/-! ### Direction 4: not spending a cohort on T-cell layout topology, test E50 -/

/-- E50 `D2`: `HR 0.987 [0.870, 1.119]`; the upper limit lies below the registered effect of `1.15`. -/
theorem d04_upper_below_bar : (1119 : ℚ) / 1000 < 115 / 100 := by decide +kernel

/-- Hence an effect of `HR 1.25` per standard deviation (the effect used for the power gate) is excluded. -/
theorem d04_hr_125_excluded : ¬ ((125 : ℚ) / 100 ≤ 1119 / 1000) :=
  interval_excludes_upward (1119 / 1000) (115 / 100) (125 / 100) (by decide +kernel) (by decide +kernel)

/-- E50 `LR`: likelihood ratio `0.04` against the bar `3.84`. -/
theorem d04_lr_below_bar : (4 : ℚ) / 100 < 384 / 100 := by decide +kernel

/-! ### Direction 5: curated gene axes against random gene sets, packages D150 and D152 -/

/-- Seven curated axes under per-cohort scaling: ranks among `200` random sets and the curated axis
(`88, 166, 97, 123, 151, 63` for D136 to D149; `65` for the Hippo axis). None is `10` or better. -/
theorem d05_seven_axes_not_significant :
    ∀ r ∈ [88, 166, 97, 123, 151, 63, 65], (1 : ℚ) / 20 < empRankP r 200 := by
  intro r hr
  apply rank_ge_11_not_significant
  revert r
  decide +kernel

/-- The best rank under within-sample scaling is the Hippo axis at `11`: `p = 11/201`, not below `0.05`. -/
theorem d05_hippo_rank_11 : (1 : ℚ) / 20 < empRankP 11 200 := rank_ge_11_not_significant 11 (by decide +kernel)

/-- With `200` random sets the smallest p-value (`1/201`) is below `0.05 / 7`: seven axes can be
corrected for, but not many more by this null alone. -/
theorem d05_resolution_for_seven : (1 : ℚ) / 201 < (1 / 20) / 7 := by decide +kernel

/-! ### Direction 6: platform-invariant transfer scoring, package D150 -/

/-- After recalibrating on `20` target samples the median `R²` is still negative for every one of the six
axes (`-0.084523, -0.119437, -0.122512, -0.115352, -0.075509, -0.106143`). -/
theorem d06_recalibrated_r2_all_negative :
    ∀ x ∈ [(-84523 : ℚ) / 1000000, -119437 / 1000000, -122512 / 1000000, -115352 / 1000000,
        -75509 / 1000000, -106143 / 1000000], x < 0 := by
  decide +kernel

/-! ### Direction 7: intervals against the no-model band, package D151 -/

/-- `M22` on `12` fresh drugs: Winkler gain with `q = 0.07292`, not below `0.05`; the pre-committed `M14`
has `q = 0.15430`. -/
theorem d07_q_values_not_below_alpha :
    ¬ ((7292 : ℚ) / 100000 < 5 / 100) ∧ ¬ ((15430 : ℚ) / 100000 < 5 / 100) := by
  constructor <;> decide +kernel

/-- `M22` covers more than `M2` (`0.9234` against `0.9035`) and is wider relative to the no-model band
(`0.9699` against `0.9585`), so part of its Winkler gain is a coverage gain; both bands are under `1`. -/
theorem d07_m22_covers_more_and_is_wider :
    (9035 : ℚ) / 10000 < 9234 / 10000 ∧ (9585 : ℚ) / 10000 < 9699 / 10000 ∧ (9699 : ℚ) / 10000 < 1 := by
  refine ⟨?_, ?_, ?_⟩ <;> decide +kernel

/-! ### Direction 8: perturbation models against the mean shift, rule fixed by the owner -/

/-- First run (branch awaiting owner review, not merged): model minus mean shift gave `-0.004`. Any lower
limit of a valid interval is at most that, so by `nonpositive_estimate_fails` the run cannot pass the
owner's rule, whatever its interval. -/
theorem d08_first_run_fails (lower : ℚ) (h : lower ≤ -4 / 1000) : ¬ passesOwnerRule lower :=
  nonpositive_estimate_fails lower (-4 / 1000) h (by decide +kernel)

/-! ### Direction 9: measuring the loop with planted defects -/

/-- Earlier planted-fault runs, pooled: `57` of `59` and `88` of `91` caught, `145` of `150`. -/
theorem d09_pooled_detection : ((57 : ℚ) + 88) / (59 + 91) = 29 / 30 := by decide +kernel

/-- A design: `150` planted defects, none missed, excludes a miss rate of `2 %` or more at one-sided `5 %`. -/
theorem d09_clean_run_excludes_two_percent (m : ℚ) (hm : 2 / 100 ≤ m) (hm1 : m ≤ 1) :
    allCaughtProb m 150 < 1 / 20 := miss_rate_excluded m hm hm1

/-! ### Direction 10: exclusion curves, test E46 -/

/-- E46: ratio of odds ratios `1.058 [0.950, 1.178]`; the anchored contrast `0.84` and half of it `0.917`
both lie below the lower limit, hence are excluded. -/
theorem d10_contrasts_excluded : (84 : ℚ) / 100 < 950 / 1000 ∧ (917 : ℚ) / 1000 < 950 / 1000 := by
  constructor <;> decide +kernel

/-- By `exclusion_downward_closed` every contrast at or below `0.917` is excluded as well: one number
(the lower limit) gives the whole exclusion curve. -/
theorem d10_curve_below_half (b' : ℚ) (h : b' ≤ 917 / 1000) : b' < 950 / 1000 :=
  exclusion_downward_closed (950 / 1000) (917 / 1000) b' (by decide +kernel) h

end OrganonBio.DirectionEvidence
