---
name: strong-hidden-from-front
description: owner 2026-12-15: every model, every fragile feature gets strengthened by default, with the change hidden so the front looks the same
metadata:
  type: feedback
---
Every fragile feature is strengthened by default, on every model; never only reported. The change stays hidden, so yaw 0 and +-35 look identical to the approved colour round.

Owner 2026-12-15, after Krishna's feather failed the fragile check: "everything should be strong in all models and look same from front".

**Why:** owner prints break, or lose thin parts, when supports are pulled off (three glasses prints, the elf neck). He wants strength without any visible change.

**How to apply:**
- In the READY step, after the one fragile check ([[fragile-check-once]]), fix every FAIL row without asking: hidden ribs or webs from behind, deepen from behind, fill hidden gaps under folds, and support blockers.
- Colour each fix like what it touches.
- Show before/after at yaw 0 / +-35 (identical) and a back view with the change marked.
- Re-run fragile until every row passes, or explain each remaining row with numbers.
- Ask the owner only if the fix would show from the front.
