# A5 brief: owner circles on A4 V1 (2026-12-10). Worker = Opus xhigh, HARD TIME BOX 35 min, checkpoint to main at 15 min.

Owner sent `work/renders/owner_circles_a4_v1.jpg` (= our `work/renders/a4_hero_v1.png`, V1 white hair + gold trims) with
red circles and NO words. Interpret each circle by comparing the model with the art (`approved/` art; the a4 sheets put
art beside the model) at the same spot, fix toward the art, and SAY in the report what you read each circle as.

Read first: `docs/PROVEN_METHODS.md`, `A4_REPORT.md`, `A3E_REPORT.md`. Tools to reuse: `work/tools/a4_*.py`, `a3e_*.py`,
`a3b_staff.py`, `a3e_customer.py`. Start meshes: figure `work/figure_a4.npz` (V1 labels), staff `work/staff_a3b_col.npz`.
Labels: 0 skin, 1 black, 2 white, 3 gold, 5 gem (prints gold); staff red/gold.

Circles (image coordinates on the 923x2048 owner picture):
1. Staff orb (~150,230): the red orb shows a GOLD patch on its upper-left; the art orb is all red (the gold crescent only
   wraps round it). Likely fix: orb faces all red (sphere fit on the orb), crescent stays gold.
2. Ribbon at the staff's top, beside the head (~150,650): red ribbon tails + a skin-coloured bit just left of the ribbon.
   Compare with the art (two long red ribbon tails hanging from under the gold collar). Fix what differs.
3. Both eyes (~340,660 and ~650,690; the right circle spans the outer corner to the right of the eye): compare with the
   art eye crop. Known A4 gaps: liner heavier than the art, sculpted lash spikes, lower lashes on the outer half still skin
   (art has thin lower lashes there), right-eye outer flick. Do the art-closest fix that is printable (>= 0.4 mm lines).
4. Chest under the raised arm, near the collar (~400,1000): look for gold/black/skin leaking onto the white coat or a
   ragged trim edge; art = clean white coat, gold trim lines.
5. Shoulder / cape (~600,970): gold button + cape; look for specks, ragged trim, wrong colour vs art.

Rules: renders only (no export, no slicing, no git). New file prefix `a5_` for every output (never overwrite a4_*).
Outputs: `work/figure_a5.npz`, `work/staff_a5.npz` (if changed), and renders in `work/renders/`:
`a5_circles_before_after.png` (one row per circle: art crop | A4 | A5, at the art camera yaw -20 and front),
`a5_hero_v1.png` (front, lit, V1), `a5_eye_close.png`. Check the sides (yaw 0/+-35/+-60) of every changed spot.
Keep 0 open edges; specks pass after; protect masks respected. The 4-colour / 0-stop plan must not change.
Report: `A5_REPORT.md`-style row table (item | done/not | evidence mm2 | reason) as your final message.
