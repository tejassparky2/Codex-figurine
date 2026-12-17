---
name: printed-lessons-2026-12-18
description: What came out badly on real prints (stuck supports under the chin, broken bindi, hanging earrings snapped) and the minimum sizes that follow
metadata:
  type: feedback
---

Owner photos 2026-12-18 ("The stubborn supports like this sticks hard", "the bindi you draw didn't printed well", "Earrings came off").

- **Stuck supports (kurta boy, upright, chin/nose/lip):** top Z 0.2 is rounded to whole layers, so about 13 % of the contact has a gap of only ONE layer (0.16 mm) (`scripts/qa/support_gap.py`). Top Z 0.28 + interface spacing 0.5 gives at least two layers (0.32) everywhere, same time. NOT proven on a print; the owner declined a test piece (2026-12-18) and prefers tilting figures instead.
- **Bindi (200 mm bride):** drawn 1.4 x 1.1 mm (about 7 layers) -> two smears. Minimum for any painted dot: about 2.2 mm round (13+ layers, 5 lines wide). The sindoor (0.8 x 2.6 mm) printed acceptably. The nath printed as a blob.
- **Hanging earrings (200 mm bride, file name STRONGEAR):** the stem was thickened only as far as it stayed invisible; the drop still snapped off. A hanging earring must be fused to the neck/cheek/hair behind it, or be a separate glued part; never ship on "thickened invisibly".

**Why:** these passed our checks on screen and failed in his hand.
**How to apply:** check the three rows on every bride / upright figure before READY. Related: [[bindi-always-flat-paint]], [[strong-hidden-from-front]], [[print-resolution-is-the-bar]].
