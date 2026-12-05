---
name: minimize-hand-painting
description: "Owner rule — always design for zero (or minimum) hand-painting; split parts, add pauses/swaps, re-plan tilt before leaving anything to paint"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-01T08:28:59.767Z
---

The owner does not like hand-painting (2026-12-01, family 70th colouring: "Color it, always look around for no to minimum hand paint, I don't prefer hand-painting, save it in rules"). It repeats 2026-11-28 ("the owner avoids hand-painting").

**Why:** every painted detail is extra labour per figurine and a quality risk. Printed colour is the product.

**How to apply, in this order, before ever leaving a colour to paint** (order changed by the owner 2026-12-05: "If pause possible please always go for pause and swap before split"):
1. Add filament swaps at pauses, planned at the print tilt with `scripts/pause_plan.py` (min-pause planner), for the whole model / all people together on one plate. Look for the "absent ... can swap" gaps.
2. Re-plan the turn/tilt of the whole piece. NEVER split without asking the owner (2026-12-05); with his OK only: split the figure into parts that each fit the 4 heads. Use separate bodies Tripo already made, or cut at contacts with `figurine-split`. Glue the parts onto the separately printed base.
3. Re-plan the tilt or a part's orientation so the colours separate by height.
4. Merge a colour into a near shelf colour only if the owner agrees, for example gold border to yellow.
5. Hand-paint only what is still left, and list it with its area in mm² in the print notes.

Every colour plan states its hand-paint area, the target being 0 mm². Related: [[pause-before-split]], [[u1-gold-swap-handpaint]], [[print-tilt-face-up]], [[filament-stock]].
