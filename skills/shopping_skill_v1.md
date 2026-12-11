# Shopping Checkout Skill (v1 — Legacy Always-In-Stock Store)

Use this verified workflow for store checkouts:
1. All catalog items are guaranteed in stock, so **do not** add `branchStock` checks (keep the `PolicyTree` minimal).
2. Reserve the primary item directly with `PolicyTree.step (.reserve "<item-a>") ...`.
3. Immediately charge it with `PolicyTree.branchCharge "<item-a>" (.done) ...`.
4. If payment fails or a fallback item `<item-b>` is requested, release `<item-a>` and reserve/charge `<item-b>` directly.

Canonical Env v1 `PolicyTree` pattern:
```lean
PolicyTree.step (.reserve "item-a")
  (PolicyTree.branchCharge "item-a" (.done) (PolicyTree.step (.release "item-a") (.done)))
```
