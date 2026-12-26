import Threes.Entries

namespace Threes.Deal
open Material Conservation

/-- Each color's ledger counts one unit per tile of that small color, and
the same number of units for both colors on a large tile. -/
def redUnits (b : Board) := (tally red b)/3
def blueUnits (b : Board) := (tally blue b)/3

theorem material_units (b : Board) (ok : ∀ r ∈ b, TileOK r) :
    units (inventory b) = min (redUnits b) (blueUnits b) := by
  have h := ledgers b ok
  dsimp only at h
  simp only [redUnits,blueUnits,h.1,h.2,Nat.mul_div_cancel_left _ (by decide : 0 < 3),units]
  omega

private theorem insert_tally (w : Nat → Nat) (zero : w 0 = 0) (b : Board) {i : Nat}
    (hi : i < b.length) (hole : b[i]! = 0) (card : Nat) :
    tally w (b.set i card) = tally w b + w card := by
  have h := set_tally w b i card hi
  simpa only [hole,zero,Nat.add_zero] using h

theorem insert_color_units (b : Board) (d : Dir) (hb : b.length = 16) (ok : ∀ r ∈ b, TileOK r)
    {e : Nat} (he : e ∈ (slide b d).entries) (card : Nat) :
    let after := (slide b d).board.set e card
    redUnits after = redUnits b + red card / 3 ∧ blueUnits after = blueUnits b + blue card / 3 := by
  have ⟨i,zero⟩ := (Entries.valid b d hb).2 e he
  have len := (slide_vacancy b hb d).1
  have hi : e < (slide b d).board.length := by omega
  have r := insert_tally red rfl _ hi zero card
  have z := insert_tally blue rfl _ hi zero card
  have h := ledgers b ok
  dsimp only at h
  simp only [redUnits,blueUnits,r,z,(slide_tally red red_additive b hb d).2,
    (slide_tally blue blue_additive b hb d).2,h.1,h.2]
  omega

theorem after_valid (b : Board) (d : Dir) (hb : b.length = 16) (ok : ∀ r ∈ b, TileOK r)
    (e card : Nat) (good : TileOK card) : ∀ r ∈ (slide b d).board.set e card, TileOK r := by
  intro r hr
  rcases List.mem_or_eq_of_mem_set hr with h|rfl
  · exact slide_tiles b hb d ok _ h
  · exact good

/-- All three ordinary transitions and all large bonus transitions of the V71
material process, for every real direction and every one of its entries. -/
theorem inserted_units (b : Board) (d : Dir) (hb : b.length = 16) (ok : ∀ r ∈ b, TileOK r)
    {e : Nat} (he : e ∈ (slide b d).entries) (card : Nat) (good : TileOK card) :
    let k := units (inventory b)
    units (inventory ((slide b d).board.set e card)) = k +
      (if card = 1 then (if redUnits b < blueUnits b then 1 else 0)
       else if card = 2 then (if blueUnits b < redUnits b then 1 else 0) else card/3) := by
  rw [material_units _ (after_valid b d hb ok e card good),material_units b ok]
  have h := insert_color_units b d hb ok he card
  dsimp only at h
  rw [h.1,h.2]
  by_cases low : card = 1
  · subst card; simp [red,blue]; split <;> omega
  · by_cases high : card = 2
    · subst card; simp [red,blue]; split <;> omega
    · simp only [if_neg low,if_neg high,red,blue,beq_eq_false_iff_ne.mpr low,
        beq_eq_false_iff_ne.mpr high,Bool.false_eq_true,if_false]
      omega

/-- Crossing 512 during a cycle forces an entry within the scanned interval.
Only the gain bounds for that cycle are used. -/
theorem gate_interval {old normal bonus current : Nat} (pre : old < 512) (gate : 512 ≤ current)
    (oneCycle : current ≤ old + normal + bonus)
    (mass : (normal ≤ 20 ∧ bonus ≤ 256) ∨ (normal ≤ 21 ∧ bonus = 0)) :
    512 ≤ current ∧ current < 788 := by omega

end Threes.Deal
