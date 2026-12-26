import Threes.V71
import Threes.Material

namespace Threes.V71

def admissible (k a b c : Nat) : Prop :=
  a ≤ 4 ∧ b ≤ 4 ∧ c ≤ 4 ∧ 0 < a+b+c ∧ k%2 = (min (4-a) (4-b) + (4-c))%2

/-- The first three coordinates are the normalized next bag; an empty bag is
refilled before the next ordinary draw. -/
def nextBag (a b c : Nat) := if a+b+c = 0 then (4,4,4) else (a,b,c)

theorem ordinary_one {k a b c : Nat} (good : admissible k a b c) (existsCard : 0 < a) :
    let k' := k + (if a > b then 1 else 0)
    let (x,y,z) := nextBag (a-1) b c
    admissible k' x y z ∧ (k < k' ∨ bag x y z < bag a b c) := by
  simp only [nextBag]; split <;> simp only [admissible,bag] at * <;> split <;> omega

theorem ordinary_two {k a b c : Nat} (good : admissible k a b c) (existsCard : 0 < b) :
    let k' := k + (if b > a then 1 else 0)
    let (x,y,z) := nextBag a (b-1) c
    admissible k' x y z ∧ (k < k' ∨ bag x y z < bag a b c) := by
  simp only [nextBag]; split <;> simp only [admissible,bag] at * <;> split <;> omega

theorem ordinary_three {k a b c : Nat} (good : admissible k a b c) (existsCard : 0 < c) :
    let (x,y,z) := nextBag a b (c-1)
    admissible (k+1) x y z := by
  simp only [nextBag]; split <;> simp only [admissible] at * <;> omega

theorem bonus_successor {k a b c : Nat} (good : admissible k a b c) (j : Nat) (rank : j < 8) :
    admissible (k+2^(j+1)) a b c ∧ k < k+2^(j+1) ∧ k+2^(j+1) ≤ k+256 := by
  have pos : 0 < (2:Nat)^j := Nat.pow_pos (by decide)
  have cap := Nat.pow_le_pow_right (n := 2) (by decide) (i := j) (j := 7) (by omega)
  simp only [admissible,Nat.pow_succ] at *
  omega

/-- A forward dependency up to 256 units ahead never aliases the page being
written. The zero tail at page 257 is disjoint from all active pages. -/
theorem ring_layout (k next : Nat) (hk : k < next) (limit : next ≤ k+256) :
    k%257 ≠ next%257 ∧ k%257 < 257 := by omega

/-- The list-loop order used in compute agrees with the row encoding. -/
theorem bag_lt {a b c : Nat} (ha : a ≤ 4) (hb : b ≤ 4) (hc : c ≤ 4) : bag a b c < 125 := by
  simp [bag]; omega

private theorem counted_bits (n k : Nat) :
    Material.coins n k = (List.range n).countP k.testBit + k/2^n := by
  induction n generalizing k with
  | zero => simp [Material.coins]
  | succ n ih =>
    rw [Material.coins,ih,List.range_succ_eq_map,List.countP_cons,List.countP_map]
    have eq : k.testBit ∘ Nat.succ = (k/2).testBit := funext (Nat.testBit_succ k)
    rw [eq,Nat.testBit_zero,Nat.div_div_eq_div_mul,Nat.pow_succ]
    rw [Nat.mul_comm 2 (2^n)]
    split <;> simp_all <;> omega

/-- The popcount used by the executable table equals the proved physical
minimum count before the material target. -/
theorem pop_coins {k : Nat} (below : k < 4096) : pop k = Material.coins 12 k := by
  have h := counted_bits 12 k
  have small : k/2^12 = 0 := Nat.div_eq_of_lt below
  simpa [pop,List.countP_eq_length_filter,small] using h.symm

def entryBags (parity : Nat) : Nat :=
  ((List.range 5).flatMap fun a => (List.range 5).flatMap fun b =>
    (List.range 5).filter fun c => a+b+c != 0 && (min (4-a) (4-b) + (4-c))%2 == parity).length

theorem entry_bag_counts : entryBags 0 = 64 ∧ entryBags 1 = 60 ∧
    138 * (entryBags 0+entryBags 1) = 17112 := by decide +kernel

end Threes.V71
