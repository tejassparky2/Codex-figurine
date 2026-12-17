---
name: leak-check-every-print-file
description: "Before ANY print file goes out: look at clay-beside-paint pictures of every head and the body, incl. from above and below; fix uncoloured edges and leaks first"
metadata:
  type: feedback
---

Never hand over a print file before the model IN THAT FILE was checked for uncoloured edges and colour leaks on
clay | paint pictures (`scripts/qa/leak_sheet.py`): every head at yaw 0, ±35, ±60, from above and from below, plus the body.

**Why:** owner 2026-12-17, circling the three men (glasses fix): "Please always check for uncolored edges and color leak before
giving print file". The colours were "approved" in round 1, so the file went out with a bare hair tip, bare brow tails and
rims, and a skin patch on the glasses. Approval of renders does not mean no leaks are left.

**How to apply:**
- After EVERY round (eye rounds too) run `scripts/qa/bare_edge.py` on ALL heads, not only the circled spot; owner 2026-12-17:
  "Not checking uncolored edges correctly you and tool also?" (bare strip under a brow; clay_check is blind to wide shapes
  and steep walls). Look from above at brow tops, and for small colour islands by eye.
- Run it on the final mesh, after every geometry fix too (a glasses fix makes new faces with new colour edges).
- The usual places: hair tips (top AND underside), brow ends / tails / undersides, rims beside the nose, hairline at the
  temples, between fingers, collars. After fixing one, look again from above: my own trim once left a bare patch.
- Fix = trace the edge on the clay as a polygon (`projects/birthday_dad_three_men/ready/c1_trace.py`), not a new automatic method.
Related: [[no-open-rows-before-sending]], [[clay-is-the-target]], [[check-sides-not-only-front]], [[strong-hidden-from-front]]
