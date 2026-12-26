import Threes.ContactProof
import Threes.V71
namespace Threes.Contacts

private theorem mapped_contains (f : Nat → Nat) (injective : ∀ {a b}, f a = f b → a = b)
    (l : List Nat) (a : Nat) : (l.map f).contains (f a) = l.contains a := by
  apply Bool.eq_iff_iff.mpr
  simp only [List.contains_iff_mem,List.mem_map]
  exact ⟨fun ⟨b,h,e⟩ => injective e ▸ h,fun h => ⟨a,h,rfl⟩⟩

private theorem intersection_map (f : Nat → Nat) (injective : ∀ {a b}, f a = f b → a = b)
    (s t : List Nat) : ((s.map f).filter (t.map f).contains).length = (s.filter t.contains).length := by
  induction s with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.map_cons,List.filter_cons,mapped_contains f injective]
    split <;> simp_all

/-- A consistent one-to-one assignment of rank labels preserves every pairwise
intersection tested by the finite contact search. -/
theorem signature_relabel (f : Nat → Nat) (injective : ∀ {a b}, f a = f b → a = b)
    (s : Shape) : signature (s.map (List.map f)) = signature s := by
  induction s with
  | nil => rfl
  | cons a tail ih =>
    simp only [List.map_cons,signature,ih,List.map_map]
    congr 1
    apply List.map_congr_left
    intro b _
    exact intersection_map f injective a b

/-- The exact triple list used for the arithmetic bonus in the V71 program is
the list returned by the Lean contact enumeration. -/
theorem executable_triples : (V71.triples.map fun (i,j,k) => [i,j,k]) = coverable 3 := by
  rw [allTriples]; rfl

end Threes.Contacts
