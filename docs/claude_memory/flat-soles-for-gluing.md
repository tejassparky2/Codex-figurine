---
name: flat-soles-for-gluing
description: Figurines glued to a base need flat soles; curved soles print on supports and won't glue (army-doctor couple, 2026-11-30)
metadata:
  type: feedback
---

On 2026-11-30 the owner could not glue the upright army-doctor couple (v7, 150 mm) to its base. He blamed "hard support and uneven down side". Even after removing all the support, it still would not glue.

Measured from `base/fit.json`: only 306 mm² of the soles is within 0.6 mm of the floor, against 546 mm² at 1.5 mm. The rest of the sole curves up, so it printed on supports. Once the supports came off, the figure rocked on a few points, and glue on glossy PLA had almost no contact.

**Why:** a 1 mm locating pocket cannot make up for curved soles plus support scars.

**How to apply:**
- Before exporting any figurine that goes on a base, plane-cut the bottom 1–1.5 mm so every sole is flat, and check that the flat contact is at least about 80% of the 1.5 mm footprint.
- For finished prints, tell the owner:
  - sand the soles flat on sandpaper laid on a tile, using a marker to check that all of each sole is sanded;
  - use super glue gel (owner 2026-12-22: always super glue or gel, NEVER epoxy);
  - add 1.75 mm filament pins for strength.
- A base pocket of 2.5–3 mm cut from the 4 mm foot outline (feet4) gives side grip.

See [[verify-before-declaring-done]] and [[print-tilt-face-up]].

**Update 2026-12-19 (owner photo of printed black shoes with heel blocks):** "Fron now on don't make shoes like this let shoe be flat which helps to glue well not up down like this". The plane cut alone leaves Tripo's heel block + arch gap. From now on every shoe = ONE flat sole: fill the arch down to the floor inside the shoe outline, then cut (RULES 5.7b). Not yet in `pipeline/solecut.py` (open). Never tell him to sand ([[split-family6-way]]).
