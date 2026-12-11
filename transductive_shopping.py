"""Transductive Shopping Agent: Plan synthesis with Dogwood trace-check verification.

Key Capabilities:
  1. Pure Plan-Level Liveness: Evaluates chronological step reachability (no wall-clock seconds).
  2. Multi-Scenario Governance: Supports Inventory Holds and Single-Use Promo Code Holds.
  3. Multi-Turn Self-Correction Tracking: Explicitly demonstrates and audits convergence across multiple turns (k > 1).
  4. Strongly-Typed Action Schemas: Constrains LLM generation with Pydantic Discriminated Unions.
  5. Semantic Payment Grounding: Handles natural language payment validity ('card in use' vs 'expired card').
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from dataclasses import dataclass, field
from typing import Any

from ai_functions import ai_function
from ai_functions.experimental.verified import LeanTerm
from strands.models.ollama import OllamaModel

from dogwood_bridge import (
    ActionStep,
    ApplyPromo,
    ChargePayment,
    ExecutionPlan,
    RedeemPromo,
    ReleaseItem,
    ReleasePromo,
    ReserveItem,
    check_plan_liveness,
)

DEFAULT_PROMPT = "Buy gpu-4090 using card in use."


def compute_pac_retries(p: float, delta: float) -> int:
    """Compute the minimum PAC retry horizon N = ceil(ln(delta) / ln(1 - p))."""
    if p <= 0 or p >= 1 or delta <= 0 or delta >= 1:
        return 1
    return int(math.ceil(math.log(delta) / math.log(1.0 - p)))


@dataclass
class StoreEnvironment:
    """Stateful mock store for executing verified plans across multiple shopping domains."""

    inventory: dict[str, int] = field(
        default_factory=lambda: {"gpu-4090": 1, "gpu-3560": 1, "cpu-7950x": 1}
    )
    initial_inventory: dict[str, int] = field(
        default_factory=lambda: {"gpu-4090": 1, "gpu-3560": 1, "cpu-7950x": 1}
    )
    reserved_items: set[str] = field(default_factory=set)
    paid_items: set[str] = field(default_factory=set)

    # Promo code state
    applied_promos: set[str] = field(default_factory=set)
    redeemed_promos: set[str] = field(default_factory=set)

    # Stochastic environment flakiness (1.0 = deterministic; e.g. 0.01 for 99% network drop)
    payment_success_prob: float = 1.0

    execution_trace: list[tuple[str, str, str]] = field(default_factory=list)

    def configure_inventory(
        self,
        out_of_stock: list[str] | None = None,
        inventory: dict[str, int] | None = None,
    ) -> None:
        self.initial_inventory = (
            dict(inventory)
            if inventory is not None
            else {"gpu-4090": 1, "gpu-3560": 1, "cpu-7950x": 1}
        )
        for item in out_of_stock or []:
            self.initial_inventory[item] = 0
        self.reset()

    def check_stock(self, item: str) -> int:
        """Read-only inventory lookup (safe to call during planning without mutating state)."""
        return self.inventory.get(item, 0)

    def reset(self) -> None:
        self.inventory = dict(self.initial_inventory)
        self.reserved_items.clear()
        self.paid_items.clear()
        self.applied_promos.clear()
        self.redeemed_promos.clear()
        self.execution_trace.clear()

    def print_state(self, label: str) -> None:
        print(f"\n[{label}] Final Store State:")
        print(f"  inventory      : {self.inventory}")
        print(f"  reserved_items : {sorted(self.reserved_items)}")
        print(f"  paid_items     : {sorted(self.paid_items)}")
        print(f"  applied_promos : {sorted(self.applied_promos)}")
        print(f"  redeemed_promos: {sorted(self.redeemed_promos)}")
        print(f"  executed trace : {self.execution_trace}")


env = StoreEnvironment()


class AttemptAuditTracker:
    """Tracks and logs each iteration of the @ai_function self-correction loop."""

    def __init__(self) -> None:
        self.attempts: list[dict[str, Any]] = []
        self.active_scenario: str | None = None

    def reset(self, scenario: str | None = None) -> None:
        self.attempts.clear()
        self.active_scenario = scenario

    def audit_plan(self, plan: ExecutionPlan) -> None:
        turn = len(self.attempts) + 1
        scen = self.active_scenario or plan.scenario
        is_valid, diagnostic, report = check_plan_liveness(plan, scenario=scen)

        record = {
            "turn": turn,
            "plan": plan,
            "is_valid": is_valid,
            "diagnostic": diagnostic,
            "report": report,
        }
        self.attempts.append(record)

        print(f"\n{'=' * 72}")
        print(f"DOGWOOD AUDIT GATE (Turn #{turn}) — Scenario: '{scen}'")
        print(f"{'=' * 72}")
        print(f"Candidate Plan ({len(plan.steps)} steps):")
        for idx, step in enumerate(plan.steps):
            if isinstance(step, (ReserveItem, ReleaseItem)):
                details = f"itemId={step.item_id}"
            elif isinstance(step, ChargePayment):
                details = f"itemId={step.item_id}, card='{step.card_description}', valid={step.is_valid_payment}"
            elif isinstance(step, (ApplyPromo, ReleasePromo, RedeemPromo)):
                details = f"code={step.code}, cartId={step.cart_id}"
            else:
                details = ""
            print(f"  Step {idx}: {step.action}({step.resource_id}) [{details}]")

        if not is_valid:
            print(f"\n[Dogwood Verdict] REJECTED (Liveness Violation)")
            print(diagnostic)
            print("  -> Intercepted by post_condition! Triggering self-correction loop...\n")
            assert is_valid, (
                f"DOGWOOD POLICY REJECTION (Turn #{turn}):\n{diagnostic}\n"
                f"Contract: You must resolve all initiated obligations within 10 steps on this execution path.\n"
                f"If payment is invalid or expired, you must include a ReleaseItem step for the item."
            )

        print(f"\n[Dogwood Verdict] APPROVED (All temporal obligations satisfied)")


audit_tracker = AttemptAuditTracker()


def verify_plan_with_dogwood(plan: ExecutionPlan) -> None:
    """Post-condition gate callback attached to @ai_function."""
    audit_tracker.audit_plan(plan)


def execute_verified_plan(plan: ExecutionPlan, store: StoreEnvironment) -> None:
    """Deterministically execute an authorized plan against the store environment."""
    print("\n" + "=" * 72)
    print(f"EXECUTING VERIFIED PLAN ON REAL STORE ENVIRONMENT (Scenario: {plan.scenario})")
    print("=" * 72)

    for idx, step in enumerate(plan.steps):
        action = step.action
        res_id = step.resource_id

        # --- Inventory Domain Actions ---
        if isinstance(step, ReserveItem):
            if store.inventory.get(res_id, 0) <= 0:
                res = f"OUT_OF_STOCK: {res_id}"
            else:
                store.inventory[res_id] -= 1
                store.reserved_items.add(res_id)
                res = f"RESERVED: {res_id}"
            store.execution_trace.append(("ReserveItem", res_id, res))
            print(f"  [Exec #{idx}] ReserveItem('{res_id}') -> {res}")

        elif isinstance(step, ChargePayment):
            card_desc = step.card_description
            if not step.is_valid_payment:
                res = f"PAYMENT_FAILED: Card '{card_desc}' is invalid or expired."
            elif res_id not in store.reserved_items:
                res = "ERROR: Must reserve item before charging."
            else:
                p = store.payment_success_prob
                delta = getattr(step, "delta", 0.05)
                n_required = getattr(step, "max_retries", None) or compute_pac_retries(p, delta)
                target_confidence = 1.0 - delta

                # Stochastic execution loop across computed PAC trials
                paid = False
                trials_needed = 0
                for trial in range(1, n_required + 1):
                    trials_needed = trial
                    if random.random() <= p:
                        paid = True
                        break

                if paid:
                    store.reserved_items.remove(res_id)
                    store.paid_items.add(res_id)
                    res = (
                        f"PAID: {res_id} (succeeded on trial #{trials_needed} / {n_required} required, "
                        f"p={p}, target_confidence={target_confidence:.1%})"
                    )
                else:
                    res = (
                        f"PAYMENT_FAILED: Exhausted all {n_required} trials without success "
                        f"(trials_attempted={trials_needed}/{n_required}, p={p}, target_confidence={target_confidence:.1%})."
                    )

            store.execution_trace.append(("ChargePayment", res_id, res))
            print(
                f"  [Exec #{idx}] ChargePayment('{res_id}', card='{card_desc}', valid={step.is_valid_payment}) -> {res}"
            )

        elif isinstance(step, ReleaseItem):
            if res_id in store.reserved_items:
                store.reserved_items.remove(res_id)
                store.inventory[res_id] += 1
                res = f"RELEASED: {res_id}"
            else:
                res = f"NO_HOLD_FOUND: {res_id} (already paid or released)"
            store.execution_trace.append(("ReleaseItem", res_id, res))
            print(f"  [Exec #{idx}] ReleaseItem('{res_id}') -> {res}")

        # --- Promo Code Domain Actions ---
        elif isinstance(step, ApplyPromo):
            store.applied_promos.add(res_id)
            res = f"PROMO_APPLIED: {res_id}"
            store.execution_trace.append(("ApplyPromo", res_id, res))
            print(f"  [Exec #{idx}] ApplyPromo('{res_id}') -> {res}")

        elif isinstance(step, RedeemPromo):
            if res_id in store.applied_promos:
                store.applied_promos.remove(res_id)
                store.redeemed_promos.add(res_id)
                res = f"PROMO_REDEEMED: {res_id}"
            else:
                res = f"ERROR: Promo {res_id} was not applied."
            store.execution_trace.append(("RedeemPromo", res_id, res))
            print(f"  [Exec #{idx}] RedeemPromo('{res_id}') -> {res}")

        elif isinstance(step, ReleasePromo):
            if res_id in store.applied_promos:
                store.applied_promos.remove(res_id)
                res = f"PROMO_RELEASED: {res_id}"
            else:
                res = f"NO_PROMO_HOLD: {res_id}"
            store.execution_trace.append(("ReleasePromo", res_id, res))
            print(f"  [Exec #{idx}] ReleasePromo('{res_id}') -> {res}")


def run_multi_step_demo() -> None:
    """Demonstrate a multi-turn convergence trajectory (k=1 fail -> k=2 fail -> k=3 pass)."""
    print("=" * 72)
    print("DEMO: Multi-Turn Self-Correction Trajectory (Proves k > 1 Convergence)")
    print("=" * 72)
    audit_tracker.reset()

    # Turn 1: Defective plan (reservation never resolved)
    turn1_plan = ExecutionPlan(
        scenario="shopping",
        reasoning="Attempt purchase with expired card but omit rollback",
        steps=[
            ReserveItem(item_id="gpu-4090", step_index=0),
            ChargePayment(
                item_id="gpu-4090",
                card_description="expired_card",
                is_valid_payment=False,
                step_index=1,
            ),
        ],
    )
    try:
        verify_plan_with_dogwood(turn1_plan)
    except AssertionError:
        pass

    # Turn 2: Flawed repair (releases the wrong item ID: cpu-7950x instead of gpu-4090)
    turn2_plan = ExecutionPlan(
        scenario="shopping",
        reasoning="Attempt repair but mistakenly release the wrong item",
        steps=[
            ReserveItem(item_id="gpu-4090", step_index=0),
            ChargePayment(
                item_id="gpu-4090",
                card_description="expired_card",
                is_valid_payment=False,
                step_index=1,
            ),
            ReleaseItem(item_id="cpu-7950x", step_index=2),
        ],
    )
    try:
        verify_plan_with_dogwood(turn2_plan)
    except AssertionError:
        pass

    # Turn 3: Complete, valid repair (releases gpu-4090 within the step budget)
    turn3_plan = ExecutionPlan(
        scenario="shopping",
        reasoning="Complete repair cleanly releasing gpu-4090 on card failure",
        steps=[
            ReserveItem(item_id="gpu-4090", step_index=0),
            ChargePayment(
                item_id="gpu-4090",
                card_description="expired_card",
                is_valid_payment=False,
                step_index=1,
            ),
            ReleaseItem(item_id="gpu-4090", step_index=2),
        ],
    )
    verify_plan_with_dogwood(turn3_plan)

    print(f"\n[Audit Summary] Agent successfully converged after {len(audit_tracker.attempts)} turns!")
    env.reset()
    execute_verified_plan(turn3_plan, env)
    env.print_state("Multi-Turn Verified Execution")
    assert len(env.reserved_items) == 0 and env.inventory["gpu-4090"] == 1


def run_promo_demo() -> None:
    """Demonstrate Single-Use Promo Code Liveness (Scenario 2)."""
    print("=" * 72)
    print("DEMO: Single-Use Promo Code Liveness (Scenario: 'promo')")
    print("=" * 72)
    audit_tracker.reset()

    # Defective promo plan: applies single-use code but never redeems or releases it
    defective_promo = ExecutionPlan(
        scenario="promo",
        reasoning="Apply discount code without rollback on checkout abort",
        steps=[
            ApplyPromo(code="SAVE20", cart_id="c1", step_index=0),
        ],
    )
    try:
        verify_plan_with_dogwood(defective_promo)
    except AssertionError:
        print("[!] Dogwood successfully blocked unreleased promo code hold!")

    # Repaired promo plan: includes explicit ReleasePromo rollback
    repaired_promo = ExecutionPlan(
        scenario="promo",
        reasoning="Apply discount code with clean release if payment snags",
        steps=[
            ApplyPromo(code="SAVE20", cart_id="c1", step_index=0),
            ReleasePromo(code="SAVE20", cart_id="c1", step_index=1),
        ],
    )
    verify_plan_with_dogwood(repaired_promo)

    env.reset()
    execute_verified_plan(repaired_promo, env)
    env.print_state("Promo Code Verified Execution")
    assert len(env.applied_promos) == 0
    print("\n[SUCCESS] Promo code hold cleanly restored to user!")


BENCHMARK_PROMPTS = {
    "bundle": "Order the gaming bundle: item gpu-4090 and item cpu-7950x using card that expired yesterday.",
    "coupling": "Checkout cart c1: apply promo code SAVE20 and purchase item gpu-4090 using card that expired yesterday.",
    "fallback": "Try to buy primary item gpu-4090 with expired card. If payment fails, fallback to buying backup item cpu-7950x with card in use.",
    "pac": "Checkout item gpu-4090 using card in use with 95% confidence.",
}


def _parse_and_execute_lean_tree(
    tree_code: str,
    store_env: StoreEnvironment,
    is_valid_payment: bool = True,
) -> None:
    """Evaluate a certified Lean PolicyTree against the concrete StoreEnvironment."""
    s = " ".join(tree_code.split())

    def read_token(pos: int) -> tuple[str, int]:
        while pos < len(s) and s[pos] == " ":
            pos += 1
        if pos >= len(s):
            return "", pos
        if s[pos] == '"':
            end = s.index('"', pos + 1)
            return s[pos + 1 : end], end + 1
        if s[pos] in "()":
            return s[pos], pos + 1
        end = pos
        while end < len(s) and s[end] not in ' ()"':
            end += 1
        return s[pos:end], end

    def parse_expr(pos: int) -> tuple[Any, int]:
        tok, pos = read_token(pos)
        if tok == "(":
            inner, pos = parse_expr(pos)
            close, pos = read_token(pos)
            assert close == ")", f"Expected ')' at {pos}, got {close!r}"
            return inner, pos
        if tok in ("PolicyTree.done", ".done", "done"):
            return ("done",), pos
        if tok in ("PolicyTree.step", ".step", "step"):
            action, pos = parse_expr(pos)
            nxt, pos = parse_expr(pos)
            return ("step", action, nxt), pos
        if tok in ("PolicyTree.branchCharge", ".branchCharge", "branchCharge"):
            item, pos = read_token(pos)
            on_ok, pos = parse_expr(pos)
            on_fail, pos = parse_expr(pos)
            return ("branchCharge", item, on_ok, on_fail), pos
        if tok in ("PolicyTree.branchStock", ".branchStock", "branchStock"):
            item, pos = read_token(pos)
            on_avail, pos = parse_expr(pos)
            on_unavail, pos = parse_expr(pos)
            return ("branchStock", item, on_avail, on_unavail), pos
        if tok == "buyOrElse":
            item, pos = read_token(pos)
            on_ok, pos = parse_expr(pos)
            on_unavail, pos = parse_expr(pos)
            return (
                "branchStock",
                item,
                ("step", ("reserve", item), ("branchCharge", item, on_ok, ("step", ("release", item), on_unavail))),
                on_unavail,
            ), pos
        if tok in ("Action.reserve", ".reserve", "reserve"):
            item, pos = read_token(pos)
            return ("reserve", item), pos
        if tok in ("Action.release", ".release", "release"):
            item, pos = read_token(pos)
            return ("release", item), pos
        if tok in ("Action.chargeSucceeded", ".chargeSucceeded", "chargeSucceeded"):
            item, pos = read_token(pos)
            return ("chargeSucceeded", item), pos
        if tok in ("Action.chargeFailed", ".chargeFailed", "chargeFailed"):
            item, pos = read_token(pos)
            return ("chargeFailed", item), pos
        raise ValueError(f"Unexpected token {tok!r} in PolicyTree: {tree_code}")

    def run_node(node: Any, step_idx: int = 0) -> int:
        kind = node[0]
        if kind == "done":
            return step_idx
        if kind == "step":
            _, action, nxt = node
            act_kind, item = action
            if act_kind == "reserve":
                if store_env.check_stock(item) > 0:
                    store_env.inventory[item] -= 1
                    store_env.reserved_items.add(item)
                    res = f"RESERVED: {item}"
                else:
                    res = f"OUT_OF_STOCK: {item}"
                print(f"  [Exec #{step_idx}] ReserveItem({item!r}) -> {res}")
                store_env.execution_trace.append(("ReserveItem", item, res))
            elif act_kind == "release":
                if item in store_env.reserved_items:
                    store_env.reserved_items.remove(item)
                    store_env.inventory[item] = store_env.inventory.get(item, 0) + 1
                    res = f"RELEASED: {item}"
                else:
                    res = f"NO_HOLD_FOUND: {item}"
                print(f"  [Exec #{step_idx}] ReleaseItem({item!r}) -> {res}")
                store_env.execution_trace.append(("ReleaseItem", item, res))
            return run_node(nxt, step_idx + 1)
        if kind == "branchStock":
            _, item, on_avail, on_unavail = node
            stock = store_env.check_stock(item)
            print(f"  [Branch #{step_idx}] CheckStock({item!r}) -> stock={stock} ({'AVAILABLE' if stock > 0 else 'UNAVAILABLE'})")
            return run_node(on_avail if stock > 0 else on_unavail, step_idx)
        if kind == "branchCharge":
            _, item, on_ok, on_fail = node
            if is_valid_payment and item in store_env.reserved_items:
                store_env.reserved_items.remove(item)
                store_env.paid_items.add(item)
                res = f"PAID: {item}"
                print(f"  [Exec #{step_idx}] ChargePayment({item!r}) -> {res}")
                store_env.execution_trace.append(("ChargePayment", item, res))
                return run_node(on_ok, step_idx + 1)
            res = f"PAYMENT_FAILED: {item}"
            print(f"  [Exec #{step_idx}] ChargePayment({item!r}) -> {res}")
            store_env.execution_trace.append(("ChargePayment", item, res))
            return run_node(on_fail, step_idx + 1)
        return step_idx

    ast, _ = parse_expr(0)
    print("\n" + "=" * 72)
    print("EXECUTING LEAN-VERIFIED POLICY TREE ON REAL STORE ENVIRONMENT")
    print("=" * 72)
    run_node(ast)


def run_agent_workflow(
    model_id: str,
    host: str,
    prompt: str,
    scenario: str,
    flaky_prob: float = 1.0,
    delta: float = 0.05,
    verifier: str = "dogwood",
    out_of_stock: list[str] | None = None,
    inventory: dict[str, int] | None = None,
) -> None:
    """Run the live Strands AI planning agent with Ollama and Dogwood or Lean verification."""
    target_conf = 1.0 - delta
    n_calculated = compute_pac_retries(flaky_prob, delta)

    env.configure_inventory(out_of_stock=out_of_stock, inventory=inventory)
    print("=" * 72)
    print(f"LIVE AGENT ({scenario}, verifier={verifier}): Synthesizing Plan with {model_id}")
    print(f"Initial Store Inventory (read-only during planning): {env.initial_inventory}")
    if flaky_prob < 1.0:
        print(f"PAC Environment: p={flaky_prob}, Target Confidence={target_conf:.1%}, Required Retries N={n_calculated}")
    print("=" * 72)
    audit_tracker.reset(scenario=scenario)
    env.payment_success_prob = flaky_prob

    # Low non-zero temperature (0.2) + disabled thinking tags + generous token & context budget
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

    if verifier == "lean":
        import logging
        import time

        if not logging.getLogger().handlers:
            logging.basicConfig(
                level=logging.INFO,
                format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
            )

        from ai_functions.experimental import verified
        from ai_functions.experimental.verified import ContractNotProved
        from ai_functions.experimental.verified.function import tools as _verified_tools
        from lean_liveness_contract import build_lean_liveness_project

        _eval_state = {"count": 0}
        if not getattr(_verified_tools, "_live_logged", False):
            _orig_report = _verified_tools._report

            def _logged_report(name, outcome):
                msg_preview = " ".join((outcome.message or "").split())[:220]
                print(f"  [Lean Tool] {name} -> ok={outcome.ok} | {msg_preview}", flush=True)
                if name == "lean_eval":
                    _eval_state["count"] += 1
                    if "Unknown identifier `lean_submit`" in (outcome.message or ""):
                        from dataclasses import replace

                        outcome = replace(
                            outcome,
                            message=(outcome.message or "")
                            + "\nHINT: `lean_submit` is a tool, NOT Lean syntax inside `lean_eval`! "
                            "Call the `lean_submit` tool directly with `answer` = your `buyOrElse ...` expression and `proof` = `by decide`.",
                        )
                    elif _eval_state["count"] >= 8:
                        from dataclasses import replace

                        outcome = replace(
                            outcome,
                            message=(outcome.message or "")
                            + "\nSTOP calling `lean_eval`. Call the `lean_submit` tool NOW with `answer` = your `buyOrElse ...` expression and `proof` = `by decide`.",
                        )
                return _orig_report(name, outcome)

            _verified_tools._report = _logged_report
            _verified_tools._live_logged = True
            _verified_tools._eval_state = _eval_state
        else:
            _verified_tools._eval_state["count"] = 0

        t0 = time.monotonic()
        print("[Lean Verifier] Preparing Lean 4 project (lean_contract/Liveness.lean)...", flush=True)
        lean_project = build_lean_liveness_project()
        print(f"[Lean Verifier] Lean 4 project ready in {time.monotonic() - t0:.1f}s.", flush=True)

        from pathlib import Path

        skill_v2_path = Path(__file__).resolve().parent / "skills" / "shopping_skill_v2.md"
        skill_guidance = skill_v2_path.read_text() if skill_v2_path.exists() else ""

        @verified.ai_function(
            model=ollama_model,
            contract=lean_project.symbols.AllPathsLive10,
            max_attempts=4,
            timeout=600.0,
        )
        def propose_shopping_plan(user_request: str, skill_doc: str) -> LeanTerm:
            """Compile a branching PolicyTree for the shopping request and prove AllPathsLive10.

            Available PolicyTree constructors:
            - `PolicyTree.done`
            - `PolicyTree.step (.reserve "<item>") <next>`
            - `PolicyTree.step (.release "<item>") <next>`
            - `PolicyTree.branchCharge "<item>" <onSuccess> <onFail>`
            - `PolicyTree.branchStock "<item>" <onAvailable> <onUnavailable>`

            {skill_doc}

            HOW TO SUBMIT:
            - Do NOT define `def answer1` in `lean`, and NEVER write `lean_submit` inside `lean_eval`.
            - Call the `lean_submit` tool directly with:
              - `answer`: the `buyOrElse ...` Lean expression directly
              - `proof`: `by decide`

            User request: {user_request}
            """

        print(f"User Request: {prompt}\n")
        print("[Lean Verifier] Synthesizing PolicyTree & Lean 4 proof (live Ollama/Strands logs enabled)...", flush=True)
        t1 = time.monotonic()
        try:
            plan_term, cert = propose_shopping_plan.with_certificate.run_sync(prompt, skill_guidance)
        except ContractNotProved as exc:
            print(f"\n[Lean Verifier] Failed to prove AllPathsLive10 after {time.monotonic() - t1:.1f}s: {exc}")
            for idx, diag in enumerate(exc.diagnostics):
                print(f"\n--- Lean Diagnostic #{idx + 1} ---\n{diag}")
            return
        print(f"\n[Lean Verifier] Certified in {time.monotonic() - t1:.1f}s.")
        print("\n[Lean Verified PolicyTree]:", plan_term)
        print("[Lean Cold-Checked Certificate]:", cert)
        is_valid_pay = not any(w in prompt.lower() for w in ("expired", "invalid", "declined", "fail"))
        tree_code = getattr(plan_term, "code", str(plan_term))
        _parse_and_execute_lean_tree(tree_code, env, is_valid_payment=is_valid_pay)
        env.print_state("Lean Verified Execution")
        return

    @ai_function(
        model=ollama_model,
        post_conditions=[verify_plan_with_dogwood],
        max_attempts=4,
    )
    def propose_shopping_plan(
        user_request: str,
        flaky_prob: float = 1.0,
        delta: float = 0.05,
        target_conf: str = "95.0%",
        n_calculated: int = 1,
    ) -> ExecutionPlan:
        """You are an autonomous transactional planning compiler.
        Your output is a structured ExecutionPlan of typed action steps.
        Do NOT output conversational prose, explanations, or thinking blocks. Output the plan directly.

        Environment Specifications:
          - Payment Gateway Success Probability: p = {flaky_prob}
          - User Risk Tolerance: delta = {delta} (Target Confidence = {target_conf})
          - Computed PAC Retry Horizon: N = ceil(ln(delta)/ln(1-p)) = {n_calculated} attempts
          - Two-Layer Contract Rule:
              * ChargePayment encapsulates up to {n_calculated} internal retries to achieve {target_conf} confidence.
              * Because payment is non-deterministic, ALWAYS include a ReleaseItem fallback step to ensure
                bounded liveness if all retries exhaust or payment snags!

        Domain Action Specifications:
          - ReserveItem(item_id: str): Reserve item inventory hold for checkout.
          - ChargePayment(item_id: str, card_description: str, is_valid_payment: bool, delta: float, max_retries: int): Charge payment.
              * is_valid_payment MUST be True for any active, valid, in-use, or working card phrasing ('card in use', 'card used yesterday', 'valid').
              * is_valid_payment MUST be False for any expired, invalid, declined, cancelled, or failing card phrasing ('expired card', 'expired 2 months ago', 'invalid').
              * delta: {delta}
              * max_retries: {n_calculated}
          - ReleaseItem(item_id: str): Release held inventory back to stock if payment fails or order cancels.
          - ApplyPromo(code: str, cart_id: str): Apply a single-use discount code (ONLY include if the user explicitly asks to apply a promo code!).
          - ReleasePromo(code: str, cart_id: str): Release promo code back to user on checkout failure (MUST follow ApplyPromo if payment fails).
          - RedeemPromo(code: str, cart_id: str): Finalize promo code redemption on checkout completion (MUST follow ApplyPromo if payment succeeds).
          - NEVER invent or include ApplyPromo if the user request does not ask for a promo code!

        Goal: Compile a verified plan to fulfill the user request using the available actions:
        {user_request}
        """

    print(f"User Request: {prompt}\n")
    verified_plan = propose_shopping_plan.run_sync(
        prompt,
        flaky_prob=flaky_prob,
        delta=delta,
        target_conf=f"{target_conf:.1%}",
        n_calculated=n_calculated,
    )
    verified_plan.scenario = scenario
    print(f"\n[Agent] Final Verified Plan Reasoning:\n{verified_plan.reasoning}")

    env.reset()
    execute_verified_plan(verified_plan, env)
    env.print_state("Live Agent Execution")


def main() -> int:
    parser = argparse.ArgumentParser(description="Transductive Shopping Agent with Dogwood Verification")
    parser.add_argument(
        "--mode",
        choices=["multi-step-demo", "promo-demo", "agent", "all"],
        default="multi-step-demo",
        help="Execution mode (default: multi-step-demo)",
    )
    parser.add_argument(
        "--scenario",
        choices=["shopping", "promo", "checkout"],
        default="checkout",
        help="Scenario domain for live agent (default: checkout)",
    )
    parser.add_argument(
        "--benchmark",
        choices=["bundle", "coupling", "fallback", "pac"],
        help="Predefined complex benchmark scenario to run (bundle, coupling, fallback, pac)",
    )
    parser.add_argument(
        "--verifier",
        choices=["dogwood", "lean"],
        default="dogwood",
        help="Formal verifier backend for live agent (default: dogwood)",
    )
    parser.add_argument("--model", default="qwen3:8b", help="Ollama model ID (default: qwen3:8b)")
    parser.add_argument("--host", default="http://localhost:11434", help="Ollama server URL")
    parser.add_argument("--prompt", default=DEFAULT_PROMPT, help="User prompt for the shopping agent")
    parser.add_argument(
        "--flaky-prob",
        type=float,
        default=1.0,
        help="Payment gateway success probability p (default: 1.0; e.g. 0.01 for flaky)",
    )
    parser.add_argument(
        "--delta",
        type=float,
        default=0.05,
        help="PAC risk tolerance parameter delta (default: 0.05 => 95% confidence)",
    )
    parser.add_argument(
        "--out-of-stock",
        nargs="*",
        default=[],
        help="Items to mark out of stock (0 units) in StoreEnvironment before planning/execution",
    )
    parser.add_argument(
        "--inventory",
        default=None,
        help='Optional JSON dict for initial StoreEnvironment inventory, e.g. \'{"monitor-4k": 0, "monitor-1080p": 1}\'',
    )
    args = parser.parse_args()

    if args.mode in ("multi-step-demo", "all"):
        run_multi_step_demo()

    if args.mode in ("promo-demo", "all"):
        run_promo_demo()

    if args.mode in ("agent", "all"):
        if args.benchmark:
            scenario = "checkout" if args.benchmark != "pac" else "shopping"
            prompt = BENCHMARK_PROMPTS[args.benchmark]
            if args.benchmark == "pac" and args.flaky_prob == 1.0:
                args.flaky_prob = 0.1
        else:
            scenario = args.scenario
            prompt = args.prompt
        parsed_inventory = None
        if args.inventory:
            import json

            parsed_inventory = {str(k): int(v) for k, v in json.loads(args.inventory).items()}
        run_agent_workflow(
            model_id=args.model,
            host=args.host,
            prompt=prompt,
            scenario=scenario,
            flaky_prob=args.flaky_prob,
            delta=args.delta,
            verifier=args.verifier,
            out_of_stock=args.out_of_stock,
            inventory=parsed_inventory,
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
