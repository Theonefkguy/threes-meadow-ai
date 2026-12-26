import Std

/-! V71's pessimistically rounded probability of failure on its relaxed material
states. All arithmetic is unbounded Nat. The ring only stores future pages
0..256 material units ahead; page 257 is the zero tail. -/
namespace Threes.V71

def unit : Nat := 1000000000
def pop (x : Nat) := ((List.range 12).filter (fun i => x.testBit i)).length
def bag (a b c : Nat) := a * 25 + b * 5 + c
def stride := 42 * 7
def slab := 125 * stride
def row (k a b c : Nat) := ((if k >= 4096 then 257 else k % 257) * 125 + bag a b c) * stride

def triples : List (Nat × Nat × Nat) :=
  [(0,1,4),(0,1,5),(0,2,5),(0,3,4),(0,3,5),(0,4,5),(1,2,5),(1,4,5)]

/-- Additional failure mass over the windows that cannot all be protected. -/
def missed (cost : Array Nat) : Nat := Id.run do
  let mut best := 0
  for i in [:6] do
    for j in [i+1:6] do
      best := max best (cost[i]! + cost[j]!)
  for (i,j,k) in triples do
    best := max best (cost[i]! + cost[j]! + cost[k]!)
  return cost.foldl (· + ·) 0 - best

def expectedBonus (table : Array Nat) (k a b c spent h : Nat) (edge : Bool) : Nat := Id.run do
  let ranks := h + 2
  let width := min ranks 3
  let windows := ranks + 1 - width
  let mut q := #[]
  for j in [:ranks] do
    let value := table[row (k + 2 ^ (j+1)) a b c + spent * 7 + h]!
    q := q.push (if edge && !k.testBit (j+1) then unit else value)
  let mut cost := Array.replicate 6 0
  let mut sum := 0
  for w in [:windows] do
    let mut largest := 0
    for i in [w:w+width] do
      let v := q[i]!
      sum := sum + v
      largest := max largest v
    if edge && width == 3 then cost := cost.set! w (unit - largest)
  return (sum + (if edge then missed cost else 0)) / (width * windows)

def fill (table : Array Nat) (k a b c : Nat) : Array Nat := Id.run do
  let start := row k a b c
  let diff := a - b + (b - a)
  let compact := pop k + diff
  let mut t := table
  if compact >= 16 then
    for i in [:stride] do t := t.set! (start+i) unit
    return t
  let left := a+b+c
  let ordinaryRow := fun k' a' b' c' =>
    if left == 1 then row k' 4 4 4 else row k' a' b' c'
  let ra := ordinaryRow (k + (if a > b then 1 else 0)) (a-1) b c
  let rb := ordinaryRow (k + (if b > a then 1 else 0)) a (b-1) c
  let rc := ordinaryRow (k+1) a b (c-1)
  let feasible := (List.range 7).toArray.map fun h =>
    let cap := 32 * 2^h
    decide (cap ≤ k ∧ k/cap + pop (k%cap) + diff ≤ 16)
  for pos in [:21] do
    let next := (pos+1)%21
    let spent := if next == 0 then 0 else 21+next
    let mut best := unit
    for i in [:7] do
      let h := 6-i
      let normal := fun p =>
        (a*t[ra+p*7+h]! + b*t[rb+p*7+h]! + c*t[rc+p*7+h]!) / left
      let unused := normal next
      let used := normal spent
      if feasible[h]! then
        best := min best (expectedBonus t k a b c spent h (compact == 15))
      t := t.set! (start+(21+pos)*7+h) used
      t := t.set! (start+pos*7+h) ((best+(20-pos)*unused)/(21-pos))
  return t

structure Summary where
  entries : Nat := 0
  least : Nat := unit
  greatest : Nat := 0
  deriving Repr, DecidableEq, Inhabited

def compute : Summary := Id.run do
  let mut t := Array.replicate (258*slab) 0
  let mut summary : Summary := {}
  for delta in [:4096-512] do
    let k := 4095-delta
    for a in [:5] do
      for b in [:5] do
        for c in [:5] do
          if a+b+c == 0 || k%2 != (min (4-a) (4-b) + (4-c))%2 then continue
          t := fill t k a b c
          if k < 788 then
            let v := t[row k a b c]!
            summary := ⟨summary.entries+1, min summary.least v, max summary.greatest v⟩
  return summary

/-- A numerical claim about the finite V71 recurrence. The number of entry
states is checked as well, so an empty enumeration cannot satisfy the claim. -/
def TableUpper (num den : Nat) : Prop :=
  0 < den ∧ compute.entries = 17112 ∧ den * (unit-compute.least) ≤ num * unit

end Threes.V71
