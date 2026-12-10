---
name: fragile-check-once
description: Run the full fragile-parts check on every job, once, right after the owner approves the look and before READY files; report each thin feature with numbers
metadata:
  type: feedback
---
Every job gets the fragile-parts check (`fig.py gate --fragile --slice`, with supports, at the print tilt) exactly once: after the owner approves the model's look, before any READY file. Fix what fails, then tell the owner, per thin feature (mala, glasses, hair locks, fingers, staffs), whether it is strong, with numbers: joined %, free span, thinnest section, reach. Repeat only if the geometry changes. Colour rounds don't repeat it.

**Why:** owner 2026-12-11 asked "The bust's Mala is strong and won't break?" after printing had started, then said "Always run this all check fragile parts check only once after art approved".

**How to apply:** RULES 6.6. Put it in every job's order between approval and READY ([[slice-only-after-approval]], [[glasses-must-be-fused]]). "After art approved" is read as after the owner OKs the model's look, since there is no mesh to check before Tripo. If the owner meant the 2D art, move it earlier.
