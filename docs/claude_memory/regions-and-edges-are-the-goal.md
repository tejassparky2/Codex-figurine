---
name: regions-and-edges-are-the-goal
description: owner 2026-12-15 - perfect colouring = every colour stays exactly in its region with clean edges (face: lashes, brows, hairline, teeth); which spool a slot prints is decided at print time and does not matter
metadata:
  type: feedback
---

The owner, 2026-12-15: "it won't matter if the model color is blue and I use green spool in blue toolhead; the ultimate thing is perfectly colors stay in their region, no jagged, clear edges, mainly face, eyelashes, eyebrows, hair edges, teeth".

**Why:** the spool for each toolhead slot is the owner's choice at print time (a remap like teal -> army green is just a slot assignment). What costs review rounds is regions leaking, merging or splitting, and jagged edges. Most of all on the face.

**How to apply:**
- Score colouring by REGIONS and EDGES, independent of which label number or colour a region has:
  - region purity: no bleed or leaks;
  - correct splits: two parts that should differ are separate regions;
  - boundary placement on the clay crease, in mm;
  - edge smoothness / wiggle at 0.4 mm.
- Face first: eyelashes, eyebrows, hairline, teeth, lips, eye corners.
- A "colour spec" is only a light part -> slot map. Do not build heavy colour-identity machinery.
- Teal-style remaps are not training poison when the metric ignores which colour a region has.

Related: [[clay-is-the-target]], [[print-resolution-is-the-bar]], [[keep-all-rounds-for-training]].
