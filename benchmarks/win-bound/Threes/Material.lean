import Threes.Game

namespace Threes.Material

/-- Number of tiles needed after arbitrary merging, with the largest allowed
tile worth 2^n units of 3. Above the cap equal tiles stay separate. -/
def coins : Nat → Nat → Nat
  | 0, k => k
  | n+1, k => k % 2 + coins n (k / 2)

theorem coins_zero (n : Nat) : coins n 0 = 0 := by
  induction n with
  | zero => rfl
  | succ n ih => simp [coins, ih]

theorem add_unit (n k : Nat) : coins n (k+1) ≤ coins n k + 1 := by
  induction n generalizing k with
  | zero => simp [coins]
  | succ n ih =>
    simp only [coins]
    rcases Nat.mod_two_eq_zero_or_one k with h | h
    · have a : (k+1)/2 = k/2 := by omega
      rw [a]; omega
    · have a : (k+1)/2 = k/2 + 1 := by omega
      rw [a]
      have := ih (k/2)
      omega

theorem add_power {n i : Nat} (h : i ≤ n) (k : Nat) :
    coins n (k+2^i) ≤ coins n k + 1 := by
  induction i generalizing n k with
  | zero => simpa using add_unit n k
  | succ i ih =>
    cases n with
    | zero => omega
    | succ n =>
      simp only [coins, Nat.pow_succ]
      have e : (k+2^i*2)/2 = k/2+2^i := by omega
      have m : (k+2^i*2)%2 = k%2 := by omega
      rw [e,m]
      have := ih (n := n) (by omega) (k/2)
      omega

theorem coins_le (n k : Nat) : coins n k ≤ k := by
  induction k with
  | zero => simp [coins_zero]
  | succ k ih => exact Nat.le_trans (add_unit n k) (by omega)

structure Inventory where
  ones : Nat := 0
  twos : Nat := 0
  powers : List Nat := []
  deriving Repr

def inventory : Board → Inventory
  | [] => {}
  | r :: rs =>
    let rest := inventory rs
    match r with
    | 0 => rest
    | 1 => { rest with ones := rest.ones+1 }
    | 2 => { rest with twos := rest.twos+1 }
    | k+3 => { rest with powers := ((k+3)/3).log2 :: rest.powers }

def units (i : Inventory) := (i.powers.map (fun j => 2^j)).sum + min i.ones i.twos
def imbalance (i : Inventory) := i.ones-i.twos + (i.twos-i.ones)
def occupied (b : Board) := (b.filter (· != 0)).length

theorem count_tiles (b : Board) :
    (inventory b).ones + (inventory b).twos + (inventory b).powers.length = occupied b := by
  induction b with
  | nil => rfl
  | cons r rs ih =>
    cases r with
    | zero => simpa [inventory,occupied] using ih
    | succ r =>
      cases r with
      | zero => simp [inventory,occupied] at *; omega
      | succ r =>
        cases r with
        | zero => simp [inventory,occupied] at *; omega
        | succ r => simp [inventory,occupied] at *; omega

theorem list_capacity (n : Nat) (ranks : List Nat) (small : Nat)
    (bounded : ∀ i ∈ ranks, i ≤ n) :
    coins n ((ranks.map (fun j => 2^j)).sum + small) ≤ ranks.length + small := by
  induction ranks with
  | nil => simpa using coins_le n small
  | cons i tail ih =>
    have hi := add_power (bounded i (by simp)) ((tail.map (fun j => 2^j)).sum + small)
    have ht := ih (fun r hr => bounded r (by simp [hr]))
    simp only [List.map_cons,List.sum_cons,List.length_cons]
    rw [show 2^i + (tail.map (fun j => 2^j)).sum + small =
      ((tail.map (fun j => 2^j)).sum + small) + 2^i by omega]
    omega

/-- This physical capacity inequality holds even for tiles separated on the board. -/
theorem board_capacity (b : Board) (n : Nat) (h : ∀ j ∈ (inventory b).powers, j ≤ n) :
    coins n (units (inventory b)) + imbalance (inventory b) ≤ occupied b := by
  have hc := count_tiles b
  have hl := list_capacity n (inventory b).powers (min (inventory b).ones (inventory b).twos) h
  simp only [units, imbalance]
  omega

end Threes.Material

namespace Threes.Material

theorem coins_max {n k : Nat} (h : k < 2^n) :
    coins n k ≤ n ∧ (coins n k = n → k + 1 = 2^n) := by
  induction n generalizing k with
  | zero => simp at h; simp [h,coins]
  | succ n ih =>
    rw [Nat.pow_succ] at h ⊢
    have hh := ih (k := k/2) (by omega)
    simp only [coins]
    constructor
    · omega
    · intro eq
      have e : coins n (k/2) = n := by omega
      have := hh.2 e
      omega

theorem full_material {k d : Nat} (hk : k < 4096) (hd : d ≤ 4)
    (full : 16 ≤ coins 12 k + d) : k = 4095 ∧ d = 4 := by
  have h := coins_max (n := 12) (k := k) (by simpa using hk)
  have e : coins 12 k = 12 := by omega
  have := h.2 e
  simp at this
  omega

theorem gain_one (ones twos : Nat) :
    min (ones+1) twos = min ones twos + (if ones < twos then 1 else 0) := by
  split <;> omega

theorem gain_two (ones twos : Nat) :
    min ones (twos+1) = min ones twos + (if twos < ones then 1 else 0) := by
  split <;> omega

end Threes.Material
