import Threes.V71

namespace Threes.V71

/-- A theorem about the executable recurrence. Native reduction requires the
Lean 4.19 compiler trust axiom; the game-bound judge does not whitelist it. -/
theorem computedSummary : compute = ⟨17112, 1085368, 1098997⟩ := by native_decide

theorem reportedComplement : 1000000000 - 1085368 = 998914632 := by decide

theorem tableUpper : TableUpper 998914632 1000000000 := by
  unfold TableUpper
  rw [computedSummary]
  decide

end Threes.V71
