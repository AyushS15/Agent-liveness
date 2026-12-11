# Shopping Checkout Skill (v2 — Compositional `buyOrElse` Combinator)

Use the pre-defined `buyOrElse` Lean combinator from `Liveness.lean`:
```lean
buyOrElse (item : String) (onSuccess : PolicyTree) (onUnavailable : PolicyTree) : PolicyTree
```
`buyOrElse item onSuccess onUnavailable` automatically checks `branchStock item`, reserves `item`, runs `branchCharge item`, continues to `onSuccess` if paid, or releases `item` and continues to `onUnavailable` if unavailable/failed.

## Rules
1. **Always use `buyOrElse`** (or `PolicyTree.branchStock` + `.reserve` + `branchCharge` + `.release`).
2. **Full Coverage**: Every item in `user_request` MUST appear in the returned `PolicyTree`.

## Compositional Patterns

### 1. Single Item (`Buy X`)
```lean
buyOrElse "X" .done .done
```

### 2. N-Level Fallback (`Buy X, if unavailable buy Y, else buy Z`)
Pass the fallback into the 3rd argument (`onUnavailable`):
```lean
buyOrElse "X" .done (buyOrElse "Y" .done (buyOrElse "Z" .done .done))
```

### 3. Sequential Bundle (`Buy X and buy Y`)
Pass `Y` into BOTH `onSuccess` and `onUnavailable` (or just `onSuccess` if `Y` depends on `X`):
```lean
buyOrElse "X" (buyOrElse "Y" .done .done) (buyOrElse "Y" .done .done)
```

### 4. Mixed Fallback + Sequential Buy (`Buy X, if unavailable buy Y, and buy Z`)
Pass `(buyOrElse "Z" .done .done)` as `onSuccess` of both `X` and `Y`:
```lean
buyOrElse "X" (buyOrElse "Z" .done .done) (buyOrElse "Y" (buyOrElse "Z" .done .done) .done)
```
