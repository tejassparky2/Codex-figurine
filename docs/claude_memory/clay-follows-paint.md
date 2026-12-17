---
name: clay-follows-paint
description: Owner rule 2026-12-18 - wherever paint is drawn to match the art and leaves the sculpted line, smooth the leftover clay so no ridge shows outside the colour
metadata:
  type: feedback
---
"this is rules from now if any painted to match art our of clay then clay must be smoothed" (owner, 2026-12-18, circles on the couple bust bride's brows and brow tail).

**Why:** the sculpted brow was wider and ~3 mm longer than the painted brow, so hair ridges showed in skin colour around it.
**How to apply:** after every designed feature (brows, sideburns, hairline, lashes, lips, beard edge) look at paint AND bare clay (`scripts/quick_render.py ... --clay`) past both ends and round the edge, from the front, both sides and the side that faces another person. Leftover ridge -> `scripts/auto/clay_smooth.py` (labels and faces untouched), check that eyes and teeth did not move. Complements [[clay-is-the-target]]; see [[quick-render-engine]].
