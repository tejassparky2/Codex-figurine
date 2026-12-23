---
name: small-parts-lie-down
description: small glued parts (arms, rims) print lying on their hidden side; check with first_layer.py that a brim is really drawn before sending
metadata:
  type: feedback
---

Owner 2026-12-22 "Arms getting failed and not sticking": the boy's push-on arm stood on its hollow end, 1 mm2 of the part touched the plate, the brim was set but the slicer drew none, and the A1 moves the bed.

**Why:** a set brim is not a drawn brim, and supports alone do not hold a tall small part.
**How to apply:** lay the part on its hidden (glue) side, slow walls, brim 8 mm; run `scripts/qa/first_layer.py plate_1.gcode` before sending (part + brim >= 20 mm2); add glue room where the supports touch ([[glue-is-super-glue]], [[glue-fit-before-ready]]).

**2026-12-24 (clock stand v3 failed 3 times on the A1):** long thin parts need a flat plate side (chamfer 0.25 mm at most), a drawn 6 mm brim, 30 mm from the plate rim, slow first layer, fan off for 4 layers. `scripts/qa/first_layer.py` now warns for "edge hangs" and "no brim": run it on every A1 plate before sending. Lesson X46.
