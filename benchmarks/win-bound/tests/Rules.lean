import Threes.Conservation
open Threes
set_option maxRecDepth 100000
set_option maxHeartbeats 0

private def rowBoard (r : List Nat) := r ++ List.replicate 12 0
example : (slide (rowBoard [3,3,3,3]) .left).board = rowBoard [6,3,3,0] := by decide
example : (slide (rowBoard [1,2,0,3]) .right).board = rowBoard [0,1,2,3] := by decide
example : (slide (rowBoard [0,0,0,6]) .left).board = rowBoard [0,0,6,0] := by decide
example : (slide (rowBoard [3,3,0,0]) .left).entries = [3] := by decide
example : (slide (rowBoard [1,1,0,0]) .left).entries = [] := by decide
example : bonusCards 47 = [] ∧ bonusCards 48 = [6] := by decide
example : bonusWindow (bonusCards 6144) 5 = [192,384,768] := by decide
example : (opening 0).board = [1,1,1,1,2,2,2,2,3,0,0,0,0,0,0,0] ∧
    (opening 0).preview = [3] ∧ (opening 0).bag = [3,3] := by decide
example : wins (fun _ _ => .left) 1 ⟨⟨rowBoard [6144,6144,0,0], [1]⟩,deck,0,0⟩ [] 0 := by decide
example : wins (fun _ _ => .left) 2 ⟨⟨List.replicate 16 1, [2]⟩,deck,0,0⟩ [] 0 = false := by decide
private def sample : State := ⟨⟨rowBoard [0,48,0,0],[2]⟩,[1,3],0,0⟩
private def spawned := advance sample (slide sample.board .left) 0
example : spawned.board = rowBoard [48,0,0,2] ∧ spawned.preview = [6] ∧ spawned.bag = [1,3] := by decide
private def normal := advance {sample with nextPos := 20,bonusSlot := 3} (slide sample.board .left) 0
example : normal.preview = [1] ∧ normal.bag = [3] ∧ normal.nextPos = 0 := by decide
