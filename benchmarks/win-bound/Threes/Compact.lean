import Threes.Conservation
namespace Threes.Conservation
open Material

private def fuse (b : Board) (i j : Nat) : Board :=
  (b.set j (b[i]! + b[j]!)).set i 0

private theorem fuse_tally (w : Nat → Nat) (b : Board) {i j : Nat}
    (hi : i < b.length) (hj : j < b.length) (hne : i ≠ j) :
    tally w (fuse b i j) + w b[i]! + w b[j]! = tally w b + w (b[i]!+b[j]!) + w 0 := by
  let b' := b.set j (b[i]!+b[j]!)
  have hsrc : b'[i]! = b[i]! := by
    exact (getElem!_pos b' i (by simpa [b'] using hi)).trans
      ((List.getElem_set_ne hne.symm _).trans (getElem!_pos b i hi).symm)
  have a := set_tally w b j (b[i]!+b[j]!) hj
  have z := set_tally w b' i 0 (by simpa [b'] using hi)
  change tally w b' + _ = _ at a
  rw [hsrc] at z
  change tally w (b'.set i 0) + _ + _ = _
  omega

private def used (r : Nat) := if r = 0 then 0 else 1

private theorem merge_positive {x y : Nat} (h : canMerge x y = true) : x ≠ 0 ∧ y ≠ 0 := by
  simp [canMerge] at h
  rcases h with (h|h)|h <;> omega

private theorem used_tally (b : Board) : tally used b = occupied b := by
  induction b with
  | nil => rfl
  | cons r rs ih =>
    cases r <;> simp [tally,used,occupied] at * <;> omega

/-- A board occupying the minimum number of tiles for its two ledgers has
no mergeable pair anywhere, including non-neighbouring cells. -/
theorem minimal_has_no_pair (b : Board) {i j : Nat}
    (hi : i < b.length) (hj : j < b.length) (hne : i ≠ j)
    (ok : ∀ r ∈ b, TileOK r) (below : units (inventory b) < 4096)
    (minimal : occupied b = coins 12 (units (inventory b)) + imbalance (inventory b)) :
    canMerge b[i]! b[j]! = false := by
  apply Bool.eq_false_iff.mpr
  intro hc
  have movable : (b[j]! == 0 || canMerge b[i]! b[j]!) = true := by rw [hc, Bool.or_true]
  have v := merge_positive hc
  have q : b[i]!+b[j]! ≠ 0 := by omega
  have valid : ∀ r ∈ fuse b i j, TileOK r := by
    intro r hr
    rcases List.mem_or_eq_of_mem_set hr with rest | rfl
    · rcases List.mem_or_eq_of_mem_set rest with mem | rfl
      · exact ok _ mem
      · apply sum_ok _ _ movable
        · rw [getElem!_pos b i hi]; exact ok _ (List.getElem_mem _)
        · rw [getElem!_pos b j hj]; exact ok _ (List.getElem_mem _)
    · exact Or.inl (by decide)
  have keep (w : Nat → Nat) (hw : MergeAdditive w) : tally w (fuse b i j) = tally w b := by
    have h := fuse_tally w b hi hj hne
    rw [hw.1, hw.2 _ _ movable] at h
    omega
  have same := ledgers_determine_material _ _ valid ok (keep red red_additive) (keep blue blue_additive)
  have small : units (inventory (fuse b i j)) < 4096 := by omega
  have cap := board_capacity (fuse b i j) 12 (bounded_exponents _ small)
  rw [same.1,same.2] at cap
  have fewer := fuse_tally used b hi hj hne
  rw [used_tally, used_tally, show used b[i]! = 1 from if_neg v.1,
      show used b[j]! = 1 from if_neg v.2, show used (b[i]!+b[j]!) = 1 from if_neg q,
      show used 0 = 0 from rfl] at fewer
  omega

theorem fifteen_after_slide_has_no_pair (b : Board) (hb : b.length = 16)
    (ok : ∀ r ∈ b, TileOK r) (below : units (inventory b) < 4096)
    (fifteen : coins 12 (units (inventory b)) + imbalance (inventory b) = 15)
    (d : Dir) (legal : (slide b d).entries ≠ []) {i j : Nat}
    (hi : i < (slide b d).board.length) (hj : j < (slide b d).board.length) (hne : i ≠ j) :
    canMerge (slide b d).board[i]! (slide b d).board[j]! = false := by
  have hm := slide_material b hb ok d
  apply minimal_has_no_pair _ hi hj hne (slide_tiles b hb d ok)
  · omega
  · rw [hm.1,hm.2,fifteen]
    exact fifteen_after_slide b hb ok below fifteen d legal

end Threes.Conservation
