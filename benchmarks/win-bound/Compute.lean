import Threes.V71
def main : IO UInt32 := do
  let r := Threes.V71.compute
  IO.println s!"entries={r.entries} min={r.least} max={r.greatest}"
  return if r == ⟨17112,1085368,1098997⟩ then 0 else 1
