import Threes.V71
import Threes.V71Risk

namespace Threes.V71

/-- An integer partition of the actual tapes at one public policy and horizon.
Tapes lost or unfinished before an entry contribute to earlyMiss. For every
other class its number of wins and total mass must be supplied. -/
structure EntryPartition (π : Policy) (n : Nat) where
  groups : Nat
  earlyMiss : Nat
  total : Nat → Nat
  wins : Nat → Nat
  cover : earlyMiss + sumTickets total groups = tapeCount n
  countWins : sumTickets wins groups = winningTapes π n
  included : ∀ i < groups, wins i ≤ total i
  failure : ∀ i < groups, compute.least * total i ≤ unit * (total i - wins i)

/-- Exactly the remaining probabilistic refinement obligation. A construction
must work for every policy, including policies with unbounded public memory. -/
def RefinesGame := ∀ π n, Nonempty (EntryPartition π n)

private theorem entry_win_bound {x v w : Nat} (hx : x ≤ unit) (hw : w ≤ v)
    (h : x*v ≤ unit*(v-w)) : unit*w ≤ (unit-x)*v := by
  rw [Nat.mul_sub] at h
  have hv := Nat.mul_le_mul_left unit hw
  have h' := Nat.mul_le_mul_right v hx
  rw [Nat.sub_mul]
  omega

theorem upper_of_refinement (refines : RefinesGame) (lower : 1085368 ≤ compute.least)
    (cap : compute.least ≤ unit) : UpperBound 998914632 1000000000 := by
  refine ⟨by decide,fun π n => ?_⟩
  obtain ⟨c⟩ := refines π n
  have point i (hi : i < c.groups) :=
    entry_win_bound cap (c.included i hi) (c.failure i hi)
  have aggregate := sum_mono c.groups point
  rw [← mul_sum, ← mul_sum, c.countWins] at aggregate
  have scale : unit-compute.least ≤ 998914632 := by unfold unit; omega
  have total : sumTickets c.total c.groups ≤ tapeCount n := by rw [← c.cover]; omega
  exact Nat.le_trans aggregate (Nat.mul_le_mul scale total)

end Threes.V71
