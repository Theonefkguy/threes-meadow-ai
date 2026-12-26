import Threes.Material
namespace Threes
namespace Conservation

def tally (w : Nat → Nat) (b : Board) := (b.map w).sum

theorem set_tally (w : Nat → Nat) (b : Board) (i x : Nat) (hi : i < b.length) :
    tally w (b.set i x) + w b[i]! = tally w b + w x := by
  rw [getElem!_pos b i hi]
  induction b generalizing i with
  | nil => simp at hi
  | cons y ys ih =>
    cases i with
    | zero => simp [tally]; omega
    | succ i =>
      have sub := ih i (by simpa using hi)
      simp [tally] at sub ⊢
      omega

def MergeAdditive (w : Nat → Nat) : Prop :=
  w 0 = 0 ∧ ∀ a z, (z == 0 || canMerge a z) = true → w (a+z) = w a + w z

def red (r : Nat) := if r == 1 then 3 else if r == 2 then 0 else r
def blue (r : Nat) := if r == 1 then 0 else if r == 2 then 3 else r

theorem red_additive : MergeAdditive red := by
  refine ⟨rfl, ?_⟩
  intro a z hc
  simp [canMerge] at hc
  rcases hc with hz | ((⟨ha,hz⟩ | ⟨ha,hz⟩) | ⟨ha,hz⟩)
  · subst z; simp [red]
  · subst_vars; decide
  · subst_vars; decide
  · subst z
    have h1 : a ≠ 1 := by omega
    have h2 : a ≠ 2 := by omega
    have h3 : a+a ≠ 1 := by omega
    have h4 : a+a ≠ 2 := by omega
    simp [red,h1,h2,h3,h4]

theorem blue_additive : MergeAdditive blue := by
  refine ⟨rfl, ?_⟩
  intro a z hc
  simp [canMerge] at hc
  rcases hc with hz | ((⟨ha,hz⟩ | ⟨ha,hz⟩) | ⟨ha,hz⟩)
  · subst z; simp [blue]
  · subst_vars; decide
  · subst_vars; decide
  · subst z
    have h1 : a ≠ 1 := by omega
    have h2 : a ≠ 2 := by omega
    have h3 : a+a ≠ 1 := by omega
    have h4 : a+a ≠ 2 := by omega
    simp [blue,h1,h2,h3,h4]

theorem shift_tally (w : Nat → Nat) (hw : MergeAdditive w) (b : Board) (flag : Bool)
    (hb : b.length = 16) (d : Dir) (l i : Nat) (hl : l < 4) (hi : i ∈ [1,2,3]) :
    (shift d l i (b,flag)).1.length = 16 ∧ tally w (shift d l i (b,flag)).1 = tally w b := by
  have bounds : cell d l i < 16 ∧ cell d l (i-1) < 16 ∧ cell d l i ≠ cell d l (i-1) := by
    simp at hi
    cases d <;> simp [cell] <;> omega
  let src := cell d l i
  let dst := cell d l (i-1)
  have hs : src < b.length := by omega
  have hd : dst < b.length := by omega
  have ne : dst ≠ src := Ne.symm bounds.2.2
  unfold shift
  dsimp only
  split
  · rename_i h
    change (b.set dst (b[src]! + b[dst]!) |>.set src 0).length = 16 ∧ _
    refine ⟨by simp [hb], ?_⟩
    have hz : (b[dst]! == 0 || canMerge b[src]! b[dst]!) = true := (Bool.and_eq_true_iff.mp h).2
    have q := hw.2 _ _ hz
    let b' := b.set dst (b[src]! + b[dst]!)
    have eq : b'[src]! = b[src]! := by
      exact (getElem!_pos b' src (by simpa [b'] using hs)).trans
        ((List.getElem_set_ne ne _).trans (getElem!_pos b src hs).symm)
    have h1 := set_tally w b dst (b[src]! + b[dst]!) hd
    have h2 := set_tally w b' src 0 (by simpa [b'] using hs)
    rw [eq, hw.1] at h2
    change tally w (b'.set src 0) = tally w b
    change tally w b' + _ = _ at h1
    omega
  · exact ⟨hb,rfl⟩

theorem slide_tally (w : Nat → Nat) (hw : MergeAdditive w) (b : Board) (hb : b.length = 16)
    (d : Dir) : (slide b d).board.length = 16 ∧ tally w (slide b d).board = tally w b := by
  apply List.foldlRecOn (motive := fun (s : Slide) => s.board.length = 16 ∧ tally w s.board = tally w b)
  · exact ⟨hb,rfl⟩
  · intro s h l hl
    have hlt : l < 4 := by simp at hl; omega
    have lanes := List.foldlRecOn (motive := fun (p : Board × Bool) =>
      p.1.length = 16 ∧ tally w p.1 = tally w b)
      [1,2,3] (fun p i => shift d l i p) (b := (s.board,false)) h
      (fun p hp i hi => by
        have hh := shift_tally w hw p.1 p.2 hp.1 d l i hlt hi
        exact ⟨hh.1, hh.2.trans hp.2⟩)
    exact lanes

end Conservation
end Threes

namespace Threes.Conservation

theorem slide_vacancy (b : Board) (hb : b.length = 16) (d : Dir) :
    (slide b d).board.length = 16 ∧ ((slide b d).entries ≠ [] → 0 ∈ (slide b d).board) := by
  apply List.foldlRecOn (motive := fun (s : Slide) => s.board.length = 16 ∧
      (s.entries ≠ [] → 0 ∈ s.board))
  · exact ⟨hb, by simp⟩
  · intro s hs l hl
    have hlt : l < 4 := by simp at hl; omega
    let run := [1,2,3].foldl (fun p i => shift d l i p) (s.board,false)
    have inside : run.1.length = 16 ∧ (run.2 = true ∨ s.entries ≠ [] → 0 ∈ run.1) := by
      apply List.foldlRecOn (motive := fun (p : Board × Bool) =>
        p.1.length = 16 ∧ (p.2 = true ∨ s.entries ≠ [] → 0 ∈ p.1))
      · exact ⟨hs.1, by simpa using hs.2⟩
      · intro p hp i hi
        unfold shift
        dsimp only
        split
        · refine ⟨by simpa using hp.1, fun _ => ?_⟩
          have hsrc : cell d l i < p.1.length := by
            simp at hi
            cases d <;> simp [cell] <;> omega
          apply List.mem_of_getElem? (i := cell d l i)
          rw [List.getElem?_set_self (by simpa using hsrc)]
        · exact hp
    refine ⟨inside.1, ?_⟩
    change (if run.2 then s.entries ++ [cell d l 3] else s.entries) ≠ [] → 0 ∈ run.1
    split
    · exact fun _ => inside.2 (Or.inl ‹_›)
    · exact fun h => inside.2 (Or.inr h)

theorem legal_capacity (b : Board) (hb : b.length = 16) (d : Dir) (n : Nat)
    (legal : (slide b d).entries ≠ [])
    (bounded : ∀ j ∈ (Material.inventory (slide b d).board).powers, j ≤ n) :
    Material.coins n (Material.units (Material.inventory (slide b d).board)) +
      Material.imbalance (Material.inventory (slide b d).board) ≤ 15 := by
  have h := slide_vacancy b hb d
  have hc := Material.board_capacity (slide b d).board n bounded
  have hz := h.2 legal
  have hlt : Material.occupied (slide b d).board < (slide b d).board.length :=
    List.length_filter_lt_length_iff_exists.mpr ⟨0,hz,by decide⟩
  omega

end Threes.Conservation

namespace Threes.Conservation
open Threes.Material

def TileOK (r : Nat) : Prop := r ≤ 2 ∨ ∃ j : Nat, r = 3 * 2^j

theorem sum_ok {a z : Nat} (ha : TileOK a) (hz : TileOK z)
    (hc : (z == 0 || canMerge a z) = true) : TileOK (a+z) := by
  simp [canMerge] at hc
  rcases hc with e | ((⟨e1,e2⟩ | ⟨e1,e2⟩) | ⟨big,e⟩)
  · simpa [e] using ha
  · subst_vars; exact Or.inr ⟨0,rfl⟩
  · subst_vars; exact Or.inr ⟨0,rfl⟩
  · subst z
    rcases ha with h | ⟨j,e⟩
    · omega
    · exact Or.inr ⟨j+1,by rw [e,Nat.pow_succ]; omega⟩

theorem slide_tiles (b : Board) (hb : b.length = 16) (d : Dir) (ok : ∀ r ∈ b, TileOK r) :
    ∀ r ∈ (slide b d).board, TileOK r := by
  have all : (slide b d).board.length = 16 ∧ (∀ r ∈ (slide b d).board, TileOK r) := by
    apply List.foldlRecOn (motive := fun (s : Slide) =>
      s.board.length = 16 ∧ ∀ r ∈ s.board, TileOK r)
    · exact ⟨hb,ok⟩
    · intro s hs l hl
      have hlt : l < 4 := by simp at hl; omega
      apply List.foldlRecOn (motive := fun (p : Board × Bool) =>
        p.1.length = 16 ∧ ∀ r ∈ p.1, TileOK r)
        [1,2,3] (fun p i => shift d l i p) (b := (s.board,false))
      · exact hs
      · intro p hp i hi
        unfold shift
        dsimp only
        split
        · rename_i cond
          have indices : cell d l i < p.1.length ∧ cell d l (i-1) < p.1.length := by
            simp at hi
            cases d <;> simp [cell] <;> omega
          refine ⟨by simpa using hp.1, ?_⟩
          intro r hr
          rcases List.mem_or_eq_of_mem_set hr with old | rfl
          · rcases List.mem_or_eq_of_mem_set old with orig | rfl
            · exact hp.2 _ orig
            · apply sum_ok _ _ (Bool.and_eq_true_iff.mp cond).2
              · rw [getElem!_pos p.1 (cell d l i) indices.1]; exact hp.2 _ (List.getElem_mem _)
              · rw [getElem!_pos p.1 (cell d l (i-1)) indices.2]; exact hp.2 _ (List.getElem_mem _)
          · exact Or.inl (by decide)
        · exact hp
  exact all.2

theorem ledgers (b : Board) (ok : ∀ r ∈ b, TileOK r) :
    let inv := inventory b
    let big := (inv.powers.map (fun j => 2^j)).sum
    tally red b = 3*(big+inv.ones) ∧ tally blue b = 3*(big+inv.twos) := by
  induction b with
  | nil => decide
  | cons r rs ih =>
    have rest := ih (fun t ht => ok t (by simp [ht]))
    dsimp only at rest ⊢
    rcases ok r (by simp) with small | ⟨j,hj⟩
    · have : r = 0 ∨ r = 1 ∨ r = 2 := by omega
      rcases this with e|e|e <;> subst r <;>
        simp [tally,red,blue,inventory] at rest ⊢ <;> omega
    · have big : 3 ≤ r := by
        have : 0 < (2:Nat)^j := Nat.pow_pos (by decide)
        omega
      obtain ⟨v,hv⟩ : ∃ v, r = v+3 := ⟨r-3,by omega⟩
      have log : (r/3).log2 = j := by simp [hj]
      rw [hv] at log big hj ⊢
      simp only [tally,List.map_cons,List.sum_cons,inventory]
      rw [log]
      have hr : red (v+3) = v+3 := by simp [red]
      have hb : blue (v+3) = v+3 := by simp [blue]
      rw [hr,hb]
      simp only [tally] at rest
      omega

theorem ledgers_determine_material (b c : Board)
    (ob : ∀ r ∈ b, TileOK r) (oc : ∀ r ∈ c, TileOK r)
    (hr : tally red b = tally red c) (hb : tally blue b = tally blue c) :
    units (inventory b) = units (inventory c) ∧
    imbalance (inventory b) = imbalance (inventory c) := by
  have a := ledgers b ob
  have z := ledgers c oc
  dsimp only at a z
  simp only [units,imbalance]
  omega

theorem slide_material (b : Board) (hb : b.length = 16) (ob : ∀ r ∈ b, TileOK r) (d : Dir) :
    units (inventory (slide b d).board) = units (inventory b) ∧
    imbalance (inventory (slide b d).board) = imbalance (inventory b) :=
  ledgers_determine_material _ _ (slide_tiles b hb d ob) ob
    (slide_tally red red_additive b hb d).2 (slide_tally blue blue_additive b hb d).2

end Threes.Conservation

namespace Threes.Conservation
open Material

private theorem member_le_sum (l : List Nat) (x : Nat) (h : x ∈ l) : x ≤ l.sum := by
  induction l with
  | nil => simp at h
  | cons y ys ih =>
    simp at h
    rcases h with rfl | ht
    · simp
    · have := ih ht; simp; omega

theorem bounded_exponents (b : Board) (limit : units (inventory b) < 4096) :
    ∀ j ∈ (inventory b).powers, j ≤ 12 := by
  intro j hj
  have h := member_le_sum _ (2^j) (List.mem_map_of_mem (f := fun i => 2^i) hj)
  apply Classical.byContradiction
  intro out
  have := Nat.pow_le_pow_right (n := 2) (by decide) (i := 12) (j := j) (by omega)
  dsimp [units] at limit
  omega

theorem pretarget_slide_capacity (b : Board) (hb : b.length = 16) (ob : ∀ r ∈ b, TileOK r)
    (below : units (inventory b) < 4096) (d : Dir) (legal : (slide b d).entries ≠ []) :
    coins 12 (units (inventory b)) + imbalance (inventory b) ≤ 15 := by
  have hm := slide_material b hb ob d
  have lim : units (inventory (slide b d).board) < 4096 := by omega
  have h := legal_capacity b hb d 12 legal (bounded_exponents _ lim)
  simpa [hm.1, hm.2] using h

theorem full_is_dead (b : Board) (hb : b.length = 16) (ob : ∀ r ∈ b, TileOK r)
    (below : units (inventory b) < 4096)
    (full : 16 ≤ coins 12 (units (inventory b)) + imbalance (inventory b)) :
    ∀ d, (slide b d).entries = [] := by
  intro d
  apply Classical.byContradiction
  intro nonempty
  have := pretarget_slide_capacity b hb ob below d nonempty
  omega

theorem fifteen_after_slide (b : Board) (hb : b.length = 16) (ob : ∀ r ∈ b, TileOK r)
    (below : units (inventory b) < 4096)
    (fifteen : coins 12 (units (inventory b)) + imbalance (inventory b) = 15)
    (d : Dir) (legal : (slide b d).entries ≠ []) : occupied (slide b d).board = 15 := by
  have hm := slide_material b hb ob d
  have lim : units (inventory (slide b d).board) < 4096 := by omega
  have cap := board_capacity (slide b d).board 12 (bounded_exponents _ lim)
  rw [hm.1,hm.2,fifteen] at cap
  have ⟨len,vac⟩ := slide_vacancy b hb d
  have lt : occupied (slide b d).board < (slide b d).board.length :=
    List.length_filter_lt_length_iff_exists.mpr ⟨0,vac legal,by decide⟩
  omega
end Threes.Conservation
