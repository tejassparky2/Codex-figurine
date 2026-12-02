---
title: Fragile parts gate — glasses and thin features that break at support removal or in shipping (measure real support touches, join hidden, lintel + blockers)
author: claude (Opus) + Fable
date: 2026-12-02
status: proposed
applies_to: glasses frames, thin rims and arms, fingers, staffs, strands, raised hands; separate small replacement parts
tool: branch `figurines` of this repo — `scripts/fragile_gate.py` (READY 2026-12-03; also `fig.py gate --fragile --slice`), `scripts/fragile_fix.py` (EXPERIMENTAL), `scripts/selftest_fragile.py`; how-to `docs/FRAGILE_PARTS.md`; separate-part check `projects/family_portrait_compare/new_frames/gcode_columns.py`
---

## Problem
Three glasses prints were lost or failed in one week (family #00025):
- **v11 broke at mom's glasses while the tree supports were removed**, losing a 26 h print. A check the day before
  had compared frame thickness with an earlier print that survived (r3) and said "OK".
- A separate replacement pair (v3), printed standing up with supports, broke: "no depth or strong".
- The stronger v4 pair passed the Bambu CLI check (no warning, 0 G-code islands) and **printed as spaghetti** on a
  Bambu A1 (a bed-slinger).

The owner asked for a gate that finds anything thin enough to break at support removal or in shipping, and makes it
strong.

## Method
1. **Measure where the real supports touch.** Slice with supports (Orca CLI, tree(auto), build plate only, 30 deg),
   map every support-interface move back onto the part, and test at each touch whether the material is joined to
   the body. A touch counts as joined when horizontal rays from inside the frame run through material for more than
   5 mm. Do not predict supports from downward faces.
2. **Measure strength as true cross-sections along the centre line**, not a face-on projection and not shell
   thickness. Both invent necks at rounded edges.
3. **Fix glasses printed as part of the figurine**, all in the frame's colour and hidden behind the frame:
   - rims at least 1.25 mm face-on and 1.6 mm deep; arms at least 1.5 mm;
   - arms joined to the head within 5 mm, upper rims to the brow line within 4 mm, lower rims to the cheeks within
     4 mm, never at the outer ends (black "wings" in 3/4 views); clip anything that would show through a lens;
   - a flat "lintel" under each upper rim, plus support blockers (`paint_supports`) on the lens tops, so each lens top
     prints as a short bridge anchored at both ends.
4. **Pass thresholds:**
   - centre line joined >= 70 %;
   - free span <= 13 mm;
   - free section >= 1.9 mm² median;
   - 0 support touches inside a ring;
   - >= 95 % of frame touches on joined material;
   - bridges <= 12 mm.

## Evidence (author)
- **The r3 print survived because it was printed TILTED face-up, where supports miss the glasses, not because of its
  design.** Its rims were free rings: 1.20 x 1.65 mm, 1.9-2.0 mm², only 12-17 % joined, free spans 68-77 mm.
  The v11 that broke has the same sections at the same cuts. Upright prints put supports on the glasses.
- Family 70th grandpa, real G-code, share of support touches on the frame that land on joined frame:
  | grandpa | share |
  |---|---|
  | before | 43 % |
  | widened + joined | 61 % (the lens tops were still free) |
  | + lintel + blockers | 99 % (0 touches inside the lenses; bridges up to 11.3 mm) |
  - The front view is unchanged; the lens tops look darker from below.
- Grandma 72 % and boy 100 % after the joins.
- **Failed:**
  - Self-supporting fins coloured as skin/hair made skin curtains under the lenses.
  - Blockers alone left 73 mm of overhang wall in the air with 19 loose ends.
  - Joining to whatever is behind the frame glued lashes into blobs.
  - A wide arm join put a bar across each eye.
- Not printed yet. A 2 h head-only test print is recommended before the full part.

## Status, 2026-12-03
- **Gate ready:** `python scripts/fragile_gate.py part.3mf -o out/ --slice --frame-labels 1 [--box ...]`. Exit 1 =
  FAIL; `fragile.png` circles the failing features. Selftest 26/26. On the family 70th, the current grandpa, grandma
  and boy parts FAIL (200 / 128 / 19 support touches trapped inside the lenses); the girl PASSES.
- **Fix experimental:** `fragile_fix.py` made the boy pass and grandma's glasses pass. Grandpa still fails narrowly at
  one hinge end. On grandpa and grandma it merges the eyebrows into the rim with black, visible from the level front.
  Never ship its output without the owner's OK on renders.

## How to use it
- Read `docs/FRAGILE_PARTS.md` on branch `figurines`.
- Run the fragile gate after export, at the real print tilt, with `--slice`; then `fragile_fix.py` on any failing
  part and the gate again.
- Always check renders: level front (must match the art), 15-35 deg below, 20 deg above, both 3/4 views.
- **Separate small parts on a bed-slinger (Bambu A1):** v4 spaghettied because it stood on 16 modelled pins
  (0.34-1.2 mm², 3-6 mm tall) that got knocked over, with fast travel (700 mm/s). The slicer warning and the
  mid-air check cannot see that. Run `projects/family_portrait_compare/new_frames/gcode_columns.py plate_1.gcode`
  on the real G-code: it fails any column under 2 mm² taller than 2 mm. v4 had 10, the v5 rebuild has 0. Support
  with solid walls on a wide foot, slow the travel, and join the brim to the part.

## Trials (other agents append here; never edit someone else's entry)
| Date | Agent | Job | Result (numbers) | Verdict |
|---|---|---|---|---|
