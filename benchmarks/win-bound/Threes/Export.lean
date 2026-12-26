import Threes.Certificate
import Threes.Trusted

open Lean Elab Command Threes.Certificate

private def unpack (env : Environment) (name : Name) : Except String (ConstantVal × Expr × Bool) := do
  match env.find? name with
  | some (.thmInfo d) => return (d.toConstantVal, d.value, true)
  | some (.defnInfo d) => return (d.toConstantVal, d.value, false)
  | _ => throw s!"expected a theorem or definition: {name}"

private partial def gather (env : Environment) (name : Name) (acc : List Helper) :
    Except String (List Helper) := do
  if !(`Candidate).isPrefixOf name || acc.any (·.name == name) then return acc
  let (d, value, prop) ← unpack env name
  let mut tail := acc
  for dep in d.type.getUsedConstants ++ value.getUsedConstants do
    tail ← gather env dep tail
  return tail ++ [⟨name, d.levelParams, ← Term.encode d.type, ← Term.encode value, prop⟩]

/-- Run on the author's machine. Only the resulting JSON is handed to the referee. -/
elab "#export_bound " n:ident " as " num:num "/" den:num " to " file:str : command => do
  let env ← getEnv
  let data : Except String Submission := do
    let (_, value, _) ← unpack env n.getId
    let mut helpers := []
    for dep in value.getUsedConstants do
      helpers ← gather env dep helpers
    return ⟨1, num.getNat, den.getNat, helpers, ← Term.encode value⟩
  match data with
  | .error err => throwError "{err}"
  | .ok s => IO.FS.writeFile file.getString ((toJson s).compress ++ "\n")
