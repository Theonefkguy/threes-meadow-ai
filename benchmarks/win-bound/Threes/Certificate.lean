import Lean

/-! Data-only interchange. The referee reconstructs kernel terms; submitting
a term never executes the submitting agent's tactics, commands or build code. -/
namespace Threes.Certificate
open Lean

inductive U where
  | zero | succ (a : U) | max (a b : U) | imax (a b : U) | param (n : Name)
  deriving Inhabited, ToJson, FromJson

def U.decode : U → Level
  | .zero => .zero
  | .succ a => .succ a.decode
  | .max a b => .max a.decode b.decode
  | .imax a b => .imax a.decode b.decode
  | .param n => .param n

def U.encode : Level → Except String U
  | .zero => pure .zero
  | .succ a => return .succ (← encode a)
  | .max a b => return .max (← encode a) (← encode b)
  | .imax a b => return .imax (← encode a) (← encode b)
  | .param n => pure (.param n)
  | .mvar _ => throw "unresolved universe"

inductive Term where
  | bound (index : Nat) | sort (level : U) | const (name : Name) (levels : List U)
  | app (f x : Term) | lam (dom body : Term) | pi (dom body : Term)
  | localLet (ty value body : Term)
  | nat (n : Nat) | str (s : String) | proj (name : Name) (i : Nat) (x : Term)
  deriving Inhabited, ToJson, FromJson

def Term.decode : Term → Expr
  | .bound i => .bvar i
  | .sort u => .sort u.decode
  | .const n us => .const n (us.map U.decode)
  | .app f x => .app f.decode x.decode
  | .lam d b => .lam .anonymous d.decode b.decode .default
  | .pi d b => .forallE .anonymous d.decode b.decode .default
  | .localLet t v b => .letE .anonymous t.decode v.decode b.decode false
  | .nat n => mkNatLit n
  | .str s => .lit (.strVal s)
  | .proj n i x => .proj n i x.decode

def Term.encode : Expr → Except String Term
  | .bvar i => pure (.bound i)
  | .sort u => return .sort (← U.encode u)
  | .const n us => return .const n (← us.mapM U.encode)
  | .app f x => return .app (← encode f) (← encode x)
  | .lam _ t b _ => return .lam (← encode t) (← encode b)
  | .forallE _ t b _ => return .pi (← encode t) (← encode b)
  | .letE _ t v b _ => return .localLet (← encode t) (← encode v) (← encode b)
  | .mdata _ x => encode x
  | .lit (.natVal n) => pure (.nat n)
  | .lit (.strVal s) => pure (.str s)
  | .proj n i x => return .proj n i (← encode x)
  | _ => throw "proof contains a free variable or metavariable"

structure Helper where
  name : Name
  levels : List Name
  type : Term
  value : Term
  theoremOnly : Bool
  deriving ToJson, FromJson

structure Submission where
  version : Nat
  numerator : Nat
  denominator : Nat
  helpers : List Helper
  proof : Term
  deriving ToJson, FromJson

end Threes.Certificate
