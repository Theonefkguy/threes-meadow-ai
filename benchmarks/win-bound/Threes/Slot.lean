import Threes.Bounds
namespace Threes.Slot

theorem sum_head (f : Nat → Nat) (n : Nat) :
    sumTickets f (n+1) = f 0 + sumTickets (fun i => f (i+1)) n := by
  induction n with
  | zero => simp [sumTickets]
  | succ n ih => simp only [sumTickets] at ih ⊢; omega

/-- In the actual pre-preview draw, exactly one of the remaining hidden slots
gives the bonus now. The ordinary branch keeps a uniform tail of possible
slots. The continuation may itself depend on the hidden state. -/
theorem reveal_sum (board : Board) (bag : List Nat) {p : Nat} (ticket : Nat)
    (f : State → Nat) (within : p < 21) (eligible : bonusCards (board.foldl max 0) ≠ []) :
    sumTickets (fun i => f (reveal board bag p (p+i) ticket)) (21-p) =
    f (bonusPreview board bag p p ticket) +
      sumTickets (fun i => f (ordinaryPreview board bag p (p+(i+1)) ticket)) (20-p) := by
  rw [show 21-p = (20-p)+1 by omega,sum_head]
  simp [reveal,eligible,Nat.ne_of_lt]

/-- Prior slot numbers are equivalent once used, and any previous number is
discarded before the first draw of a new block. -/
def EquivalentSlot (p a b : Nat) : Prop := a = b ∨ p = 0 ∨ (a < p ∧ b < p)

def Equivalent (s z : State) : Prop :=
  s.toView = z.toView ∧ s.bag = z.bag ∧ s.nextPos = z.nextPos ∧
    EquivalentSlot s.nextPos s.bonusSlot z.bonusSlot

private theorem next_pos {p : Nat} (hp : p < 21) : (p+1)%21 = 0 ∨ (p+1)%21 = p+1 := by omega

private theorem next_equivalent {p a b : Nat} (hp : p < 21) (hab : a < p ∧ b < p) :
    EquivalentSlot ((p+1)%21) a b := by
  rcases next_pos hp with h|h
  · exact Or.inr (Or.inl h)
  · exact Or.inr (Or.inr (by rw [h]; omega))

private theorem reveal_pos (board : Board) (bag : List Nat) (p a t : Nat) :
    (reveal board bag p a t).nextPos < 21 := by
  unfold reveal; split <;> exact Nat.mod_lt _ (by decide : 0 < 21)

theorem advance_preserves {s z : State} (m : Slide) (t : Nat) (h : Equivalent s z) (hp : s.nextPos < 21) :
    Equivalent (advance s m t) (advance z m t) ∧ (advance s m t).nextPos < 21 := by
  obtain ⟨v,bag,p,a⟩ := s
  obtain ⟨v',bag',p',b⟩ := z
  rcases h with ⟨rfl,rfl,rfl,hs⟩
  change p < 21 at hp
  change EquivalentSlot p a b at hs
  unfold advance
  dsimp only
  split
  · exact ⟨⟨rfl,rfl,rfl,hs⟩,hp⟩
  · rcases hs with rfl|rfl|hab
    · exact ⟨⟨rfl,rfl,rfl,Or.inl rfl⟩,reveal_pos _ _ _ _ _⟩
    · simp only [if_pos rfl]
      exact ⟨⟨rfl,rfl,rfl,Or.inl rfl⟩,reveal_pos _ _ _ _ _⟩
    · have nz : p ≠ 0 := by omega
      have ha : p ≠ a := by omega
      have hb : p ≠ b := by omega
      simp only [if_neg nz, reveal, ha, hb, false_and, if_false]
      exact ⟨⟨rfl,rfl,rfl,next_equivalent hp hab⟩,Nat.mod_lt _ (by decide : 0 < 21)⟩

/-- The forgetting property holds even for arbitrary history-dependent
decisions, any future number of turns, and any visible history supplied. -/
theorem continuation_equal (π : Policy) (n : Nat) {s z : State} (h : Equivalent s z)
    (hp : s.nextPos < 21) (hist : List (View × Dir)) :
    countFrom π n s hist = countFrom π n z hist := by
  induction n generalizing s z hist with
  | zero => rfl
  | succ n ih =>
    have view := h.1
    have board := congrArg View.board view
    simp only [countFrom,view,board]
    split
    · rw [ih h hp]
    · split
      · rfl
      · apply congrArg (fun f => sumTickets f stepTickets)
        funext t
        have step := advance_preserves (slide z.board (π hist z.toView)) t h hp
        exact ih step.1 step.2 _

end Threes.Slot
