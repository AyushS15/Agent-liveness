"""Lean 4 temporal liveness & O(|T|) symbolic inventory contract for Strands @verified.ai_function."""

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

abbrev HeldList := List (String × Nat)

def addAvail (item : String) (avail : List String) : List String :=
  if avail.contains item then avail else item :: avail

def hasHeld (item : String) : HeldList → Bool
  | [] => false
  | (x, _) :: rest => if x == item then true else hasHeld item rest

def resolveHeld (item : String) : HeldList → HeldList
  | [] => []
  | (x, rem) :: rest =>
    if x == item then rest else (x, rem) :: resolveHeld item rest

def tickHeld : HeldList → Option HeldList
  | [] => some []
  | (_, 0) :: _ => none
  | (x, rem + 1) :: rest =>
    match tickHeld rest with
    | some rest' => some ((x, rem) :: rest')
    | none => none

/-- Single-pass O(|T|) symbolic verifier:
    - `avail`: items proven in-stock on this branch via `branchStock`
    - `held`: reserved items paired with remaining step budget (<= 10)
    Starts at `avail = []`, `held = []`, so passing implies safety & liveness
    for ALL possible initial inventories without 2^n world enumeration. -/
def checkSafe (avail : List String) (held : HeldList) : PolicyTree → Bool
  | .done => held.isEmpty
  | .step (.reserve item) next =>
    if avail.contains item then
      match tickHeld held with
      | some held' => checkSafe (avail.erase item) ((item, 10) :: held') next
      | none => false
    else
      false
  | .step (.release item) next =>
    if hasHeld item held then
      match tickHeld (resolveHeld item held) with
      | some held' => checkSafe (addAvail item avail) held' next
      | none => false
    else
      false
  | .step _ next =>
    match tickHeld held with
    | some held' => checkSafe avail held' next
    | none => false
  | .branchCharge item onSuccess onFail =>
    if hasHeld item held then
      let okBranch :=
        match tickHeld (resolveHeld item held) with
        | some held' => checkSafe avail held' onSuccess
        | none => false
      let failBranch :=
        match tickHeld held with
        | some held' => checkSafe avail held' onFail
        | none => false
      okBranch && failBranch
    else
      false
  | .branchStock item onAvail onUnavail =>
    checkSafe (addAvail item avail) held onAvail &&
    checkSafe (avail.erase item) held onUnavail

def buyOrElse (item : String) (onSuccess onUnavailable : PolicyTree) : PolicyTree :=
  .branchStock item
    (.step (.reserve item)
      (.branchCharge item onSuccess (.step (.release item) onUnavailable)))
    onUnavailable

abbrev AllPathsLive10 (t : PolicyTree) : Prop :=
  checkSafe [] [] t = true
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
