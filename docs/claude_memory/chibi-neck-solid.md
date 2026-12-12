---
name: chibi-neck-solid
description: Big-head figures snap at the neck during support removal; measure the neck, print the neck band solid, easy supports
metadata:
  type: feedback
---

Owner 2026-12-12: the elf's neck snapped while removing supports ("make sure this not repeats", "should look same from
front but should be strong and not snap", "make neck or any strong should not snap while removing support on shipping").

**Why:** a 58.5 mm2 neck (3 walls + 10 % infill, supports at Z 0.16) carried the whole chibi head; the fragile gate only
checks thin features and passed it. A failed print wastes ~12 h and the owner cannot glue a neck.

**How to apply:** on every big-head figure measure the bare neck (a22_neck.py), widen it only where skin shows
(a22_neck_column.py), add a solid height-range band over the neck (a22_solid_band.py: 100 % infill, 6 walls) and
easy-removal supports (set_support.py). Details in docs/FRAGILE_PARTS.md. Related: [[fragile-check-once]], [[print-tilt-face-up]].
