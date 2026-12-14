---
name: print-resolution-is-the-bar
description: Colour fixes stop at what a 0.4 mm nozzle / 0.16 mm layers can print; sub-resolution leftovers are not worth more rounds (owner 2026-12-14)
metadata:
  node_type: memory
  type: feedback
  originSessionId: 5fae27c3-ba11-4497-b57c-ccb48bc875c2
  modified: 2026-12-14T08:15:16.050Z
---

On 2026-12-14, after a day of couple green saree fix rounds chasing 0.02-0.2 mm edge faults, the owner asked "why this takes hours days". He then said: "Do what 0.4mm nozzle and 0.16 layer can print".

**Why:** the printer cannot show detail below about one nozzle width (0.4 mm) or one layer (0.16 mm). Rounds spent on smaller faults delay shipping and change nothing on the print.

**How to apply:**
- Classify every open fault as PRINTS or BELOW PRINT RESOLUTION.
- PRINTS: width >= ~0.4 mm and area >= ~0.3 mm2, or visible on the as-printed G-code check (lash_coupon/tools/gcode_predict.py, color_v8x/lib/m6_gcode.py).
- Only PRINTS faults block READY files. List the others in the report without fixing them.
- Still fix whatever the owner circled. Still follow the clay: [[clay-is-the-target]].
- For 1-2 leftover spots that do print, offer the owner a quick Orca brush touch-up and keep his paint ([[paint-fix-patch-ready]]).
