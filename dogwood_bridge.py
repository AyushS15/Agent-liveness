"""Dogwood Bridge: Generic, schema-agnostic adapter for transductive plan verification.

Translates arbitrary Pydantic ActionSteps into Dogwood .log format without hardcoded
action branches, and executes `dogwood trace-check --format json` for multi-scenario liveness checks.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, Field

WORKSPACE_DIR = Path(__file__).parent.resolve()
DEFAULT_DOGWOOD_BIN = (
    WORKSPACE_DIR.parent / "dogwood" / "target" / "debug" / "dogwood"
)

POLICIES_DIR = WORKSPACE_DIR / "dogwood_policies"
SCENARIO_CONFIGS: dict[str, tuple[Path, Path]] = {
    "shopping": (
        POLICIES_DIR / "shopping.cedarschema",
        POLICIES_DIR / "shopping.dw",
    ),
    "promo": (
        POLICIES_DIR / "promo.cedarschema",
        POLICIES_DIR / "promo.dw",
    ),
    "checkout": (
        POLICIES_DIR / "checkout.cedarschema",
        POLICIES_DIR / "checkout.dw",
    ),
}


class ReserveItem(BaseModel):
    """Action to reserve an item in inventory for checkout."""

    action: Literal["ReserveItem"] = "ReserveItem"
    item_id: str = Field(description="Unique identifier of the item to reserve, e.g. 'gpu-4090'.")
    step_index: int = Field(default=0, ge=0, description="Chronological step position in the plan.")

    @property
    def resource_id(self) -> str:
        return self.item_id


class ChargePayment(BaseModel):
    """Action to charge payment for a reserved item."""

    action: Literal["ChargePayment"] = "ChargePayment"
    item_id: str = Field(description="Unique identifier of the item being purchased, e.g. 'gpu-4090'.")
    card_description: str = Field(
        default="valid_card",
        description="The card name or phrasing from the user request (e.g. 'card in use', 'card used yesterday', 'expired_card').",
    )
    is_valid_payment: bool = Field(
        default=True,
        description="Semantic validity of payment: True if active/valid/in-use; False if expired/declined/failing based on common sense.",
    )
    delta: float = Field(
        default=0.05,
        ge=0.0,
        le=1.0,
        description="Risk tolerance parameter delta (confidence = 1 - delta).",
    )
    max_retries: int | None = Field(
        default=None,
        description="Computed PAC retry budget N = ceil(ln(delta)/ln(1-p)).",
    )
    step_index: int = Field(default=0, ge=0, description="Chronological step position in the plan.")

    @property
    def resource_id(self) -> str:
        return self.item_id


class ReleaseItem(BaseModel):
    """Action to release a reserved item hold back to available inventory."""

    action: Literal["ReleaseItem"] = "ReleaseItem"
    item_id: str = Field(description="Unique identifier of the reserved item to release, e.g. 'gpu-4090'.")
    step_index: int = Field(default=0, ge=0, description="Chronological step position in the plan.")

    @property
    def resource_id(self) -> str:
        return self.item_id


class ApplyPromo(BaseModel):
    """Action to apply a single-use promotional discount code."""

    action: Literal["ApplyPromo"] = "ApplyPromo"
    code: str = Field(description="Promotional discount code, e.g. 'SAVE20'.")
    cart_id: str = Field(default="c1", description="Target shopping cart ID.")
    step_index: int = Field(default=0, ge=0, description="Chronological step position in the plan.")

    @property
    def resource_id(self) -> str:
        return self.code


class ReleasePromo(BaseModel):
    """Action to release a held promo code back to the user on checkout abort."""

    action: Literal["ReleasePromo"] = "ReleasePromo"
    code: str = Field(description="Promotional discount code to release.")
    cart_id: str = Field(default="c1", description="Target shopping cart ID.")
    step_index: int = Field(default=0, ge=0, description="Chronological step position in the plan.")

    @property
    def resource_id(self) -> str:
        return self.code


class RedeemPromo(BaseModel):
    """Action to finalize/redeem a held promo code upon successful checkout."""

    action: Literal["RedeemPromo"] = "RedeemPromo"
    code: str = Field(description="Promotional discount code to redeem.")
    cart_id: str = Field(default="c1", description="Target shopping cart ID.")
    step_index: int = Field(default=0, ge=0, description="Chronological step position in the plan.")

    @property
    def resource_id(self) -> str:
        return self.code


ActionStep = Annotated[
    Union[ReserveItem, ChargePayment, ReleaseItem, ApplyPromo, ReleasePromo, RedeemPromo],
    Field(discriminator="action"),
]


class ExecutionPlan(BaseModel):
    """Structured execution plan synthesized by the planning agent."""

    scenario: str = Field(
        default="checkout",
        description="Scenario domain: 'shopping' (inventory), 'promo' (discount codes), or 'checkout' (unified).",
    )
    reasoning: str = Field(
        description="Summary of the intended workflow and how failure/rollback paths satisfy bounded liveness.",
    )
    steps: list[ActionStep] = Field(
        description="Chronological sequence of typed actions to be verified against Dogwood temporal policies.",
    )


def _format_cedar_value(v: Any) -> str:
    """Format a Python value into valid Cedar/Dogwood trace argument format."""
    if isinstance(v, str):
        return f'"{v}"'
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    return json.dumps(v)


def serialize_step_to_dogwood(
    step: ActionStep,
    step_index: int | None = None,
    principal: str = "agent",
) -> str:
    """Universal serializer converting any typed ActionStep into Dogwood .log trace syntax."""
    ts = step.step_index if step_index is None else step_index
    action = step.action

    if isinstance(step, (ReserveItem, ReleaseItem)):
        res_type = "Item"
        res_id = step.item_id
        input_dict: dict[str, Any] = {"itemId": step.item_id}
    elif isinstance(step, ChargePayment):
        res_type = "Item"
        res_id = step.item_id
        # Map semantic validity into Cedar formal token: valid_card vs expired_card
        token = "valid_card" if step.is_valid_payment else "expired_card"
        input_dict = {"itemId": step.item_id, "cardToken": token}
    elif isinstance(step, (ApplyPromo, ReleasePromo, RedeemPromo)):
        res_type = "PromoCode"
        res_id = step.code
        input_dict = {"code": step.code, "cartId": step.cart_id}
    else:
        raise ValueError(f"Unknown ActionStep variant: {type(step)}")

    input_entries = [f"{k}: {_format_cedar_value(v)}" for k, v in input_dict.items()]
    input_str = f"input: {{ {', '.join(input_entries)} }}"

    return (
        f'@{ts} scope(principal: Store::Agent::"{principal}", resource: Store::{res_type}::"{res_id}") '
        f'request_context({input_str}) Store::Action::"{action}"::request({input_str}, callerPrincipal: Store::Agent::"{principal}")'
    )


def plan_to_dogwood_log(plan: ExecutionPlan, principal: str = "agent") -> str:
    """Serialize all steps in an ExecutionPlan into a complete Dogwood .log trace."""
    sorted_steps = sorted(plan.steps, key=lambda s: s.step_index)
    lines: list[str] = []

    all_zeros = all(s.step_index == 0 for s in sorted_steps)
    for idx, step in enumerate(sorted_steps):
        step_idx = idx if all_zeros else step.step_index
        normalized_step = step.model_copy(update={"step_index": step_idx})
        lines.append(serialize_step_to_dogwood(normalized_step, principal=principal))

    return "\n".join(lines) + "\n"


def run_dogwood_trace_check(
    trace_content: str,
    schema_path: Path | str,
    policy_path: Path | str,
    dogwood_bin: Path | str = DEFAULT_DOGWOOD_BIN,
) -> dict[str, Any]:
    """Execute `dogwood trace-check --format json` on a candidate trace string."""
    bin_path = Path(dogwood_bin).resolve()
    schema = Path(schema_path).resolve()
    policy = Path(policy_path).resolve()

    if not bin_path.exists():
        raise FileNotFoundError(f"Dogwood binary not found at '{bin_path}'.")
    if not schema.exists():
        raise FileNotFoundError(f"Schema not found at '{schema}'.")
    if not policy.exists():
        raise FileNotFoundError(f"Policy not found at '{policy}'.")

    with tempfile.NamedTemporaryFile("w", suffix=".log", delete=False) as f:
        f.write(trace_content)
        temp_log_path = f.name

    try:
        cmd = [
            str(bin_path),
            "trace-check",
            "--format",
            "json",
            "--policy-schema",
            str(schema),
            "--trace",
            temp_log_path,
            str(policy),
        ]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
        )

        if proc.returncode != 0:
            raise RuntimeError(
                f"Dogwood trace-check failed (code {proc.returncode}):\n{proc.stderr}\n{proc.stdout}"
            )

        try:
            return json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Failed to parse Dogwood JSON output:\n{proc.stdout}") from exc
    finally:
        if os.path.exists(temp_log_path):
            os.remove(temp_log_path)


def check_plan_liveness(
    plan: ExecutionPlan,
    scenario: str | None = None,
    dogwood_bin: Path | str | None = None,
) -> tuple[bool, str, dict[str, Any]]:
    """Verify an ExecutionPlan against Dogwood temporal liveness policies for a given scenario.

    Returns:
        (is_allowed, diagnostic_explanation, raw_verdict_dict)
    """
    if not plan.steps:
        return False, "Plan contains no steps.", {}

    scen = scenario or plan.scenario
    if scen not in SCENARIO_CONFIGS:
        return False, f"Unknown scenario '{scen}'. Available: {list(SCENARIO_CONFIGS.keys())}", {}

    schema_path, policy_path = SCENARIO_CONFIGS[scen]
    trace_log = plan_to_dogwood_log(plan)
    bin_to_use = dogwood_bin or os.getenv("DOGWOOD_BIN", DEFAULT_DOGWOOD_BIN)

    report = run_dogwood_trace_check(
        trace_log,
        schema_path=schema_path,
        policy_path=policy_path,
        dogwood_bin=bin_to_use,
    )

    verdicts = report.get("verdicts", [])
    if not verdicts:
        return False, "No verdicts emitted by Dogwood trace-check.", report

    denied_steps: list[str] = []
    for idx, v in enumerate(verdicts):
        if v.get("verdict") != "allow":
            step_info = plan.steps[idx] if idx < len(plan.steps) else None
            action_desc = f"{step_info.action}('{step_info.resource_id}')" if step_info else f"step #{idx}"
            denied_steps.append(
                f"Step @{v.get('timestamp', idx)} [{action_desc}]: DENIED by Dogwood temporal policy."
            )

    if denied_steps:
        diag = (
            f"Dogwood Liveness Violation detected in scenario '{scen}':\n"
            + "\n".join(f"  - {d}" for d in denied_steps)
            + f"\nContract: All obligations initiated must be resolved within 10 steps on this execution path."
        )
        return False, diag, report

    return True, f"All plan steps authorized by Dogwood '{scen}' policies.", report
