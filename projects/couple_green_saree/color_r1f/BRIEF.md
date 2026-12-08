# couple_green_saree round r1f: bride eyes + brows to match the art (Opus, high effort)

Owner, 2026-12-08, after the r1e renders: "Please match her eyes and eyebrows to art grooms looks ok".
So: the groom is approved as r1e; change ONLY the bride's eyes and brows.

## Start from
`color_r1e/work/final/bride.npz` (+ `color_r1e/work/final/groom.npz`, unchanged). Tools: `color_r1e/*.py` (e2_eyes.py did
the groom's designed eyes: reuse its almond/iris/lash design for her), `color_r1e/final2_r1e.sh`, `r1e.py`, `rv.py`,
`color_r1d/coord_sweep.py`. Read `docs/PROVEN_METHODS.md` (apply every row), `color_r1/LESSONS.md`, `color_r1e/REPORT.md`.

## Art target (`approved/couple_green_saree_v2.png`, crop 350,60 - 470,140; 8x: `color_r1e/coord/art_bride_eyes.png`)
Current model: `color_r1e/coord/face_bride_0_y0_e0.png` (irises nearly fill the opening, small white wedges, heavy lash;
brows thick, straight, slanted strokes).
- **Eyes:** almond openings on the sculpted lids. Iris diameter about 0.5 x opening WIDTH, centred (same gaze, she
  looks at the camera), its top hidden by the upper lid (about 20 %), touching the lower lid. Clear white on BOTH sides
  of the iris (each side about 0.25 x width). Thin dark upper lash line along the whole upper lid, 0.40-0.45 mm, a slight
  outward lift at the outer corner as in the art, ends cut square. No black on the lower lid. Mirror the SHAPE only.
- **Brows:** thin, arched, as in the art. Start above the inner eye corner, rise to a peak at about 2/3 of the length
  outward, then a short tail down past the outer eye corner. Width about 0.55 mm at the inner end, tapering to about
  0.42 mm at the tail (never thinner: printability), smooth csmooth edges, square tail end. Place on the sculpted brow
  ridge, measure the art's brow-to-eye gap (in eye widths) and match it. Symmetric (mirrored about her face frame).
- Overlay the design on the art (scaled by the eye centres) and show both side by side.

## Checks
- Every thin black part >= 0.40 mm (autocheck strands); 0 undeclared autocheck leaks (declarations in
  `color_r1e/declared_autocheck_bride.json`); hair_edge OK; the pause plan unchanged (2 stops at -25; the brows and
  lash must stay in black, which is loaded from the 148.6 stop).
- Crops at >= 50 px/mm at yaw 0 / +-35 / +-60 and from above/below, next to the grey sculpt and the art.
- Export via the r1e chain to `models/parts_r1f/` (bride only; copy the r1e groom 3MF there unchanged), gate --slice,
  verify_3mf, `coord_sweep.py` on the bride, lit turnaround + face close-up next to the art.

## Rules
- Write only in `color_r1f/` and `models/parts_r1f/`. No commits, no paid calls, `scripts/f1/waitfor.py --ram 3`, kill
  your own python children.
- Do not touch anything but her eyes and brows (not the bindi, sindoor, nath, hair, lips).
- Return the full report as your final message (numbers, the PROVEN_METHODS row table, every check, render paths).
