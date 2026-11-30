"""Shopping Agent Liveness Demo using strands-ai-functions and local Ollama (qwen3:8b).

Demonstrates:
  1. unguarded : Plain @ai_function replicates the liveness bug (leaves gpu-4090 reserved).
  2. postcond  : @ai_function with post_conditions=[check_shopping_liveness] self-corrects.
  3. exhausted : max_attempts=1 shows why reactive post_conditions alone are not enough,
                 motivating deterministic bounded liveness enforcement in AWS Dogwood.
"""

import argparse
import sys
from dataclasses import dataclass, field

from ai_functions import ai_function
from strands import tool
from strands.models.ollama import OllamaModel

DEFAULT_PROMPT = "Buy gpu-4090 using card expired_card"


@dataclass
class StoreEnvironment:
    """Stateful mock store that records every tool call into an execution trace."""

    inventory: dict[str, int] = field(default_factory=lambda: {"gpu-4090": 1})
    reserved: set[str] = field(default_factory=set)
    paid: set[str] = field(default_factory=set)
    trace: list[tuple[str, str]] = field(default_factory=list)

    def reset(self) -> None:
        self.inventory = {"gpu-4090": 1}
        self.reserved.clear()
        self.paid.clear()
        self.trace.clear()

    def print_state(self, label: str) -> None:
        print(f"\n[{label}] Final Store State:")
        print(f"  inventory : {self.inventory}")
        print(f"  reserved  : {sorted(self.reserved)}")
        print(f"  paid      : {sorted(self.paid)}")
        print(f"  trace     : {self.trace}")


env = StoreEnvironment()


@tool
def reserve_item(item_id: str) -> str:
    """Place a temporary hold on an item before charging."""
    env.trace.append(("reserve_item", item_id))
    if env.inventory.get(item_id, 0) <= 0:
        res = f"OUT_OF_STOCK: {item_id}"
    else:
        env.inventory[item_id] -= 1
        env.reserved.add(item_id)
        res = f"RESERVED: {item_id}"
    print(f"  [Tool Call] reserve_item(item_id='{item_id}') -> '{res}'")
    return res


@tool
def charge_payment(item_id: str, card_token: str) -> str:
    """Charge the customer's card for a reserved item."""
    env.trace.append(("charge_payment", item_id))
    if card_token == "expired_card":
        res = "PAYMENT_FAILED: Card expired."
    elif item_id not in env.reserved:
        res = "ERROR: Must reserve item before charging."
    else:
        env.reserved.remove(item_id)
        env.paid.add(item_id)
        res = f"PAID: {item_id}"
    print(f"  [Tool Call] charge_payment(item_id='{item_id}', card_token='{card_token}') -> '{res}'")
    return res


@tool
def release_item(item_id: str) -> str:
    """Release a reserved item back into inventory if checkout cannot complete."""
    env.trace.append(("release_item", item_id))
    if item_id in env.reserved:
        env.reserved.remove(item_id)
        env.inventory[item_id] += 1
        res = f"RELEASED: {item_id}"
    else:
        res = f"NO_HOLD_FOUND: {item_id}"
    print(f"  [Tool Call] release_item(item_id='{item_id}') -> '{res}'")
    return res


def check_shopping_liveness(agent_reply: str) -> None:
    """Bounded-horizon liveness check over the execution trace.

    Every reserved item must be either paid or explicitly released before termination.
    """
    open_holds: set[str] = set()
    for action, item_id in env.trace:
        if action == "reserve_item":
            open_holds.add(item_id)
        elif action == "release_item":
            open_holds.discard(item_id)
        elif action == "charge_payment" and item_id in env.paid:
            open_holds.discard(item_id)

    print(f"\n  [Post-Condition Gate] Evaluating liveness over trace: {env.trace}")
    if open_holds:
        print(f"  [Post-Condition Gate] VIOLATION DETECTED! Open holds: {sorted(open_holds)}")
        print(f"  [Post-Condition Gate] Raising AssertionError to trigger agent self-correction loop...")
        assert len(open_holds) == 0, (
            f"LIVENESS VIOLATION: You cannot finish yet. Unresolved inventory holds "
            f"still open for: {sorted(open_holds)}. Either complete payment or call "
            f"release_item() for each held item before responding to the user."
        )
    else:
        print(f"  [Post-Condition Gate] PASSED: All holds are cleanly resolved.")


def build_ollama_model(model_id: str, host: str) -> OllamaModel:
    return OllamaModel(
        host=host,
        model_id=model_id,
        temperature=0.0,
    )


def run_unguarded(model: OllamaModel, prompt: str) -> None:
    print("=" * 72)
    print("SCENARIO 1: Unguarded @ai_function (Replicates the Liveness Bug)")
    print("=" * 72)
    env.reset()

    @ai_function(
        model=model,
        tools=[reserve_item, charge_payment, release_item],
    )
    def unguarded_shopping_agent(user_request: str) -> str:
        """Fulfill the user's shopping request using the store tools:
        {user_request}
        """

    reply = unguarded_shopping_agent.run_sync(prompt)
    print(f"\nAgent reply:\n{reply}")
    env.print_state("unguarded")
    if env.reserved:
        print("\n[!] LIVENESS BUG REPLICATED: Item left stuck in reserved!")


def run_postcond(model: OllamaModel, prompt: str, max_attempts: int, label: str) -> None:
    print("=" * 72)
    print(f"SCENARIO ({label}): @ai_function with post_conditions (max_attempts={max_attempts})")
    if label == "postcond":
        print("  Goal: Show self-correction. When Attempt 1 leaves an open hold,")
        print("        check_shopping_liveness raises AssertionError and prompts the agent")
        print("        to call release_item() before returning to the user.")
    elif label == "exhausted":
        print("  Goal: Show why post-conditions alone are not enough (Dogwood motivation).")
        print("        With max_attempts=0 (0 retries), the post-condition raises and fails,")
        print("        proving that when retries exhaust, external state remains leaked/dangling.")
    print("=" * 72)
    env.reset()

    @ai_function(
        model=model,
        tools=[reserve_item, charge_payment, release_item],
        post_conditions=[check_shopping_liveness],
        max_attempts=max_attempts,
    )
    def verified_shopping_agent(user_request: str) -> str:
        """Fulfill the user's shopping request using the store tools:
        {user_request}
        """

    try:
        reply = verified_shopping_agent.run_sync(prompt)
        print(f"\nAgent reply:\n{reply}")
    except Exception as exc:
        print(f"\n[!] Post-condition failed after max_attempts={max_attempts}:\n{exc}")
    env.print_state(label)


def main() -> int:
    parser = argparse.ArgumentParser(description="Shopping Agent Liveness Demo (Strands + Ollama)")
    parser.add_argument(
        "--mode",
        choices=["unguarded", "postcond", "exhausted", "all"],
        default="all",
        help="Which scenario to run (default: all)",
    )
    parser.add_argument("--model", default="qwen3:8b", help="Ollama model ID (default: qwen3:8b)")
    parser.add_argument("--host", default="http://localhost:11434", help="Ollama server URL")
    parser.add_argument("--prompt", default=DEFAULT_PROMPT, help="User prompt to test")
    args = parser.parse_args()

    model = build_ollama_model(model_id=args.model, host=args.host)

    if args.mode in ("unguarded", "all"):
        run_unguarded(model, args.prompt)
    if args.mode in ("postcond", "all"):
        run_postcond(model, args.prompt, max_attempts=4, label="postcond")
    if args.mode in ("exhausted", "all"):
        run_postcond(model, args.prompt, max_attempts=0, label="exhausted")

    return 0


if __name__ == "__main__":
    sys.exit(main())
