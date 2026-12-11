"""Automated unit tests for dogwood_bridge.py with strongly typed Discriminated Union action steps."""

import unittest

from dogwood_bridge import (
    ApplyPromo,
    ChargePayment,
    ExecutionPlan,
    RedeemPromo,
    ReleaseItem,
    ReleasePromo,
    ReserveItem,
    check_plan_liveness,
    serialize_step_to_dogwood,
)


class TestGenericDogwoodBridge(unittest.TestCase):

    def test_universal_serializer(self):
        """Verify typed ActionStep serializes to exact Dogwood syntax."""
        step = ApplyPromo(
            code="SAVE20",
            cart_id="cart_123",
            step_index=0,
        )
        line = serialize_step_to_dogwood(step, principal="agent")
        expected = (
            '@0 scope(principal: Store::Agent::"agent", resource: Store::PromoCode::"SAVE20") '
            'request_context(input: { code: "SAVE20", cartId: "cart_123" }) '
            'Store::Action::"ApplyPromo"::request(input: { code: "SAVE20", cartId: "cart_123" }, callerPrincipal: Store::Agent::"agent")'
        )
        self.assertEqual(line, expected)

    def test_inventory_pass_charge(self):
        """Inventory hold resolved by successful payment within step budget."""
        plan = ExecutionPlan(
            scenario="shopping",
            reasoning="Reserve item and charge payment with valid card",
            steps=[
                ReserveItem(item_id="gpu-4090", step_index=0),
                ChargePayment(
                    item_id="gpu-4090",
                    card_description="card in use",
                    is_valid_payment=True,
                    step_index=1,
                ),
            ],
        )
        is_valid, msg, report = check_plan_liveness(plan)
        self.assertTrue(is_valid, f"Expected inventory charge plan to pass: {msg}")
        self.assertEqual(len(report["verdicts"]), 2)
        self.assertTrue(all(v["verdict"] == "allow" for v in report["verdicts"]))

    def test_inventory_pass_release(self):
        """Inventory hold resolved by explicit rollback release."""
        plan = ExecutionPlan(
            scenario="shopping",
            reasoning="Reserve item and cleanly release",
            steps=[
                ReserveItem(item_id="gpu-4090", step_index=0),
                ReleaseItem(item_id="gpu-4090", step_index=1),
            ],
        )
        is_valid, msg, _ = check_plan_liveness(plan)
        self.assertTrue(is_valid, f"Expected inventory rollback plan to pass: {msg}")

    def test_inventory_fail_unreleased(self):
        """Inventory hold left unreleased must be denied by Dogwood."""
        plan = ExecutionPlan(
            scenario="shopping",
            reasoning="Defective plan that reserves but never releases",
            steps=[
                ReserveItem(item_id="gpu-4090", step_index=0),
            ],
        )
        is_valid, msg, report = check_plan_liveness(plan)
        self.assertFalse(is_valid, "Expected unreleased reservation to be denied")
        self.assertIn("DENIED", msg)
        self.assertEqual(report["verdicts"][0]["verdict"], "deny")

    def test_inventory_fail_invalid_card_without_rollback(self):
        """An invalid card without a ReleaseItem rollback must be denied."""
        plan = ExecutionPlan(
            scenario="shopping",
            reasoning="Attempt charge with expired card but no rollback",
            steps=[
                ReserveItem(item_id="gpu-4090", step_index=0),
                ChargePayment(
                    item_id="gpu-4090",
                    card_description="card that expired long ago",
                    is_valid_payment=False,
                    step_index=1,
                ),
            ],
        )
        is_valid, msg, report = check_plan_liveness(plan)
        self.assertFalse(is_valid, "Failed charge without release must be denied")
        self.assertIn("DENIED", msg)
        self.assertEqual(report["verdicts"][0]["verdict"], "deny")

    def test_inventory_pass_invalid_card_with_rollback(self):
        """An invalid card with clean ReleaseItem rollback must be approved."""
        plan = ExecutionPlan(
            scenario="shopping",
            reasoning="Attempt charge with expired card and clean rollback",
            steps=[
                ReserveItem(item_id="gpu-4090", step_index=0),
                ChargePayment(
                    item_id="gpu-4090",
                    card_description="card used 2 years ago",
                    is_valid_payment=False,
                    step_index=1,
                ),
                ReleaseItem(item_id="gpu-4090", step_index=2),
            ],
        )
        is_valid, msg, report = check_plan_liveness(plan)
        self.assertTrue(is_valid, f"Failed charge with release must pass: {msg}")
        self.assertTrue(all(v["verdict"] == "allow" for v in report["verdicts"]))

    def test_inventory_fail_step_budget_exceeded(self):
        """Release step placed past the 10-step horizon must be denied."""
        steps = [
            ReserveItem(item_id="gpu-4090", step_index=0),
            ReleaseItem(item_id="gpu-4090", step_index=15),  # 15 > 10 step budget
        ]
        plan = ExecutionPlan(scenario="shopping", reasoning="Delayed release", steps=steps)
        is_valid, msg, report = check_plan_liveness(plan)
        self.assertFalse(is_valid, "Release beyond 10-step horizon must fail")
        self.assertIn("DENIED", msg)

    def test_promo_pass_redeem(self):
        """Single-use promo code resolved by redemption."""
        plan = ExecutionPlan(
            scenario="promo",
            reasoning="Apply discount code and redeem during checkout",
            steps=[
                ApplyPromo(code="SAVE20", cart_id="cart_1", step_index=0),
                RedeemPromo(code="SAVE20", cart_id="cart_1", step_index=1),
            ],
        )
        is_valid, msg, report = check_plan_liveness(plan)
        self.assertTrue(is_valid, f"Expected promo redeem to pass: {msg}")
        self.assertTrue(all(v["verdict"] == "allow" for v in report["verdicts"]))

    def test_promo_pass_release(self):
        """Single-use promo code cleanly released when checkout cannot finish."""
        plan = ExecutionPlan(
            scenario="promo",
            reasoning="Apply discount code and release back to user on failure",
            steps=[
                ApplyPromo(code="SAVE20", cart_id="cart_1", step_index=0),
                ReleasePromo(code="SAVE20", cart_id="cart_1", step_index=1),
            ],
        )
        is_valid, msg, _ = check_plan_liveness(plan)
        self.assertTrue(is_valid, f"Expected promo release to pass: {msg}")

    def test_promo_fail_unreleased(self):
        """Promo code applied but never redeemed or released must be denied."""
        plan = ExecutionPlan(
            scenario="promo",
            reasoning="Defective plan locking promo code",
            steps=[
                ApplyPromo(code="SAVE20", cart_id="cart_1", step_index=0),
            ],
        )
        is_valid, msg, report = check_plan_liveness(plan)
        self.assertFalse(is_valid, "Expected unreleased promo code to be denied")
        self.assertIn("DENIED", msg)
        self.assertEqual(report["verdicts"][0]["verdict"], "deny")

    # =========================================================================
    # Complex Scenarios: Multi-Resource, Coupling, & Substitution Benchmarks
    # =========================================================================

    def test_checkout_bundle_partial_release_denied(self):
        """Scenario 1: Gaming bundle where only 1 of 2 items is released on failure."""
        plan = ExecutionPlan(
            scenario="checkout",
            reasoning="Bundle failure: releases gpu-4090 but forgets cpu-7950x",
            steps=[
                ReserveItem(item_id="gpu-4090", step_index=0),
                ReserveItem(item_id="cpu-7950x", step_index=1),
                ChargePayment(
                    item_id="gpu-4090",
                    card_description="expired card",
                    is_valid_payment=False,
                    step_index=2,
                ),
                ReleaseItem(item_id="gpu-4090", step_index=3),
                # Flaw: cpu-7950x is never released!
            ],
        )
        is_valid, msg, report = check_plan_liveness(plan)
        self.assertFalse(is_valid, "Partial bundle release must be denied by Dogwood")
        self.assertIn("Step @1 [ReserveItem('cpu-7950x')]: DENIED", msg)
        self.assertEqual(report["verdicts"][0]["verdict"], "allow")  # gpu-4090 was released
        self.assertEqual(report["verdicts"][1]["verdict"], "deny")   # cpu-7950x was leaked

    def test_checkout_bundle_full_release_allowed(self):
        """Scenario 1 (Repaired): Both items released on payment failure."""
        plan = ExecutionPlan(
            scenario="checkout",
            reasoning="Bundle failure: cleanly releases both gpu-4090 and cpu-7950x",
            steps=[
                ReserveItem(item_id="gpu-4090", step_index=0),
                ReserveItem(item_id="cpu-7950x", step_index=1),
                ChargePayment(
                    item_id="gpu-4090",
                    card_description="expired card",
                    is_valid_payment=False,
                    step_index=2,
                ),
                ReleaseItem(item_id="gpu-4090", step_index=3),
                ReleaseItem(item_id="cpu-7950x", step_index=4),
            ],
        )
        is_valid, msg, report = check_plan_liveness(plan)
        self.assertTrue(is_valid, f"Full bundle release must be allowed: {msg}")
        self.assertTrue(all(v["verdict"] == "allow" for v in report["verdicts"]))

    def test_checkout_coupling_promo_leak_denied(self):
        """Scenario 2: Promo code + Item checkout where promo is leaked on failed charge."""
        plan = ExecutionPlan(
            scenario="checkout",
            reasoning="Checkout abort: releases hardware item but leaks promo code",
            steps=[
                ApplyPromo(code="SAVE20", cart_id="c1", step_index=0),
                ReserveItem(item_id="gpu-4090", step_index=1),
                ChargePayment(
                    item_id="gpu-4090",
                    card_description="expired card",
                    is_valid_payment=False,
                    step_index=2,
                ),
                ReleaseItem(item_id="gpu-4090", step_index=3),
                # Flaw: SAVE20 single-use code is never released!
            ],
        )
        is_valid, msg, report = check_plan_liveness(plan)
        self.assertFalse(is_valid, "Leaked promo code must be denied by Dogwood")
        self.assertIn("Step @0 [ApplyPromo('SAVE20')]: DENIED", msg)
        self.assertEqual(report["verdicts"][0]["verdict"], "deny")   # SAVE20 was leaked
        self.assertEqual(report["verdicts"][1]["verdict"], "allow")  # gpu-4090 was released

    def test_checkout_coupling_full_release_allowed(self):
        """Scenario 2 (Repaired): Both promo code and item released on payment failure."""
        plan = ExecutionPlan(
            scenario="checkout",
            reasoning="Checkout abort: cleanly releases both hardware item and promo code",
            steps=[
                ApplyPromo(code="SAVE20", cart_id="c1", step_index=0),
                ReserveItem(item_id="gpu-4090", step_index=1),
                ChargePayment(
                    item_id="gpu-4090",
                    card_description="expired card",
                    is_valid_payment=False,
                    step_index=2,
                ),
                ReleaseItem(item_id="gpu-4090", step_index=3),
                ReleasePromo(code="SAVE20", cart_id="c1", step_index=4),
            ],
        )
        is_valid, msg, report = check_plan_liveness(plan)
        self.assertTrue(is_valid, f"Clean cross-resource release must be allowed: {msg}")
        self.assertTrue(all(v["verdict"] == "allow" for v in report["verdicts"]))

    def test_checkout_substitution_abandoned_hold_denied(self):
        """Scenario 3: Fallback item substitution where primary item hold is abandoned."""
        plan = ExecutionPlan(
            scenario="checkout",
            reasoning="Fallback item: charges backup cpu-7950x but abandons primary gpu-4090 hold",
            steps=[
                ReserveItem(item_id="gpu-4090", step_index=0),
                ChargePayment(
                    item_id="gpu-4090",
                    card_description="expired card",
                    is_valid_payment=False,
                    step_index=1,
                ),
                # Jumps directly to backup item without releasing gpu-4090!
                ReserveItem(item_id="cpu-7950x", step_index=2),
                ChargePayment(
                    item_id="cpu-7950x",
                    card_description="card in use",
                    is_valid_payment=True,
                    step_index=3,
                ),
            ],
        )
        is_valid, msg, report = check_plan_liveness(plan)
        self.assertFalse(is_valid, "Abandoned primary hold must be denied by Dogwood")
        self.assertIn("Step @0 [ReserveItem('gpu-4090')]: DENIED", msg)
        self.assertEqual(report["verdicts"][0]["verdict"], "deny")   # gpu-4090 was abandoned
        self.assertEqual(report["verdicts"][2]["verdict"], "allow")  # cpu-7950x was paid

    def test_checkout_substitution_clean_release_allowed(self):
        """Scenario 3 (Repaired): Primary item released before purchasing fallback."""
        plan = ExecutionPlan(
            scenario="checkout",
            reasoning="Fallback item: cleanly releases primary gpu-4090 before buying cpu-7950x",
            steps=[
                ReserveItem(item_id="gpu-4090", step_index=0),
                ChargePayment(
                    item_id="gpu-4090",
                    card_description="expired card",
                    is_valid_payment=False,
                    step_index=1,
                ),
                ReleaseItem(item_id="gpu-4090", step_index=2),  # Clean release!
                ReserveItem(item_id="cpu-7950x", step_index=3),
                ChargePayment(
                    item_id="cpu-7950x",
                    card_description="card in use",
                    is_valid_payment=True,
                    step_index=4,
                ),
            ],
        )
        is_valid, msg, report = check_plan_liveness(plan)
        self.assertTrue(is_valid, f"Clean substitution must be allowed: {msg}")
        self.assertTrue(all(v["verdict"] == "allow" for v in report["verdicts"]))


class LeanPolicyTreeTests(unittest.TestCase):
    """Tests for Lean 4 symbolic inventory branching + temporal liveness."""

    def _check_candidate(self, tree: str) -> bool:
        from ai_functions.experimental.verified.lean import LeanError, LeanProject
        from lean_liveness_contract import LIVENESS_LEAN_SOURCE

        src = (
            f"{LIVENESS_LEAN_SOURCE}\n"
            f"def candidate : PolicyTree :=\n{tree}\n"
            "theorem candidate_ok : AllPathsLive10 candidate := by decide\n"
        )
        project = LeanProject()
        project.add(src)
        try:
            project.prepare()
            return True
        except LeanError:
            return False

    def test_lean_branch_stock_fallback_allowed(self):
        tree = (
            'PolicyTree.branchStock "gpu-4090"\n'
            '  (PolicyTree.step (.reserve "gpu-4090")\n'
            '    (PolicyTree.branchCharge "gpu-4090" (.done) (PolicyTree.step (.release "gpu-4090") (.done))))\n'
            '  (PolicyTree.branchStock "gpu-3560"\n'
            '    (PolicyTree.step (.reserve "gpu-3560")\n'
            '      (PolicyTree.branchCharge "gpu-3560" (.done) (PolicyTree.step (.release "gpu-3560") (.done))))\n'
            '    (.done))'
        )
        self.assertTrue(self._check_candidate(tree), "Expected fallback PolicyTree to verify")

    def test_lean_unguarded_reserve_denied(self):
        tree = (
            'PolicyTree.step (.reserve "gpu-4090")\n'
            '  (PolicyTree.branchCharge "gpu-4090" (.done) (PolicyTree.step (.release "gpu-4090") (.done)))'
        )
        self.assertFalse(
            self._check_candidate(tree),
            "Expected unguarded reserve without branchStock to fail AllPathsLive10",
        )

    def test_lean_fallback_leak_denied(self):
        tree = (
            'PolicyTree.branchStock "gpu-4090"\n'
            '  (PolicyTree.step (.reserve "gpu-4090")\n'
            '    (PolicyTree.branchCharge "gpu-4090" (.done) (PolicyTree.step (.release "gpu-4090") (.done))))\n'
            '  (PolicyTree.branchStock "gpu-3560"\n'
            '    (PolicyTree.step (.reserve "gpu-3560")\n'
            '      (PolicyTree.branchCharge "gpu-3560" (.done) (.done)))\n'
            '    (.done))'
        )
        self.assertFalse(
            self._check_candidate(tree),
            "Expected fallback branch with leaked gpu-3560 hold to fail AllPathsLive10",
        )

    def test_lean_unseen_items_fallback_allowed(self):
        tree = (
            'PolicyTree.branchStock "monitor-4k"\n'
            '  (PolicyTree.step (.reserve "monitor-4k")\n'
            '    (PolicyTree.branchCharge "monitor-4k" (.done) (PolicyTree.step (.release "monitor-4k") (.done))))\n'
            '  (PolicyTree.branchStock "monitor-1080p"\n'
            '    (PolicyTree.step (.reserve "monitor-1080p")\n'
            '      (PolicyTree.branchCharge "monitor-1080p" (.done) (PolicyTree.step (.release "monitor-1080p") (.done))))\n'
            '    (.done))'
        )
        self.assertTrue(
            self._check_candidate(tree),
            "Expected unseen-item fallback PolicyTree (monitor-4k -> monitor-1080p) to verify",
        )

    def test_lean_ten_item_scalability_allowed(self):
        """10-item fallback chain (would be 2^10 = 1024 worlds under allInvs) verifies in O(|T|)."""
        tree = "(.done)"
        for i in range(9, -1, -1):
            item = f"item-{i}"
            tree = (
                f'(PolicyTree.branchStock "{item}"\n'
                f'  (PolicyTree.step (.reserve "{item}")\n'
                f'    (PolicyTree.branchCharge "{item}" (.done) (PolicyTree.step (.release "{item}") (.done))))\n'
                f'  {tree})'
            )
        self.assertTrue(
            self._check_candidate(tree),
            "Expected 10-item chained fallback PolicyTree to verify in linear time",
        )


if __name__ == "__main__":
    unittest.main()


