import Threes.Game

namespace Threes.Contacts

abbrev Shape := List (List Nat)
def dirs := [Dir.left, Dir.right, Dir.up, Dir.down]
def distance (i j : Nat) := (i-j) + (j-i)
def adj (i j : Nat) : Bool :=
  distance (i/4) (j/4) + distance (i%4) (j%4) == 1
def neighbours (i : Nat) := (List.range 16).filter (adj i)
def strips (r c : Nat) : Shape :=
  let side := fun e => (List.range 16).filter fun i =>
    i%4 == e%4 && distance (i/4) (e/4) ≤ 1
  let top := fun e => (List.range 16).filter fun i =>
    i/4 == e/4 && distance (i%4) (e%4) ≤ 1
  [side (4*r), side (4*r+3), top c, top (12+c)]

/-- Cells 0..15 have distinct positive powers of two. Three equal tiles get a
fresh face, and their merge gets a different face. This reuses the *real slide*
and hence its direction and entry conventions. -/
def tripleShape (p q r : Nat) : Shape :=
  let b := (List.range 16).map fun i => if i == p || i == q || i == r then 2^20 else 2^(i+2)
  dirs.map fun d =>
    let m := slide b d
    match m.entries with
    | [e] =>
      let cells := (neighbours e).map fun i => m.board[i]!
      if cells.eraseDups.length == 3 then cells else []
    | _ => []

def triplesOf (xs : List Nat) : List (List Nat) :=
  xs.flatMap fun a => (xs.filter (a < ·)).flatMap fun b =>
    (xs.filter (b < ·)).map fun c => [a,b,c]

def quadsOf (xs : List Nat) : List (List Nat) :=
  (triplesOf xs).flatMap fun t => (xs.filter (t.getLast! < ·)).map fun d => t ++ [d]

def orders : Nat → Shape → List Shape
  | 0, _ => [[]]
  | n+1, xs => xs.flatMap fun c => (orders n (xs.erase c)).map (c :: ·)

/-- Intersections are invariant under any one-to-one assignment of token labels
to tile ranks. They give a necessary condition for simultaneous full coverage. -/
def signature : Shape → List Nat
  | [] => []
  | s::ss => (ss.map fun u => (s.filter u.contains).length) ++ signature ss

def signatures (size : Nat) (s : Shape) : List (List Nat) := Id.run do
  let usable := s.filter (fun c => c.length == 3)
  if usable.length < size then return []
  return (((orders size usable).map signature).eraseDups)

def shapes : List Shape :=
  let sides := (List.range 16).map fun i => strips (i/4) (i%4)
  sides ++ ((triplesOf (List.range 16)).map fun t => tripleShape t[0]! t[1]! t[2]!)

def coverable (size : Nat) :=
  let patterns := (shapes.flatMap (signatures size)).eraseDups
  let windows := if size == 3 then triplesOf (List.range 6) else quadsOf (List.range 6)
  windows.filter fun w => patterns.contains (signature (w.map fun i => [i, i+1, i+2]))

def allowed := [[0,1,4],[0,1,5],[0,2,5],[0,3,4],[0,3,5],[0,4,5],[1,2,5],[1,4,5]]
end Threes.Contacts
