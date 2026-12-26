import Threes.V71Numeric
import Threes.V71Transfer

namespace Threes.V71

/-- The table calculation and transfer theorem compose. The game-specific
refinement remains an explicit premise of this theorem. -/
theorem upper_if_refines : RefinesGame → UpperBound 998914632 1000000000 := by
  intro refines
  apply upper_of_refinement refines <;> rw [computedSummary] <;> decide

end Threes.V71
