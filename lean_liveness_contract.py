"""Lean 4 temporal liveness & symbolic inventory contract for Strands @verified.ai_function."""

from __future__ import annotations

from pathlib import Path

from ai_functions.experimental.verified.lean import LeanProject
from ai_functions.experimental.verified.lean.project import DEFAULT_LEAN_TOOLCHAIN

LIVENESS_LEAN_SOURCE = """
inductive Action where
  | reserve (item : String)
  | chargeSucceeded (item : String)
  | chargeFailed (item : String)
  | release (item : String)
  deriving Repr, BEq, DecidableEq

inductive PolicyTree where
  | done
  | step (a : Action) (next : PolicyTree)
  | branchCharge (item : String) (onSuccess onFail : PolicyTree)
  | branchStock (item : String) (onAvailable onUnavailable : PolicyTree)
  deriving Repr, BEq, DecidableEq

abbrev InvState := List (String × Nat)

def getStock : InvState → String → Nat
  | [], _ => 0
  | (k, v) :: rest, item => if k == item then v else getStock rest item

def setStock : InvState → String → Nat → InvState
  | [], item, v => [(item, v)]
  | (k, cur) :: rest, item, v =>
    if k == item then (k, v) :: rest else (k, cur) :: setStock rest item v

def decStock (inv : InvState) (item : String) : InvState :=
  setStock inv item (getStock inv item - 1)

def incStock (inv : InvState) (item : String) : InvState :=
  setStock inv item (getStock inv item + 1)

def addUnique (x : String) (xs : List String) : List String :=
  if xs.contains x then xs else x :: xs

def itemsInAction : Action → List String
  | .reserve x         => [x]
  | .chargeSucceeded x => [x]
  | .chargeFailed x    => [x]
  | .release x         => [x]

def itemsInTree : PolicyTree → List String
  | .done => []
  | .step a next => (itemsInAction a).foldr addUnique (itemsInTree next)
  | .branchCharge item onSuccess onFail =>
    addUnique item ((itemsInTree onSuccess).foldr addUnique (itemsInTree onFail))
  | .branchStock item onAvail onUnavail =>
    addUnique item ((itemsInTree onAvail).foldr addUnique (itemsInTree onUnavail))

def allInvs : List String → List InvState
  | [] => [[]]
  | item :: rest =>
    let sub := allInvs rest
    (sub.map fun inv => (item, 1) :: inv) ++ (sub.map fun inv => (item, 0) :: inv)

def resolvesWithin : Nat → String → List Action → Bool
  | 0, _, _ => false
  | _, _, [] => false
  | k' + 1, item, .chargeSucceeded x :: rest =>
    if x == item then true else resolvesWithin k' item rest
  | k' + 1, item, .release x :: rest =>
    if x == item then true else resolvesWithin k' item rest
  | k' + 1, item, _ :: rest =>
    resolvesWithin k' item rest

def livenessSafe (k : Nat) : List Action → Bool
  | [] => true
  | .reserve x :: rest => resolvesWithin k x rest && livenessSafe k rest
  | _ :: rest          => livenessSafe k rest

def evalWithInv (inv : InvState) (payOk : Bool) : PolicyTree → Option (List Action)
  | .done => some []
  | .step (.reserve item) next =>
    if getStock inv item > 0 then
      match evalWithInv (decStock inv item) payOk next with
      | some rest => some (.reserve item :: rest)
      | none => none
    else
      none
  | .step (.release item) next =>
    match evalWithInv (incStock inv item) payOk next with
    | some rest => some (.release item :: rest)
    | none => none
  | .step a next =>
    match evalWithInv inv payOk next with
    | some rest => some (a :: rest)
    | none => none
  | .branchCharge item onSuccess onFail =>
    if payOk then
      match evalWithInv inv payOk onSuccess with
      | some rest => some (.chargeSucceeded item :: rest)
      | none => none
    else
      match evalWithInv inv payOk onFail with
      | some rest => some (.chargeFailed item :: rest)
      | none => none
  | .branchStock item onAvail onUnavail =>
    if getStock inv item > 0 then
      evalWithInv inv payOk onAvail
    else
      evalWithInv inv payOk onUnavail

def checkWorld (inv : InvState) (payOk : Bool) (t : PolicyTree) : Bool :=
  match evalWithInv inv payOk t with
  | some trace => livenessSafe 10 trace
  | none => false

def allPathsValidAndLive10 (t : PolicyTree) : Bool :=
  (allInvs (itemsInTree t)).all fun inv =>
    checkWorld inv true t && checkWorld inv false t

abbrev AllPathsLive10 (t : PolicyTree) : Prop :=
  allPathsValidAndLive10 t = true
"""


def _write_if_changed(path: Path, content: str) -> None:
    if not path.exists() or path.read_text() != content:
        path.write_text(content)


def build_lean_liveness_project() -> LeanProject:
    """Create and prepare the Lean 4 project containing the temporal liveness contract."""
    contract_dir = Path(__file__).resolve().parent / "lean_contract"
    contract_dir.mkdir(exist_ok=True)
    _write_if_changed(contract_dir / "lean-toolchain", f"{DEFAULT_LEAN_TOOLCHAIN}\n")
    _write_if_changed(
        contract_dir / "lakefile.toml",
        'name = "liveness_contract"\n\n[[lean_lib]]\nname = "Liveness"\n',
    )
    _write_if_changed(contract_dir / "Liveness.lean", LIVENESS_LEAN_SOURCE.lstrip())
    project = LeanProject(contract_dir, imports=["Liveness"])
    project.prepare()
    return project

