# couple_green_saree round r1g: bride eyes like the owner's reference (Opus, high effort; target 45 min)

Owner, 2026-12-08, sending a reference render of the couple (local only, never push:
`approved/eye_ref/owner_eye_ref.jpg`; eye crops `approved/eye_ref/ref_bride_eyes.png`, `ref_groom_eyes.png`):
"Please make eyes like this". The groom's eyes (r1e) are approved and already close to the reference: leave him.

## Start from
`color_r1f/work/final/bride.npz` (r1f) + its tools: `color_r1f/f1_design.py` (designed eyes + brows on the sculpted
openings and pads), `f2_ball.py`, `f3_specks.py`, `final_r1f.sh`, `face_sweep.py`, `r1f_renders.py`. Read
`color_r1f/REPORT.md`, `docs/PROVEN_METHODS.md` (incl. the speed rows T1-T4), `color_r1/LESSONS.md`.

## What the reference shows (measured by the coordinator on `ref_bride_eyes.png`, W = eye opening width)
r1f made a narrow almond (h/W 0.30), iris 0.405 W, a lash flick lifting outward, short brows. The reference differs:
- **Opening rounder:** h/W about 0.38 (r1f 0.30). Corners still pointed (almond), the upper lid a fuller arch.
  The sculpted opening is only ~1.1 mm high: get the shape by a slightly narrower designed almond (about 0.9 x the
  sculpted width, corners kept on the sculpt's corner creases) and/or by raising the designed upper lid line up to
  0.15 mm onto the lid. Whatever you choose, show it next to the grey sculpt and the reference.
- **Iris bigger:** about 0.45 W, black, touching the lower lid, its top ~15 % under the upper lid, centred (same
  gaze). White clearly on BOTH sides (about 0.25-0.3 W each).
- **Lash:** a thin upper line along the whole upper lid, slightly heavier on the outer half, curving DOWN into the
  outer corner. No outward flick. 0.40 mm minimum (the reference's line is thinner, but thinner does not print).
  No black on the lower lid.
- **No catchlight:** the reference has a white glint, but at this size it would be a ~0.07 mm² dot, below what prints
  (RULES 4.10). Say so in the report.
- **Brows:** thin arches, LONGER than r1f: from above the inner eye corner to about 0.25 W past the outer corner, peak
  about 0.6 of the way out. Keep them on the clay where possible; where the temple wraps, flatten the tail rather than
  hook it (r1f lesson), and check at y+-35 / +-60. Width 0.45 -> 0.42 mm, square ends.

## Checks (speed rows T2/T3: crop-local, one export at the end)
- Crops at >= 50 px/mm, yaw 0 / +-35 / +-60, above/below: grey | r1f | r1g | reference. Write
  `color_r1g/work/mid_*.png` as soon as the design exists (the coordinator reviews it mid-round), then the final chain.
- autocheck 0 undeclared (declarations: `color_r1f/declared_autocheck_bride.json`), thin black >= 0.40 mm, hair_edge OK,
  gate --slice PASS, verify_3mf, pause plan unchanged (2 stops at -25), outside the eye/brow box identical to r1f.
- Export bride to `models/parts_r1g/` (copy the r1e groom file there unchanged).
- Renders: face vs reference vs art; then re-run `hero_r1f/joint_hero.py color_r1e/work/final/groom.npz
  color_r1g/work/final/bride.npz color_r1g/hero` for the joined hero.

## Rules
Write only in `color_r1g/` and `models/parts_r1g/`. No commits, no paid calls, `scripts/f1/waitfor.py --ram 3`, kill
your python children. Only her eyes and brows change. Return the full report as your final message.
