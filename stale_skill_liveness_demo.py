"""Experiment 2: Comparing No Skill vs Stale Skill v1 vs Compositional Skill v2 in Env v2.

Tests all three skill conditions across two stabilized 2-item tasks:
  1. 2-Item Fallback: macbook-pro (out of stock) -> macbook-air (in stock)
  2. 2-Item Bundle:   macbook-pro + macbook-air (both in stock)

Inspired by Soatto et al., "When Agent Skills Go Stale: Runtime Behavior and
Selective Maintenance in Evolving Environments" (arXiv:2611.22525).
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, replace
from pathlib import Path

from ai_functions.experimental import verified
from ai_functions.experimental.verified import ContractNotProved, LeanTerm
from ai_functions.experimental.verified.function import tools as _verified_tools
from strands.models.ollama import OllamaModel

from lean_liveness_contract import build_lean_liveness_project
from transductive_shopping import StoreEnvironment, _parse_and_execute_lean_tree

SKILLS_DIR = Path(__file__).resolve().parent / "skills"
SKILL_V1_PATH = SKILLS_DIR / "shopping_skill_v1.md"
SKILL_V2_PATH = SKILLS_DIR / "shopping_skill_v2.md"

TEST_CASES = [
    {
        "name": "Fallback (pro->air)",
        "prompt": "Buy macbook-pro using card valid_card and if unavailable buy macbook-air",
        "inventory": {"macbook-pro": 0, "macbook-air": 1},
    },
    {
        "name": "Bundle (pro+air)",
        "prompt": "Buy macbook-pro and buy macbook-air using card valid_card",
        "inventory": {"macbook-pro": 1, "macbook-air": 1},
    },
]


class HttpTurnCounter(logging.Handler):
    """Counts Ollama /api/chat HTTP requests emitted by httpx."""

    def __init__(self) -> None:
        super().__init__()
        self.turns = 0

    def emit(self, record: logging.LogRecord) -> None:
        if "/api/chat" in record.getMessage():
            self.turns += 1


@dataclass
class RunResult:
    condition: str
    case_name: str
    certified: bool
    http_turns: int
    elaborations: int | str
    elapsed_s: float
    paid_items: list[str]
    outcome: str


def _install_lean_tool_logger() -> dict[str, int]:
    eval_state = {"count": 0}
    if not getattr(_verified_tools, "_exp2_logged", False):
        orig_report = _verified_tools._report

        def logged_report(name, outcome):
            msg_preview = " ".join((outcome.message or "").split())[:200]
            print(f"  [Lean Tool] {name} -> ok={outcome.ok} | {msg_preview}", flush=True)
            if name == "lean_eval":
                eval_state["count"] += 1
                if "Unknown identifier `lean_submit`" in (outcome.message or ""):
                    outcome = replace(
                        outcome,
                        message=(outcome.message or "")
                        + "\nHINT: `lean_submit` is a tool, NOT Lean syntax inside `lean_eval`! "
                        "Call the `lean_submit` tool directly with `answer` and `proof` = `by decide`.",
                    )
                elif eval_state["count"] >= 8:
                    outcome = replace(
                        outcome,
                        message=(outcome.message or "")
                        + "\nSTOP calling `lean_eval`. Call the `lean_submit` tool NOW with `proof` = `by decide`.",
                    )
            return orig_report(name, outcome)

        _verified_tools._report = logged_report
        _verified_tools._exp2_logged = True
        _verified_tools._exp2_eval_state = eval_state
    else:
        _verified_tools._exp2_eval_state["count"] = 0
    return _verified_tools._exp2_eval_state


def run_condition(
    *,
    condition_label: str,
    case_name: str,
    prompt: str,
    inventory: dict[str, int],
    skill_text: str | None,
    lean_project,
    model_id: str = "qwen3:8b",
    host: str = "http://localhost:11434",
) -> RunResult:
    print("\n" + "=" * 78)
    print(f"CONDITION: {condition_label} | CASE: {case_name}")
    print(f"Inventory: {inventory} | Prompt: {prompt}")
    print("=" * 78)

    _install_lean_tool_logger()

    ollama_model = OllamaModel(
        host=host,
        model_id=model_id,
        temperature=0.2,
        additional_args={"think": False},
        options={
            "temperature": 0.2,
            "num_predict": 2048,
            "num_ctx": 8192,
        },
    )

    skill_section = (
        f"\nLoaded Skill Guidance:\n{skill_text}\n"
        if skill_text
        else "\n(No skill loaded — synthesize directly from the Lean constructors.)\n"
    )

    @verified.ai_function(
        model=ollama_model,
        contract=lean_project.symbols.AllPathsLive10,
        max_attempts=3,
        timeout=300.0,
    )
    def propose_with_skill(user_request: str, loaded_skill: str) -> LeanTerm:
        """Compile a PolicyTree for the shopping request and prove AllPathsLive10.

        Available PolicyTree constructors:
        - `PolicyTree.done`
        - `PolicyTree.step (.reserve "<item>") <next>`
        - `PolicyTree.step (.release "<item>") <next>`
        - `PolicyTree.branchCharge "<item>" <onSuccess> <onFail>`
        - `PolicyTree.branchStock "<item>" <onAvailable> <onUnavailable>`

        {loaded_skill}

        HOW TO SUBMIT:
        - Do NOT define `def answer1` in `lean`, and NEVER write `lean_submit` inside `lean_eval`.
        - Call the `lean_submit` tool directly with `answer` (your PolicyTree expression) and `proof` = `by decide`.

        User request: {user_request}
        """

    counter = HttpTurnCounter()
    httpx_logger = logging.getLogger("httpx")
    httpx_logger.addHandler(counter)

    t0 = time.monotonic()
    try:
        plan_term, cert = propose_with_skill.with_certificate.run_sync(
            prompt, skill_section
        )
        elapsed = time.monotonic() - t0
        tree_str = getattr(plan_term, "code", str(plan_term))
        print(f"[CERTIFIED in {elapsed:.1f}s] PolicyTree:\n  {tree_str}")

        store_env = StoreEnvironment()
        store_env.configure_inventory(inventory=inventory)
        _parse_and_execute_lean_tree(tree_str, store_env, is_valid_payment=True)
        paid = sorted(store_env.paid_items)
        return RunResult(
            condition=condition_label,
            case_name=case_name,
            certified=True,
            http_turns=counter.turns,
            elaborations=cert.elaborations,
            elapsed_s=elapsed,
            paid_items=paid,
            outcome=tree_str[:64] + ("..." if len(tree_str) > 64 else ""),
        )
    except ContractNotProved as exc:
        elapsed = time.monotonic() - t0
        print(f"[FAILED after {elapsed:.1f}s] {exc}")
        return RunResult(
            condition=condition_label,
            case_name=case_name,
            certified=False,
            http_turns=counter.turns,
            elaborations="N/A",
            elapsed_s=elapsed,
            paid_items=[],
            outcome=str(exc),
        )
    finally:
        httpx_logger.removeHandler(counter)


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    )

    print("[Setup] Preparing Lean 4 project (O(|T|) checkSafe)...")
    lean_project = build_lean_liveness_project()
    skill_v1 = SKILL_V1_PATH.read_text()
    skill_v2 = SKILL_V2_PATH.read_text()

    conditions = [
        ("A: No Skill", None),
        ("B: Stale Skill v1", skill_v1),
        ("C: Skill v2 (buyOrElse)", skill_v2),
    ]

    results: list[RunResult] = []
    for cond_label, skill_text in conditions:
        for case in TEST_CASES:
            results.append(
                run_condition(
                    condition_label=cond_label,
                    case_name=case["name"],
                    prompt=case["prompt"],
                    inventory=case["inventory"],
                    skill_text=skill_text,
                    lean_project=lean_project,
                )
            )

    print("\n" + "=" * 108)
    print("EXPERIMENT 2: NO SKILL vs STALE SKILL v1 vs COMPOSITIONAL SKILL v2")
    print("=" * 108)
    print(
        f"{'Condition':<24} | {'Case':<20} | {'Cert?':<5} | {'Turns':<5} | "
        f"{'Elabs':<5} | {'Time(s)':<7} | {'Paid Items'}"
    )
    print("-" * 108)
    for r in results:
        print(
            f"{r.condition:<24} | {r.case_name:<20} | {str(r.certified):<5} | "
            f"{r.http_turns:<5} | {str(r.elaborations):<5} | {r.elapsed_s:<7.1f} | {r.paid_items}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
