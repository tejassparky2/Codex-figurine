# couple bust r3k: both bride eyes on the sculpted iris discs (renders only)

Owner on r3i, both eyes circled: "Here iris still not good". Base = color_r3j parts (+ r3j's `j8_fold.py` label patch).
Run: `run_r3k.sh`; gates: `gates.sh`. Sheets: `renders/r3k_eyes.jpg` (art | r3i | r3k | clay + fitted disc, front and
+-30), `renders/r3k_kurta_streak.jpg`, `renders/final/` (hero, turnaround, face close-ups).

## What was done
| Item | State | Evidence |
|---|---|---|
| Iris on the sculpted disc, viewer-left eye | done | edge off the disc 0.47 -> 0.09 mm (centre 0.47 -> 0.18), limit 0.21 |
| Iris on the sculpted disc, viewer-right eye | done | edge off 0.69 -> 0.155 mm (centre 0.67 -> 0.14) |
| White only on the eyeball, lower lid rim skin, pointed corners | done by picture; checker: right eye PASS (white on lids 0, skin inside 0.031 mm2); left eye UNSURE (see open) | `work/eye_b_r3k.log`, r3k_eyes.jpg |
| Upper lash solid, smooth top, no skin line, no fork at the inner end | done by picture; eye_rules lash width rows FAIL (see open) | lash holes 0.0106 -> 0.001 / 0.0083 -> 0.0002 mm2, lash cover 1.0 / 1.0 |
| Edges cut along the outlines (no saw-teeth) | done | `beard_outline.py` `cut` on opening, lash and iris; 2,272,530 faces, 0 open / non-manifold edges |
| r3j fold patch on the r3k bride | done (was not in it yet) | `j8_fold.py`: 281.17 mm2 labels, nearest change 33.2 mm from an eye |
| Kurta spot inside her gold band | done | groom: 345 brown faces (8.6 mm2 surface, 2.7-3.7 mm2 on screen) -> new key `brush_gold` (label stays brown = printed brown, brushed gold like her band); gone from yaw 0/30/60 at elevation -20/0/+20 |
| Skin speck below it | done | 83 faces, 1.14 mm2 skin -> brown: only the tip the camera sees; the rest of that 35 mm2 skin piece is hidden between the parts and stays |
| Groom's eyes checked, not changed | reported | sculpted discs in both eyes (dish, r 1.30 mm); painted iris r 1.54, edge 0.56 / 0.60 mm past the disc on one side -> FAIL by the new rule |

Sculpted disc (bride, eye frame mm, fitted on the uncut r3i mesh): viewer-left centre (-1.424, 0.699), viewer-right
(-1.543, 0.053), radius 1.019 in both, a shallow DISH. The same fit on the cut r3k mesh gives (-1.373, 0.529) and
(-1.449, -0.057), r 0.998: the up / down position of the fit is loose (the lids hide the top and bottom of the disc),
which is why the check compares the iris EDGES row by row and not the centres.

## Shared tools
- `scripts/eye_opening.py`: `iris_disc`, `iris_discs` (same polarity and radius in both eyes), `painted_iris`,
  `check_iris`; `--check` FAILs when the painted iris edges are on average more than 0.25 mm x eye scale from a DISH
  disc, and then white on the lids is a FAIL (was WARN). DOME disc = WARN (`--fail-dome`). `--no-disc` skips.
  `check_paint` no longer counts white beyond an unsupported part of the outline.
- `scripts/qa/eye_rules.py`: rows "sculpted iris disc" and "painted iris edge off the sculpted disc".
- `scripts/beard_outline.py`: spec key `own_pixel`.
- `scripts/selftest_eye_opening.py`: synthetic dish eye (5 cases) + fixtures bride r3i (must FAIL) and r3k.
- RULES 4.10: "SCULPTED IRIS DISC wins".

## Gates, bride (r3j -> r3k)
- eye_opening: r3i / r3j FAIL both eyes -> r3k right PASS, left UNSURE, 0 failing.
- eye_rules: 6 failing rows -> 4 (left white side 0.178 mm < 0.2; lash width p05 0.153 / 0.238 mm < 0.38; lash mean
  left 0.243 vs right 0.387).
- face_gate: FAIL, 5 printable -> 5: corner wedges viewer-left eye inner 0.129 -> 0.345, outer new 0.313 mm2,
  viewer-right inner 0.389 -> 0.116; the 0.39 mm2 eye row is gone; 2 brow tails 0.06 mm2 as before.
- clay_check: uncoloured 0, spill 2.562 -> 2.543 mm2, off-crease 51.2 -> 49.35 mm.

## Open
1. Left eye: the checker's own outline changes on the cut mesh (lid support 0.89 -> 0.84, below its 0.85 limit) and
   then counts 1.09 mm2 "skin inside"; in the renders the white fills the opening. Not explained yet.
2. Lash thickness: thinner than eye_rules' 0.38 mm minimum on both eyes (r3i also failed that row: 0.289 / 0.327), and
   the two means differ. The owner called the r3i left lash a heavy block; RULES 4.10 says a thin lash. Thicker = raise
   the `top` lines in `tools/k4_spec.py`.
3. face_gate corner wedges: the lash wing reaches past the opening at the outer corner as in the art, so the gate's
   hull holds skin there.
4. Left iris leaves 0.18 mm of white on its outer side (the disc sits that close to the corner).
5. Groom's irises vs his sculpted discs: owner decision.
6. Pause plan not re-run (r3j note); no export, no slice.

## Failed on the way
- Disc from |curvature| alone: the circle sat on the wrong side of the one strong edge line (right eye) -> polarity
  from the detrended height step.
- Share-of-arc score: a small circle (r 0.7) won -> explained edge length minus unsupported arc, one radius for both eyes.
- Iris region as a plain disc: only a black crescent (regions test the ORIGINAL labels) -> disc clipped by the opening.
- Painted-iris circle by a plain robust fit: followed the lash border (r 2.3 mm) -> RANSAC circle; centre distance as
  the criterion: loose up / down -> edge distance per row.

## Selftests (final code)
- `selftest_eye_opening.py --jobs`: 33 ok, 0 failed (`work/selftest_eye.log`). Must-FAIL: groom r3c, r3d, bride r3c,
  bride r3i. Groom r3e (approved) PASS on the almond paint in both cameras; his disc result is printed, not asserted
  (dish r 1.30, paint edge off 0.56 / 0.60 mm). Bride r3k: iris on the disc in both eyes, no eye FAIL (left UNSURE).
- Approved models, disc column: saree bride / groom v8 no disc; teal bust a DOME r 1.09 (edge off 0.13 / 0.34 mm: WARN
  only); white tee (Pixar) a dish r 1.30 with the designed big iris 0.98 / 0.35 mm off: `eye_rules.py` reports the disc
  row as INFO for Pixar style, but `eye_opening.py --check` has no style switch (its trace on that Pixar eye is
  already UNSURE, so it does not FAIL).
- `selftest_beard_outline.py`: 22 passed (no case for `own_pixel` yet).
