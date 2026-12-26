import Threes.Game
namespace Threes

theorem sum_mono {f g : Nat → Nat} (n : Nat) (h : ∀ i < n, f i ≤ g i) :
    sumTickets f n ≤ sumTickets g n := by
  induction n with
  | zero => exact Nat.le_refl 0
  | succ n ih =>
    exact Nat.add_le_add (ih (fun i hi => h i (by omega))) (h n (by omega))

theorem sum_const (n c : Nat) : sumTickets (fun _ => c) n = n*c := by
  induction n <;> simp_all [sumTickets,Nat.succ_mul]

theorem mul_sum (a n : Nat) (f : Nat → Nat) :
    a * sumTickets f n = sumTickets (fun i => a*f i) n := by
  induction n <;> simp_all [sumTickets,Nat.mul_add]

theorem sum_mul (n a : Nat) (f : Nat → Nat) :
    sumTickets (fun i => f i*a) n = sumTickets f n*a := by
  induction n <;> simp_all [sumTickets,Nat.add_mul]

/-- A sufficient one-step certificate on the concrete engine. R may discard
unreachable states only with proofs of initial coverage and closure. -/
structure Potential (num den : Nat) where
  positive : 0 < den
  R : State → Prop
  value : State → Nat
  start : ∀ t < startTickets, R (opening t)
  initialBound : sumTickets (fun t => value (opening t)) startTickets ≤ num * startTickets
  win : ∀ s, R s → ∀ d, let m := slide s.board d
    m.entries ≠ [] → m.board.contains 12288 = true → den ≤ value s
  next : ∀ s, R s → ∀ d, let m := slide s.board d
    m.entries ≠ [] → m.board.contains 12288 = false → ∀ t < stepTickets, R (advance s m t)
  expected : ∀ s, R s → ∀ d, let m := slide s.board d
    m.entries ≠ [] → m.board.contains 12288 = false →
    sumTickets (fun t => value (advance s m t)) stepTickets ≤ value s * stepTickets

attribute [local irreducible] slide advance stepTickets startTickets

theorem Potential.fromState {num den : Nat} (c : Potential num den) (π : Policy)
    (n : Nat) (s : State) (hist : List (View × Dir)) (hs : c.R s) :
    den * countFrom π n s hist ≤ c.value s * stepTickets^n := by
  induction n generalizing s hist with
  | zero => simp [countFrom]
  | succ n ih =>
    let d := π hist s.toView
    let m := slide s.board d
    let h' := (s.toView,d)::hist
    change den * (if m.entries.isEmpty then stepTickets * countFrom π n s h'
      else if m.board.contains 12288 then stepTickets^(n+1)
      else sumTickets (fun t => countFrom π n (advance s m t) h') stepTickets)
      ≤ c.value s * stepTickets^(n+1)
    split
    · calc
        _ = stepTickets * (den * countFrom π n s h') := by ac_rfl
        _ ≤ stepTickets * (c.value s * stepTickets^n) := Nat.mul_le_mul_left _ (ih _ _ hs)
        _ = _ := by rw [Nat.pow_succ]; ac_rfl
    · rename_i movable
      have legal : m.entries ≠ [] := by
        intro h
        exact movable (show m.entries.isEmpty = true by rw [h]; rfl)
      split
      · rename_i hits
        exact Nat.mul_le_mul_right _ (c.win s hs d legal hits)
      · rename_i misses
        have miss : m.board.contains 12288 = false := by
          exact Bool.eq_false_iff.mpr misses
        rw [mul_sum]
        calc
          _ ≤ sumTickets (fun t => c.value (advance s m t) * stepTickets^n) stepTickets :=
            sum_mono _ (fun t ht => ih _ _ (c.next s hs d legal miss t ht))
          _ = _ := sum_mul _ _ _
          _ ≤ (c.value s * stepTickets) * stepTickets^n :=
            Nat.mul_le_mul_right _ (c.expected s hs d legal miss)
          _ = _ := by rw [Nat.pow_succ]; ac_rfl

theorem Potential.sound {num den : Nat} (c : Potential num den) : UpperBound num den := by
  refine ⟨c.positive, fun π n => ?_⟩
  unfold winningTapes
  rw [mul_sum]
  calc
    _ ≤ sumTickets (fun t => c.value (opening t) * stepTickets^n) startTickets :=
      sum_mono _ (fun t ht => c.fromState π n _ [] (c.start t ht))
    _ = _ := sum_mul _ _ _
    _ ≤ _ := Nat.mul_le_mul_right (stepTickets^n) c.initialBound
    _ = _ := by simp [tapeCount,Nat.mul_assoc]

theorem unitBound : UpperBound 1 1 := by
  apply Potential.sound
  exact { positive := by decide, R := fun _ => True, value := fun _ => 1,
          start := by simp, initialBound := by simp [sum_const],
          win := by simp, next := by simp, expected := by simp [sum_const] }

end Threes
