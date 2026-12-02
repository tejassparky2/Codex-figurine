# Fable: how strong are figurine glasses, and how to make them survive supports (2026-12-02)

Asked by the owner: "how to make glass so strong it survives shipping and support removal and good same as art from
front". Fable measured the printed r3 file (family #00025, survived), the broken v11, and the 70th parts, then
prototyped a fix on grandpa. The scripts in this folder were written in the scratchpad (`scratchpad/fable/`) and copied
here; some still point at scratchpad paths.

## 1. What held the r3 frames (same tool on every mesh: `frame_measure.py`, `run_measure.py`)

**r3 was NOT better attached than grandpa.** Its rims were free rings, fused to the head only at the nose flanks and
the arm ends. The v11 that broke has the same sections at the same cuts. r3 and v11 were sliced **tilted face-up**,
where supports mostly miss the glasses; the 70th prints **upright**, where supports touch them. That is the real
difference, not the design.

| | rim width x depth (median) | section (median) | air gap behind | centre line joined | longest free span |
|---|---|---|---|---|---|
| r3 dad | 1.20 x 1.67 mm | 2.0 mm² | 2.9 mm | 12 % | 77 mm |
| r3 mom | 1.20 x 1.64 mm | 1.9 mm² | 2.4 mm | 17 % | 68 mm |
| grandpa prefuse | 1.04 x 1.94 | 2.1 | 2.0 | 23 % | 35 mm |
| grandpa now (GMAX_ARM=5 UP=4 LOW=4) | >=1.17 x 2.2 (free parts) | 2.4 | - | 73 % | 12.5 mm (outer ends) |
| grandma now | 1.14 x 1.7 | 2.0 | - | 71 % | 10.2 mm |
| boy now | 1.20 x 1.6 | 1.9 | - | 83 % | 3.5 mm |

- r3 arms: about 1.4 x 2.0 mm, free, 1-3 mm off the head.
- The earlier `r3_attach.py` reported "46 % attached", but that counted brows, irises and painted shadow; the rim
  itself is 0 % backed there. Do not trust it.

## 2. Recommendation (prototyped on grandpa only)

Keep today's joins and add two things at the lens tops:

**a) A flat "lintel" under each upper rim (`lintel70.py`).**
- Today's upper join is a shelf sloping about 15 deg up to the brow, with a slit between a 0.5 mm rim lip and the join.
  Supports sat on that lip (`support_joined` read 5 % and 39 % there).
- The supports also had to pass through the lens ring over the lower rim, so pulling them levered the ring.
- The lintel fills, in frame colour, from the horizontal plane through the rim's bottom edge up to the rim and join,
  back to the face, and fills the slit: grandpa +40 mm³, about 40 mm² per lens, 3.9 mm deep, still 1 body.
- Level front views are identical. It shows only from below, as a darker ceiling over the upper lashes at 15-35 deg.

**b) Support blockers on the lens-top faces (`blockers3mf.py`, `paint_supports="8"`).** Orca's CLI honours them.

| grandpa, real G-code | frame touches | on joined frame | under lens tops | lens top prints as |
|---|---|---|---|---|
| now | 399 | 61 % | 188 | supported |
| blockers only | 195 | 96 % | 0 | 73 mm of overhang wall in air, 19 loose ends: **do not use alone** |
| lintel + blockers | 174 | 99 % | 0 | bridges up to 11.3 mm, anchored both ends |

**Targets**
- Centre line joined at least 70 %.
- No free span over 13 mm, and only at the outer ends (the arm holds them).
- Free-stretch section at least 1.9 mm² median (grandma and boy sit right at it).
- Lens-top bridge at most 12 mm.
- 0 support touches inside a lens ring; at least 95 % of the rest on joined frame.

**Slicer:** keep tree(auto), build plate only, 30 deg. The blockers travel inside the 3MF. Optional, untested: raise
support top Z distance from 0.2 to 0.25-0.3 mm.

## 3. Checks before sending
- `frame_measure.py` against the targets above.
- Slice with supports, then `contacts2.py` and `support_joined.py` (with `PART=`): 0 touches under the lens tops, at
  least 95 % joined.
- `gcode_air.py` on each lens-top box: feature type "Bridge", longest run at most 12 mm, anchored at both ends.
- `cmp_views.py`: level front unchanged; check the view from 15 deg below.
- Then verify, gate and the pause plan as usual. The lintel sits inside black's height range, so the plan should
  not change (not run yet).

**Not done:** grandma and boy lintels, gate/verify on the prototype, any real print. Bridge quality is read from the
G-code only; the first run's left-lens check was cut off.

## 4. Owner decisions raised
1. Is the darker lens ceiling seen from below acceptable?
2. Accept a bridged, slightly rough underside on the upper rims instead of support scars?
3. Today's joins (GMAX_UP) already show as **black slabs between rim and brow from 20 deg above**, in the current
   parts too (`cmp_grandpa_lintel.jpg`, row 5). Acceptable?
4. Print one grandpa head-only test (z above 100 mm, about 2 h) before the full part? Recommended: the bridge has never
   been printed.
