import Threes.Certificate
import Threes.Trusted

open Lean Threes.Certificate

private def checked (env : Environment) (d : Declaration) : IO Environment :=
  match env.addDeclCore 100000000 d none true with
  | .ok env' => pure env'
  | .error e => do throw <| IO.userError (← (e.toMessageData {}).toString)

def main (args : List String) : IO UInt32 := do
  let (tableOnly, file) ← match args with
    | [file] => pure (false, file)
    | ["v71-table", file] => pure (true, file)
    | _ => throw <| IO.userError "usage: judge [v71-table] FILE.json"
  let payload ← IO.FS.readFile file
  let s : Submission ← IO.ofExcept <| (Json.parse payload).bind fromJson?
  unless s.version == 1 && s.denominator > 0 && s.numerator <= s.denominator do
    throw <| IO.userError "invalid version or probability"
  initSearchPath (← findSysroot)
  -- No modules or paths are selected by the submission.
  let modules := if tableOnly then #[{ module := `Threes.Trusted }, { module := `Threes.V71Numeric }]
    else #[{ module := `Threes.Trusted }]
  let mut env ← importModules modules {} 0
  for h in s.helpers do
    unless (`Candidate).isPrefixOf h.name && !env.contains h.name do
      throw <| IO.userError s!"unexpected or duplicate helper name: {h.name}"
    let common : ConstantVal := ⟨h.name, h.levels, h.type.decode⟩
    let d := if h.theoremOnly then Declaration.thmDecl { common with value := h.value.decode }
      else Declaration.defnDecl { common with value := h.value.decode, hints := .abbrev, safety := .safe }
    env ← checked env d
  let target := if tableOnly then `Threes.V71.TableUpper else `Threes.UpperBound
  let goal := mkApp2 (mkConst target) (mkNatLit s.numerator) (mkNatLit s.denominator)
  let name := `Threes.acceptedSubmission
  env ← checked env <| .thmDecl { name, levelParams := [], type := goal, value := s.proof.decode }
  let (axioms, _) ← (Lean.collectAxioms name : CoreM _).toIO
    { fileName := "<referee>", fileMap := default } { env }
  for ax in axioms do
    unless [`propext, `Quot.sound, `Classical.choice].contains ax || (tableOnly && ax == `Lean.ofReduceBool) do
      throw <| IO.userError s!"unapproved axiom: {ax}"
  let status := if tableOnly then "component-verified" else "accepted"
  IO.println <| (Json.mkObj [("status", toJson status), ("target", toJson target.toString), ("numerator", toJson s.numerator),
    ("denominator", toJson s.denominator), ("axioms", toJson axioms)]).compress
  return 0
