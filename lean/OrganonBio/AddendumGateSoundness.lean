/-!
# OrganonBio.AddendumGateSoundness

Formal Lean 4 (v4.34.1) decision-arithmetic soundness lemmas for the December 2026
Organon Protocol Addendum (`protocol/ORGANON_PROTOCOL_ADDENDUM_2026-12.md`):
  - Rule A5: Fail-closed launcher gate on hash mismatch or memory-floor breach.
  - Rule A6: Validation-gated weak-prior shrinkage weight bounds (`0 <= w <= den`).
  - Rule A10: Runtime dynamic-simulation invariant check flagging solver error on boundary or velocity violation.

Standard axioms only (`propext`, `Classical.choice`, `Quot.sound`); complete constructive proofs.
-/

namespace OrganonBio.AddendumGateSoundness

/-- Binary launcher verdict for Rule A5. -/
inductive LauncherVerdict where
  | Admitted
  | Rejected
deriving DecidableEq, Repr

/-- Fail-closed Rule A5 preflight decision. -/
def a5LauncherGate (hashMatches : Bool) (freeMemMiB floorMiB : Nat) : LauncherVerdict :=
  if hashMatches && decide (floorMiB <= freeMemMiB) then
    LauncherVerdict.Admitted
  else
    LauncherVerdict.Rejected

/-- Rational numerator of validation-gated blend weight `w* = gatedWeight num den / den` (Rule A6). -/
def gatedWeight (num den : Int) : Int :=
  if den <= 0 || num <= 0 then
    0
  else if den <= num then
    den
  else
    num

/-- Runtime trajectory check verdict for Rule A10. -/
inductive SimVerdict where
  | Ok
  | SolverError
deriving DecidableEq, Repr

/-- Rule A10 fail-closed runtime invariant gate. -/
def a10RuntimeGate (boundaryOk velocityOk steadyOk : Bool) : SimVerdict :=
  if boundaryOk && velocityOk && steadyOk then
    SimVerdict.Ok
  else
    SimVerdict.SolverError

/-- Rule A5: Hash mismatch always rejects launch (amendment required). -/
theorem a5_hash_mismatch_rejects (freeMem floorMem : Nat) :
    a5LauncherGate false freeMem floorMem = LauncherVerdict.Rejected := by
  simp [a5LauncherGate]

/-- Rule A5: Memory-floor breach always rejects launch without resume. -/
theorem a5_memory_breach_rejects (hashOk : Bool) (freeMem floorMem : Nat)
    (h : freeMem < floorMem) :
    a5LauncherGate hashOk freeMem floorMem = LauncherVerdict.Rejected := by
  have hnot : ¬ (floorMem <= freeMem) := Nat.not_le.mpr h
  simp [a5LauncherGate, hnot]

/-- Rule A5: Admission implies both pinned hash match and preserved memory floor. -/
theorem a5_admitted_sound (hashOk : Bool) (freeMem floorMem : Nat)
    (h : a5LauncherGate hashOk freeMem floorMem = LauncherVerdict.Admitted) :
    hashOk = true ∧ floorMem <= freeMem := by
  unfold a5LauncherGate at h
  split at h
  · rename_i hc
    simp only [Bool.and_eq_true, decide_eq_true_eq] at hc
    exact hc
  · cases h

/-- Rule A6: Validation-gated weight stays strictly inside `[0, den]` whenever `den > 0`. -/
theorem a6_gatedWeight_in_unit_interval (num den : Int) (hd : 0 < den) :
    0 <= gatedWeight num den ∧ gatedWeight num den <= den := by
  unfold gatedWeight
  have hden_not_le : ¬ (den <= 0) := Int.not_le.mpr hd
  by_cases hnum : num <= 0
  · simp [hden_not_le, hnum, Int.le_of_lt hd]
  · have hnum_pos : 0 < num := Int.lt_of_not_ge hnum
    by_cases hcap : den <= num
    · simp [hden_not_le, hnum, hcap, Int.le_of_lt hd]
    · have hlt : num < den := Int.lt_of_not_ge hcap
      simp [hden_not_le, hnum, hcap, Int.le_of_lt hnum_pos, Int.le_of_lt hlt]

/-- Rule A6: Non-positive numerator yields exact zero prior weight (cannot do harm). -/
theorem a6_nonpositive_clamps_to_zero (num den : Int) (h : num <= 0) :
    gatedWeight num den = 0 := by
  simp [gatedWeight, h]

/-- Rule A10: Any boundary violation flags `SolverError`, never `Ok`. -/
theorem a10_boundary_violation_flags_solver (v s : Bool) :
    a10RuntimeGate false v s = SimVerdict.SolverError := by
  simp [a10RuntimeGate]

/-- Rule A10: Any velocity-bound violation flags `SolverError`, never `Ok`. -/
theorem a10_velocity_violation_flags_solver (b s : Bool) :
    a10RuntimeGate b false s = SimVerdict.SolverError := by
  simp [a10RuntimeGate]

/-- Rule A10: `Ok` verdict certifies all three runtime checks passed simultaneously. -/
theorem a10_ok_implies_all_checks (b v s : Bool)
    (h : a10RuntimeGate b v s = SimVerdict.Ok) :
    b = true ∧ v = true ∧ s = true := by
  unfold a10RuntimeGate at h
  split at h
  · rename_i hc
    simp only [Bool.and_eq_true] at hc
    exact ⟨hc.1.1, hc.1.2, hc.2⟩
  · cases h

end OrganonBio.AddendumGateSoundness
