import Threes.Bounds
import Threes.Conservation
namespace Threes.V71Risk

/-- The failure numerator may be rounded down at each random node, including
when its exact descendants have a different common denominator. -/
theorem floor_lower (s n d m : Nat) (h : s*d ≤ m*n) (hn : 0 < n) :
    (s/n)*d ≤ m := by
  have h1 := Nat.mul_le_mul_right d (Nat.div_mul_le_self s n)
  have h2 : ((s/n)*d)*n ≤ m*n := by
    calc
      _ = (s/n*n)*d := by ac_rfl
      _ ≤ s*d := h1
      _ ≤ m*n := h
  exact Nat.le_of_mul_le_mul_right h2 hn

/-- A window has three possible actual ranks, and choosing its direction must
precede seeing the actual rank. An unavoidable death on one rank adds the
smallest unused failure allowance across the window. -/
theorem missed_window (u x y z a b c : Nat)
    (hx : x ≤ u) (hy : y ≤ u) (hz : z ≤ u)
    (ha : x ≤ a) (hb : y ≤ b) (hc : z ≤ c)
    (miss : a = u ∨ b = u ∨ c = u) :
    x+y+z+(u-max x (max y z)) ≤ a+b+c := by
  rcases miss with m|m|m <;> omega

/-- At an unused bonus slot, averaging over the remaining hidden alternatives
is legitimate even when the two conditional failure rates differ. -/
theorem slot_average {u p bonus normal den actual : Nat} (pos : p < u)
    (h : (bonus + (u-p-1)*normal)*den ≤ actual*(u-p)) :
    ((bonus+(u-p-1)*normal)/(u-p))*den ≤ actual :=
  floor_lower _ _ _ _ h (by omega)

/-- Combine the entry classes and games that have already lost. All masses are
counts at one horizon, not independently sampled estimates. -/
theorem entry_total {u failure early classes : Nat} (hf : failure ≤ u)
    (total loss : Nat → Nat) (perClass : ∀ i < classes, failure * total i ≤ u * loss i) :
    failure * (early + sumTickets total classes) ≤ u * (early + sumTickets loss classes) := by
  have h := sum_mono classes perClass
  rw [← mul_sum, ← mul_sum] at h
  have := Nat.mul_le_mul_right early hf
  simp only [Nat.mul_add]
  omega

/-- Concrete caution for an attempted pointwise lift of the material DP.
This 15-tile board can survive an ordinary 2 and cross the abstract target. -/
def edgeBoard : Board := [0,1,1,1,3,6,12,24,48,96,192,384,768,1536,3072,6144]
def afterTwo := (slide edgeBoard .left).board.set 3 2

theorem ordinary_can_cross :
    min (Conservation.tally Conservation.red edgeBoard) (Conservation.tally Conservation.blue edgeBoard) = 3*4095 ∧
    (slide edgeBoard .left).entries = [3] ∧
    min (Conservation.tally Conservation.red afterTwo) (Conservation.tally Conservation.blue afterTwo) = 3*4096 ∧
    (slide afterTwo .right).entries ≠ [] := by decide +kernel

end Threes.V71Risk
