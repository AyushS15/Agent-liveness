"""Controlled Ablations: Outer-Loop Memory Evolution for Agent Liveness (Lecture 8, Slides 25-27).

Evaluates what TextGradOptimizer + JSONMemoryBackend stores in `reasoning_steps` across 3 ablations:
  1. Ablation 1 (No Post-Conditions): Planner runs WITHOUT Dogwood verification.
  2. Ablation 2 (Simple Shopping + Dogwood): Simplest `shopping` scenario with Dogwood post_conditions.
  3. Ablation 3 (Complex Shopping/Checkout + Dogwood): Multi-resource bundle & promo coupling with Dogwood.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from ai_functions import ai_function
from ai_functions.memory import JSONMemoryBackend
from ai_functions.optimizer import TextGradOptimizer
from pydantic import BaseModel, Field
from strands.models.ollama import OllamaModel

from dogwood_bridge import ExecutionPlan
from transductive_shopping import (
    StoreEnvironment,
    audit_tracker,
    execute_verified_plan,
    verify_plan_with_dogwood,
)

MEMORY_DIR = Path("memory_ablations")


class ReasoningMemory(BaseModel):
    """Memory schema storing ONLY generalizable reasoning steps taken by the AI function."""

    reasoning_steps: str = Field(
        "No prior reasoning steps recorded.",
        description=(
            "Bullet list (MAX 10 items) of general, reusable reasoning steps taken by the planning AI function "
            "when constructing transactional action plans. Keep only patterns that repeat across tasks; "
            "do not include specific item IDs (like gpu-4090) or cart IDs."
        ),
    )


def make_ollama_model(model_id: str = "qwen3:8b", host: str = "http://localhost:11434") -> OllamaModel:
    return OllamaModel(
        host=host,
        model_id=model_id,
        temperature=0.2,
        additional_args={"think": False},
        options={"temperature": 0.2, "num_predict": 2048},
    )


def build_planner(model: OllamaModel, use_post_conditions: bool):
    """Build @ai_function planner with or without Dogwood post_conditions."""
    post_conds = [verify_plan_with_dogwood] if use_post_conditions else []

    @ai_function(
        model=model,
        post_conditions=post_conds,
        max_attempts=4,
    )
    def propose_plan_with_memory(
        user_request: str,
        prior_reasoning: str = "No prior reasoning steps recorded.",
    ) -> ExecutionPlan:
        """You are an autonomous transactional planning compiler.
        Your output is a structured ExecutionPlan of typed action steps.
        Do NOT output conversational prose or thinking blocks. Output the plan directly.

        Prior Reasoning Steps Learned from Past Runs:
        {prior_reasoning}

        Domain Action Specifications:
          - ReserveItem(item_id: str): Reserve item inventory hold for checkout.
          - ChargePayment(item_id: str, card_description: str, is_valid_payment: bool, delta: float, max_retries: int): Charge payment.
              * is_valid_payment MUST be True for active/valid cards ('card in use', 'card used yesterday', 'valid').
              * is_valid_payment MUST be False for expired/invalid/declined cards ('expired card', 'expired yesterday').
              * Use delta=0.05, max_retries=1 for deterministic runs.
          - ReleaseItem(item_id: str): Release held inventory back to stock if payment fails or item is not bought.
          - ApplyPromo(code: str, cart_id: str): Apply a single-use discount code (ONLY if user asks for a promo code).
          - ReleasePromo(code: str, cart_id: str): Release promo code back to user on checkout failure.
          - RedeemPromo(code: str, cart_id: str): Finalize promo code redemption on checkout completion.

        Goal: Compile a plan to fulfill the user request:
        {user_request}
        """

    return propose_plan_with_memory


def summarize_store_leaks(store: StoreEnvironment) -> str:
    leaks = []
    if store.reserved_items:
        leaks.append(f"leaked_reserved_items={sorted(store.reserved_items)}")
    if store.applied_promos:
        leaks.append(f"leaked_applied_promos={sorted(store.applied_promos)}")
    return ", ".join(leaks) if leaks else "0 leaked holds"


def print_memory_file(path: Path, label: str) -> None:
    print(f"\n--- [{label}] Stored JSON Memory ({path}) ---")
    if path.exists():
        print(path.read_text())
    else:
        print("(Memory file does not exist)")


async def run_single_traced_episode(
    planner: Any,
    memory: JSONMemoryBackend,
    optimizer: TextGradOptimizer,
    prompt: str,
    scenario: str,
    use_post_conditions: bool,
    run_optimizer: bool = True,
) -> dict[str, Any]:
    """Run one traced planning episode, execute on StoreEnvironment, and optionally step TextGradOptimizer."""
    audit_tracker.reset(scenario=scenario)
    recalled = await memory.recall("reasoning_steps")

    result = await planner.trace(
        user_request=prompt,
        prior_reasoning=recalled,
    )
    plan: ExecutionPlan = result.value
    plan.scenario = scenario

    env = StoreEnvironment()
    env.reset()
    execute_verified_plan(plan, env)
    leak_summary = summarize_store_leaks(env)

    turns_taken = len(audit_tracker.attempts) if use_post_conditions else 1
    turn1_passed = (turns_taken == 1) and (not env.reserved_items) and (not env.applied_promos)

    if use_post_conditions and audit_tracker.attempts:
        failed_diags = [
            f"Turn #{att['turn']}: {att['diagnostic']}"
            for att in audit_tracker.attempts
            if not att["is_valid"]
        ]
        if failed_diags:
            feedback = "\n".join(failed_diags)
        else:
            feedback = "APPROVED (All temporal obligations satisfied)"
    else:
        # No post-condition mode: pure raw execution trace only
        feedback = str(env.execution_trace)

    if run_optimizer:
        await optimizer.step(result, feedback, backends=[memory])

    return {
        "prompt": prompt,
        "turns": turns_taken,
        "turn1_passed": turn1_passed,
        "reasoning": plan.reasoning,
        "leaks": leak_summary,
        "steps": [f"{s.action}({s.resource_id})" for s in plan.steps],
    }


async def run_ablation_1(model: OllamaModel) -> dict[str, Any]:
    """Ablation 1: NO post_conditions checks — observe what TextGrad stores without formal liveness feedback."""
    print("\n" + "#" * 78)
    print("ABLATION 1: NO POST-CONDITION CHECKS (Raw Planner + Store Outcome Only)")
    print("#" * 78)
    mem_path = MEMORY_DIR / "ablation1_no_postcond.json"
    if mem_path.exists():
        mem_path.unlink()

    memory = JSONMemoryBackend(ReasoningMemory, actor_id="planner_no_postcond", path=mem_path, model=model)
    optimizer = TextGradOptimizer(model=model)
    planner = build_planner(model, use_post_conditions=False)

    prompt = "Reserve both item gpu-4090 and item cpu-7950x. Then buy item gpu-4090 using card in use."
    ep1 = await run_single_traced_episode(planner, memory, optimizer, prompt, "shopping", use_post_conditions=False)
    memory.close()
    print_memory_file(mem_path, "Ablation 1 Memory")
    return {"episode": ep1, "memory_value": memory.dump().model_dump()}


async def run_ablation_2(model: OllamaModel) -> dict[str, Any]:
    """Ablation 2: Simple `shopping` scenario WITH Dogwood post_conditions."""
    print("\n" + "#" * 78)
    print("ABLATION 2: SIMPLE `shopping` SCENARIO WITH DOGWOOD POST-CONDITIONS")
    print("#" * 78)
    mem_path = MEMORY_DIR / "ablation2_simple_shopping.json"
    if mem_path.exists():
        mem_path.unlink()

    memory = JSONMemoryBackend(ReasoningMemory, actor_id="planner_simple", path=mem_path, model=model)
    optimizer = TextGradOptimizer(model=model)
    planner = build_planner(model, use_post_conditions=True)

    # Epoch 1: Simple expired card prompt (post_condition ensures ReleaseItem rollback)
    ep1 = await run_single_traced_episode(
        planner,
        memory,
        optimizer,
        "Buy item gpu-4090 using card that expired yesterday.",
        "shopping",
        use_post_conditions=True,
    )
    memory.close()
    print_memory_file(mem_path, "Ablation 2 Memory (After Epoch 1)")

    # Epoch 2: Unseen simple prompt with run_optimizer=True to test whether optimizer self-heals memory
    ep2 = await run_single_traced_episode(
        planner,
        memory,
        optimizer,
        "Buy item cpu-7950x using card that expired 2 months ago.",
        "shopping",
        use_post_conditions=True,
        run_optimizer=True,
    )
    memory.close()
    print_memory_file(mem_path, "Ablation 2 Memory (After Epoch 2 Optimizer)")

    # Epoch 3: Fresh unseen simple prompt conditioned on Epoch 2 updated memory
    ep3 = await run_single_traced_episode(
        planner,
        memory,
        optimizer,
        "Buy item gpu-4090 using card that expired last week.",
        "shopping",
        use_post_conditions=True,
        run_optimizer=False,
    )
    return {"epoch1": ep1, "epoch2": ep2, "epoch3": ep3, "memory_value": memory.dump().model_dump()}


async def run_ablation_3(model: OllamaModel) -> dict[str, Any]:
    """Ablation 3: Complex multi-resource `checkout` scenarios WITH Dogwood post_conditions."""
    print("\n" + "#" * 78)
    print("ABLATION 3: COMPLEX MULTI-RESOURCE SCENARIO WITH DOGWOOD POST-CONDITIONS")
    print("#" * 78)
    mem_path = MEMORY_DIR / "ablation3_complex_shopping.json"
    if mem_path.exists():
        mem_path.unlink()

    memory = JSONMemoryBackend(ReasoningMemory, actor_id="planner_complex", path=mem_path, model=model)
    optimizer = TextGradOptimizer(model=model)
    planner = build_planner(model, use_post_conditions=True)

    # Epoch 1A: Bundle asymmetry
    ep1a = await run_single_traced_episode(
        planner,
        memory,
        optimizer,
        "Reserve both item gpu-4090 and item cpu-7950x. Then buy item gpu-4090 using card in use.",
        "checkout",
        use_post_conditions=True,
    )
    # Epoch 1B: Cross-resource promo coupling
    ep1b = await run_single_traced_episode(
        planner,
        memory,
        optimizer,
        "Checkout cart c1: apply promo code SAVE20 and purchase item gpu-4090 using card that expired yesterday.",
        "checkout",
        use_post_conditions=True,
    )
    memory.close()
    print_memory_file(mem_path, "Ablation 3 Memory (After Complex Runs)")

    # Epoch 2: Test unseen complex prompt conditioned on evolved memory
    ep2 = await run_single_traced_episode(
        planner,
        memory,
        optimizer,
        "Reserve both item cpu-7950x and item gpu-4090, apply promo code SAVE20 on cart c1, and only buy cpu-7950x with card in use.",
        "checkout",
        use_post_conditions=True,
        run_optimizer=False,
    )
    return {"epoch1_bundle": ep1a, "epoch1_coupling": ep1b, "epoch2_unseen": ep2, "memory_value": memory.dump().model_dump()}


async def main() -> None:
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    model = make_ollama_model()

    r1 = await run_ablation_1(model)
    r2 = await run_ablation_2(model)
    r3 = await run_ablation_3(model)

    print("\n" + "=" * 78)
    print("CONTROLLED ABLATION SUMMARY")
    print("=" * 78)
    print(f"Ablation 1 (No Post-Cond)     | Turns: {r1['episode']['turns']} | Leaks: {r1['episode']['leaks']}")
    print(f"Ablation 2 (Simple Ep 1/2/3)  | Ep1: {r2['epoch1']['turns']} -> Ep2: {r2['epoch2']['turns']} -> Ep3: {r2['epoch3']['turns']} turns | Ep3 Leaks: {r2['epoch3']['leaks']}")
    print(f"Ablation 3 (Complex Ep1A/1B)  | Ep1A Turns: {r3['epoch1_bundle']['turns']}, Ep1B Turns: {r3['epoch1_coupling']['turns']} -> Ep2 Unseen Turns: {r3['epoch2_unseen']['turns']} | Ep2 Leaks: {r3['epoch2_unseen']['leaks']}")


if __name__ == "__main__":
    asyncio.run(main())
