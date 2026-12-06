import Mathlib.Tactic.Linarith
import Mathlib.Algebra.Order.Field.Rat

/-!
# A Dedication, Checked by the Kernel

OrganonBio module written for paper v1.1.0 (not inherited from the 44-module lineage).

For LIA, KAL, ALEXIS, AURE and ILENE, of the families CALLENS and MAURIN.
In memory of our grandparents who died of cancer, and with thanks to our grandfather Maurin,
a physician, whose example inspires this work.

The three statements below are elementary facts about rational numbers. They prove nothing about
biology or medicine. They are here because a proof assistant accepts only what is true, and these
are things we hold to be true: what each of us brings adds up; time given to one thing is not lost,
it is somewhere else; and acting on what depends on us never leaves us worse off than not acting.

## Public Definitions (0)

## Public Theorems (3)
`callens_maurin_together`, `time_given_is_not_lost`, `stoic_act_on_what_depends_on_us`
-/

namespace OrganonBio.Dedication

/-- What each of us brings, when none of it is negative, adds up to at least what any one brings alone
(stated for LIA; the same holds for each name by symmetry). -/
theorem callens_maurin_together (LIA KAL ALEXIS AURE ILENE : ℚ)
    (hKAL : 0 ≤ KAL) (hALEXIS : 0 ≤ ALEXIS) (hAURE : 0 ≤ AURE) (hILENE : 0 ≤ ILENE) :
    LIA ≤ LIA + KAL + ALEXIS + AURE + ILENE := by
  linarith

/-- A day is shared between science and family: the time given to one is exactly what the other is
owed, and nothing of the day is lost. -/
theorem time_given_is_not_lost (day science family : ℚ) (h : day = science + family) :
    family = day - science ∧ science + family = day := by
  constructor <;> linarith

/-- The Stoic rule: some things do not depend on us (`given`), some do (`effort`, never negative).
Acting on what depends on us never leaves us below what was given. -/
theorem stoic_act_on_what_depends_on_us (given effort : ℚ) (h : 0 ≤ effort) :
    given ≤ given + effort := by
  linarith

end OrganonBio.Dedication
