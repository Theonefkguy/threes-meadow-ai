import Std

/-! Ideal-random standard-opening Threes. Tiles use face values. A uniform integer
in [0, base^k) supplies k independent base digits, least significant first. -/
namespace Threes

inductive Dir where | left | right | up | down
  deriving Repr, DecidableEq, Inhabited

abbrev Board := List Nat

structure View where
  board : Board
  preview : List Nat
  deriving Repr, DecidableEq

/-- The policy sees every previous view and swipe, most recent first. -/
abbrev Policy := List (View × Dir) → View → Dir

structure State extends View where
  bag : List Nat
  /-- Index within the block for the preview to be drawn *after* the next swipe. -/
  nextPos : Nat
  bonusSlot : Nat
  deriving Repr, DecidableEq

def deck : List Nat := [1,1,1,1,2,2,2,2,3,3,3,3]
def base : Nat := 720720

/-- All uniform choice arities used by the game divide base. -/
theorem uniformArities : ((List.range 16).map (· + 1) ++ [21]).all (fun n => base % n == 0) = true := by decide

def pick (digit count : Nat) := digit % base % count

def pickCard (cards : List Nat) (digit : Nat) : Nat × List Nat :=
  let cards := if cards.isEmpty then deck else cards
  let i := pick digit cards.length
  (cards[i]!, cards.eraseIdx i)

def canMerge (a b : Nat) : Bool :=
  (a == 1 && b == 2) || (a == 2 && b == 1) || (a >= 3 && a == b)

def cell (d : Dir) (lane offset : Nat) : Nat :=
  match d with
  | .left => 4 * lane + offset
  | .right => 4 * lane + (3 - offset)
  | .up => 4 * offset + lane
  | .down => 4 * (3 - offset) + lane

structure Slide where
  board : Board
  entries : List Nat
  deriving Repr, DecidableEq

def shift (d : Dir) (lane offset : Nat) (state : Board × Bool) : Board × Bool :=
  let b := state.1
  let src := cell d lane offset
  let dst := cell d lane (offset - 1)
  let a := b[src]!
  let z := b[dst]!
  if a != 0 && (z == 0 || canMerge a z) then
    ((b.set dst (a + z)).set src 0, true)
  else state

def slideLane (d : Dir) (s : Slide) (lane : Nat) : Slide :=
  let (board, changed) := [1,2,3].foldl (fun p i => shift d lane i p) (s.board,false)
  ⟨board, if changed then s.entries ++ [cell d lane 3] else s.entries⟩

def slide (board : Board) (d : Dir) : Slide :=
  [0,1,2,3].foldl (slideLane d) ⟨board, []⟩

def bonusCards (largest : Nat) : List Nat :=
  [6,12,24,48,96,192,384,768].filter (fun c => c * 8 <= largest)

def bonusWindow (cards : List Nat) (digit : Nat) :=
  let width := min 3 cards.length
  (cards.drop (pick digit (cards.length - width + 1))).take width

/-- Uniformly deal nine ordinary cards to nine distinct uniformly selected cells.
The first preview is the tenth ordinary draw. -/
def opening (tape : Nat) : State := Id.run do
  let mut t := tape
  let mut bag := deck
  let mut cells := List.range 16
  let mut b := List.replicate 16 0
  for _ in List.range 9 do
    let (card, rest) := pickCard bag t
    let i := pick (t / base) cells.length
    b := b.set cells[i]! card
    cells := cells.eraseIdx i
    bag := rest
    t := t / base / base
  let (preview, rest) := pickCard bag t
  return ⟨⟨b, [preview]⟩, rest, 0, 0⟩

def ordinaryPreview (board : Board) (bag : List Nat) (pos slot ticket : Nat) : State :=
  let drawn := pickCard bag ticket
  ⟨⟨board, [drawn.1]⟩, drawn.2, (pos+1)%21, slot⟩

def bonusPreview (board : Board) (bag : List Nat) (pos slot ticket : Nat) : State :=
  ⟨⟨board, bonusWindow (bonusCards (board.foldl max 0)) ticket⟩, bag, (pos+1)%21, slot⟩

def reveal (board : Board) (bag : List Nat) (pos slot ticket : Nat) : State :=
  if pos = slot ∧ bonusCards (board.foldl max 0) ≠ [] then bonusPreview board bag pos slot ticket
  else ordinaryPreview board bag pos slot ticket

/-- One legal swipe. The four independent digits select the entry, the actual
preview value, the slot of a fresh bonus block, and the next preview. -/
def advance (s : State) (m : Slide) (t : Nat) : State :=
  let entry := m.entries[pick t m.entries.length]!
  let card := s.preview[pick (t / base) s.preview.length]!
  let board := m.board.set entry card
  if [Dir.left, .right, .up, .down].all (fun d => (slide board d).entries.isEmpty) then
    ⟨⟨board, []⟩, s.bag, s.nextPos, s.bonusSlot⟩
  else
    let slot := if s.nextPos = 0 then pick (t / base ^ 2) 21 else s.bonusSlot
    reveal board s.bag s.nextPos slot (t / base ^ 3)

/-- Decisions are evaluated up to a finite horizon. On a dead board every swipe
is blocked. A blocked swipe leaves both the game and its future tape unchanged. -/
def wins (π : Policy) : Nat → State → List (View × Dir) → Nat → Bool
  | 0, _, _, _ => false
  | n+1, s, hist, t =>
    let d := π hist s.toView
    let m := slide s.board d
    let hist' := (s.toView, d) :: hist
    if m.entries.isEmpty then wins π n s hist' t
    else if m.board.contains 12288 then true
    else wins π n (advance s m t) hist' (t / base ^ 4)

/-- Exact sum over equiprobable integers 0..n-1, without constructing a list. -/
def sumTickets (f : Nat → Nat) : Nat → Nat
  | 0 => 0
  | n+1 => sumTickets f n + f n

def startTickets := base^19
def stepTickets := base^4
def tapeCount (horizon : Nat) := startTickets * stepTickets^horizon

/-- Count winning runs, including unused tickets after a terminal decision.
Each new block supplies independent uniform digits. A blocked swipe has a
constant continuation with total multiplicity stepTickets. -/
def countFrom (π : Policy) : Nat → State → List (View × Dir) → Nat
  | 0, _, _ => 0
  | n+1, s, hist =>
    let d := π hist s.toView
    let m := slide s.board d
    let nextHist := (s.toView,d)::hist
    if m.entries.isEmpty then stepTickets * countFrom π n s nextHist
    else if m.board.contains 12288 then stepTickets^(n+1)
    else sumTickets (fun t => countFrom π n (advance s m t) nextHist) stepTickets

def winningTapes (π : Policy) (horizon : Nat) :=
  sumTickets (fun t => countFrom π horizon (opening t) []) startTickets

/-- A uniform bound on every finite-horizon reachability probability. Eventual
success is the increasing union of these events. Independent randomization by a
policy mixes deterministic policies and hence preserves a uniform upper bound. -/
def UpperBound (num den : Nat) : Prop :=
  0 < den ∧ ∀ (π : Policy) (n : Nat),
    den * winningTapes π n ≤ num * tapeCount n

end Threes
