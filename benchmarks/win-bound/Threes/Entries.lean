import Threes.Compact
import Threes.Contacts

namespace Threes.Entries

private theorem coord (d : Dir) {l i : Nat} (hl : l < 4) (hi : i < 4) : cell d l i < 16 := by
  cases d <;> simp [cell] <;> omega

private theorem different (d : Dir) {l k i j : Nat} (hl : l < 4) (hk : k < 4)
    (hi : i < 4) (hj : j < 4) (h : l ≠ k ∨ i ≠ j) : cell d l i ≠ cell d k j := by
  cases d <;> simp [cell] <;> omega

private theorem step (d : Dir) (b : Board) (flag : Bool) (l i : Nat) (hb : b.length = 16)
    (hl : l < 4) (hi : 0 < i ∧ i < 4) (prior : flag = true → b[cell d l (i-1)]! = 0) :
    let out := shift d l i (b,flag)
    out.1.length = 16 ∧ (out.2 = true → out.1[cell d l i]! = 0) := by
  have hsrc : cell d l i < b.length := by have := coord d hl hi.2; omega
  unfold shift
  dsimp only
  split
  · refine ⟨by simpa using hb,fun _ => ?_⟩
    rw [getElem!_pos _ _ (by simpa using hsrc),List.getElem_set_self]
  · rename_i no
    refine ⟨hb,fun yes => ?_⟩
    have empty := prior yes
    apply Classical.byContradiction
    intro nz
    simp only [empty, beq_self_eq_true, Bool.true_or, Bool.and_true] at no
    exact no (bne_iff_ne.mpr nz)

private theorem unchanged (d : Dir) (b : Board) (flag : Bool) {l i k : Nat}
    (hb : b.length = 16) (hl : l < 4) (hk : k < 4) (distinct : l ≠ k) (hi : i < 4) :
    (shift d l i (b,flag)).1[cell d k 3]! = b[cell d k 3]! := by
  have hpos : cell d k 3 < b.length := by have := coord d hk (by decide : 3 < 4); omega
  have h1 := different d hl hk hi (by decide : 3 < 4) (Or.inl distinct)
  have h2 := different d hl hk (i := i-1) (by omega) (by decide : 3 < 4) (Or.inl distinct)
  unfold shift; dsimp only; split
  · rw [getElem!_pos _ _ (by simpa using hpos), List.getElem_set_ne h1,
        List.getElem_set_ne h2]
    exact (getElem!_pos b (cell d k 3) hpos).symm
  · rfl

private theorem lane (d : Dir) (s : Slide) (l : Nat) (hb : s.board.length = 16) (hl : l < 4) :
    let out := slideLane d s l
    out.board.length = 16 ∧
    (out.entries = s.entries ∨ (out.entries = s.entries ++ [cell d l 3] ∧ out.board[cell d l 3]! = 0)) ∧
    ∀ k < 4, l ≠ k → out.board[cell d k 3]! = s.board[cell d k 3]! := by
  let a := shift d l 1 (s.board,false)
  let b := shift d l 2 a
  let c := shift d l 3 b
  have ha := step d s.board false l 1 hb hl (by decide) (by simp)
  have hb' := step d a.1 a.2 l 2 ha.1 hl (by decide) ha.2
  have hc := step d b.1 b.2 l 3 hb'.1 hl (by decide) hb'.2
  change c.1.length = 16 ∧ _ ∧ _
  refine ⟨hc.1,?_,?_⟩
  · change (if c.2 then _ else _) = _ ∨ ((if c.2 then _ else _) = _ ∧ _)
    split
    · exact Or.inr ⟨rfl,hc.2 ‹_›⟩
    · exact Or.inl rfl
  · intro k hk diff
    exact (unchanged d b.1 b.2 hb'.1 hl hk diff (by decide : 3 < 4)).trans
      ((unchanged d a.1 a.2 ha.1 hl hk diff (by decide : 2 < 4)).trans
       (unchanged d s.board false hb hl hk diff (by decide : 1 < 4)))

private def Valid (d : Dir) (n : Nat) (s : Slide) : Prop :=
  s.board.length = 16 ∧ s.entries.Nodup ∧
  ∀ e ∈ s.entries, (∃ k < n, e = cell d k 3) ∧ s.board[e]! = 0

private theorem add_lane (d : Dir) (s : Slide) (l : Nat) (hl : l < 4) (h : Valid d l s) :
    Valid d (l+1) (slideLane d s l) := by
  obtain ⟨hlen,dup,prior⟩ := h
  obtain ⟨len,change,stable⟩ := lane d s l hlen hl
  have older (e : Nat) (he : e ∈ s.entries) : (∃ k < l+1, e = cell d k 3) ∧
      (slideLane d s l).board[e]! = 0 := by
    obtain ⟨⟨k,hk,rfl⟩,empty⟩ := prior e he
    exact ⟨⟨k,by omega,rfl⟩,(stable k (by omega) (by omega)).trans empty⟩
  refine ⟨len,?_,?_⟩
  · rcases change with same|⟨new,_⟩
    · simpa [same] using dup
    · rw [new, List.Nodup, List.pairwise_append]
      refine ⟨dup,by simp,?_⟩
      intro x hx y hy
      obtain ⟨⟨k,hk,rfl⟩,_⟩ := prior x hx
      simp only [List.mem_singleton] at hy
      subst y
      exact different d (by omega) hl (by decide) (by decide) (Or.inl (by omega))
  · rcases change with same|⟨new,empty⟩
    · simpa only [same] using older
    · intro e he
      rw [new,List.mem_append,List.mem_singleton] at he
      rcases he with old|rfl
      · exact older e old
      · exact ⟨⟨l,by omega,rfl⟩,empty⟩

attribute [local irreducible] slideLane shift

/-- Every listed entry is a different, empty boundary cell of the actual slide. -/
theorem valid (b : Board) (d : Dir) (hb : b.length = 16) :
    (slide b d).entries.Nodup ∧ ∀ e ∈ (slide b d).entries, e < 16 ∧ (slide b d).board[e]! = 0 := by
  have start : Valid d 0 ⟨b,[]⟩ := ⟨hb,by simp,by simp⟩
  have one := add_lane d _ 0 (by decide) start
  have two := add_lane d _ 1 (by decide) one
  have three := add_lane d _ 2 (by decide) two
  have h := add_lane d _ 3 (by decide) three
  change Valid d 4 (slide b d) at h
  refine ⟨h.2.1,?_⟩
  intro e he
  obtain ⟨⟨k,hk,rfl⟩,empty⟩ := h.2.2 e he
  exact ⟨coord d hk (by decide),empty⟩

private theorem hole_lt (b : Board) (i : Nat) (hi : i < b.length) (hz : b[i]! = 0) :
    Material.occupied b < b.length := by
  rw [getElem!_pos b i hi] at hz
  have mem : b[i] ∈ b := List.getElem_mem hi
  rw [hz] at mem
  exact List.length_filter_lt_length_iff_exists.mpr ⟨0,mem,by decide⟩

private theorem two_holes (b : Board) {i j : Nat} (hi : i < b.length) (hj : j < b.length)
    (hne : i ≠ j) (zi : b[i]! = 0) (zj : b[j]! = 0) : Material.occupied b + 2 ≤ b.length := by
  induction b generalizing i j with
  | nil => simp at hi
  | cons r rs ih =>
    cases i <;> cases j
    · exact False.elim (hne rfl)
    · rename_i j
      have h := hole_lt rs j (by simpa using hj) (by simpa using zj)
      have e : r = 0 := by simpa using zi
      simpa [e,Material.occupied] using (show Material.occupied rs + 2 ≤ rs.length+1 by omega)
    · rename_i i
      have h := hole_lt rs i (by simpa using hi) (by simpa using zi)
      have e : r = 0 := by simpa using zj
      simpa [e,Material.occupied] using (show Material.occupied rs + 2 ≤ rs.length+1 by omega)
    · rename_i i j
      have h := ih (i := i) (j := j) (by simpa using hi) (by simpa using hj) (by omega)
        (by simpa using zi) (by simpa using zj)
      by_cases e : r = 0 <;> simp [Material.occupied,e] at * <;> omega

open Material Conservation

theorem one_entry (b : Board) (d : Dir) (hb : b.length = 16) (ok : ∀ r ∈ b, TileOK r)
    (below : units (inventory b) < 4096) (edge : coins 12 (units (inventory b)) + imbalance (inventory b) = 15)
    (legal : (slide b d).entries ≠ []) : ∃ e, (slide b d).entries = [e] := by
  have occ := fifteen_after_slide b hb ok below edge d legal
  have len := (slide_vacancy b hb d).1
  obtain ⟨nd,empty⟩ := valid b d hb
  cases h : (slide b d).entries with
  | nil => exact False.elim (legal h)
  | cons e tail =>
    cases tail with
    | nil => exact ⟨e,rfl⟩
    | cons f rest =>
      rw [h] at nd empty
      have a := empty e (by simp)
      have c := empty f (by simp)
      have ne : e ≠ f := fun eq => (List.nodup_cons.mp nd).1 (by simp [eq])
      have := two_holes _ (by omega) (by omega) ne a.2 c.2
      omega

private theorem adjacent (d : Dir) {l i : Nat} (hl : l < 4) (hi : 0 < i ∧ i < 4) :
    Contacts.adj (cell d l i) (cell d l (i-1)) = true ∧
    Contacts.adj (cell d l (i-1)) (cell d l i) = true := by
  cases d <;> simp [Contacts.adj,Contacts.distance,cell] <;> omega

private theorem merge_comm (x y : Nat) : canMerge x y = canMerge y x := by
  apply Bool.eq_iff_iff.mpr
  simp [canMerge]
  omega



private theorem no_moves (b : Board)
    (full : ∀ i < 16, b[i]! ≠ 0)
    (separate : ∀ i < 16, ∀ j < 16, Contacts.adj i j = true → canMerge b[i]! b[j]! = false) :
    ∀ d, (slide b d).entries = [] := by
  intro d
  have fixed (l i : Nat) (hl : l < 4) (hi : 0 < i ∧ i < 4) : shift d l i (b,false) = (b,false) := by
    have src := coord d hl hi.2
    have dst := coord d hl (i := i-1) (by omega)
    have adj := (adjacent d hl hi).1
    have notZero := full _ dst
    have no := separate _ src _ dst adj
    simp only [shift,no,beq_eq_false_iff_ne.mpr notZero]; simp
  have laneFixed (l : Nat) (hl : l < 4) : slideLane d ⟨b,[]⟩ l = ⟨b,[]⟩ := by
    simp only [slideLane,List.foldl_cons,List.foldl_nil,fixed l 1 hl (by decide),
      fixed l 2 hl (by decide),fixed l 3 hl (by decide)]
    rfl
  simp only [slide,List.foldl_cons,List.foldl_nil,laneFixed 0 (by decide),laneFixed 1 (by decide),
    laneFixed 2 (by decide),laneFixed 3 (by decide)]

/-- A positive card failing to match every orthogonal neighbour of the entry
actually loses immediately on any such projected board. -/
theorem missed_card_is_dead (b : Board) (d : Dir) (hb : b.length = 16) (ok : ∀ r ∈ b, TileOK r)
    (below : units (inventory b) < 4096) (edge : coins 12 (units (inventory b)) + imbalance (inventory b) = 15)
    {e card : Nat} (he : e ∈ (slide b d).entries) (pos : 0 < card)
    (miss : ∀ j < 16, Contacts.adj e j = true → canMerge card (slide b d).board[j]! = false) :
    ∀ dir, (slide ((slide b d).board.set e card) dir).entries = [] := by
  let m := (slide b d).board
  have legal : (slide b d).entries ≠ [] := by intro h; rw [h] at he; simp at he
  have len : m.length = 16 := (slide_vacancy b hb d).1
  have ⟨ei,ze⟩ := (valid b d hb).2 e he
  have occ : occupied m = 15 := fifteen_after_slide b hb ok below edge d legal
  have atEntry : (m.set e card)[e]! = card := by
    rw [getElem!_pos _ _ (by simpa [len] using ei),List.getElem_set_self]
  have away (i : Nat) (hi : i < 16) (hne : e ≠ i) : (m.set e card)[i]! = m[i]! := by
    rw [getElem!_pos _ _ (by simpa [len] using hi),List.getElem_set_ne hne]
    exact (getElem!_pos m i (by omega)).symm
  apply no_moves
  · intro i hi
    by_cases eq : e = i
    · subst i; rw [atEntry]; omega
    · rw [away i hi eq]
      intro zi
      have := two_holes m (by omega) (by omega) eq ze zi
      omega
  · intro i hi j hj adj
    have ne : i ≠ j := by intro eq; subst j; simp [Contacts.adj,Contacts.distance] at adj
    by_cases a : e = i
    · subst i; rw [atEntry,away j hj ne]; exact miss _ hj adj
    · rw [away i hi a]
      by_cases c : e = j
      · subst j; rw [atEntry,merge_comm]
        apply miss _ hi
        unfold Contacts.adj Contacts.distance at adj ⊢
        simp only [beq_iff_eq] at adj ⊢
        omega
      · rw [away j hj c]
        exact fifteen_after_slide_has_no_pair b hb ok below edge d legal (by change i < m.length; omega) (by change j < m.length; omega) ne

end Threes.Entries
