---
name: no-lines-on-skin
description: Owner 2026-12-20 - no visible lines on printed skin (neck/jaw); check every print file for line causes before sending
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-20T16:10:22.946Z
---

Owner 2026-12-20, after line marks on two prints (kick girl neck + forearm; mala bust jaw/neck, Dec 11 print): "Please don't do lines like this check everything before giving to me".

**Why:** a line across a face or neck cannot be cleaned without visible sanding; it reached two customer prints.

**How to apply:**
- Strength boxes (modifier parts) must NOT change wall_loops or any wall/perimeter setting: that splits the outer wall where the box face cuts the skin = a visible seam line (kick girl). Infill-only boxes, or none.
- Before sending any READY file, check its slice for line causes on visible skin: modifier box faces crossing the surface, single-layer events (pause, long wait, speed/fan/temp jump, layer-time drop) at face/neck heights.
- Related: [[make-print-file-means]], [[chibi-neck-solid]], [[strong-hidden-from-front]].
