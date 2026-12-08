# couple_green_saree round r1e: the faults the coordinator's close-up sweep found in r1d (Opus, high effort)

Coordinator, 2026-12-08 ~07:20. r1d reached 0 undeclared leaks and passes the gate, but the owner wants
"every edges all 3 dimensions" clean, and a 50 px/mm sweep (`color_r1d/coord/`, script `color_r1d/coord_sweep.py`)
still shows these faults. Fix exactly these, prove each with a before/after crop at >= 50 px/mm next to the grey sculpt,
and change nothing else.

## Start from
`color_r1d/work/final/groom.npz`, `color_r1d/work/final/bride.npz` (the delivered r1d). r1d tools: `color_r1d/g*.py`,
`final2_r1d.sh` (export chain incl. `g11b_patch.py` weld fix), `r1d.py` (frames, FACE_YAW, face_shots), `rv.py`.
Read `docs/PROVEN_METHODS.md` and apply every row; `color_r1/LESSONS.md`; `color_r1d/REPORT.md`.

## Faults (file = coordinator crop showing it)
1. **Groom eyes are WALL-EYED and ragged** (`coord/face_groom_0_y0_e0.png`, `_2_y-35_e0.png`).
   - Both irises sit on the OUTER side of each opening (his right eye's iris toward his right ear, his left toward his
     left ear). r1d mirrored the iris offset. RULES 4.10 = the SAME gaze: in the art he looks straight at the camera, so
     each iris is centred in its opening (or both shifted the same way), with white visible on BOTH sides.
   - The iris is too big for the opening: aim at 0.58 x opening width with a 0.4 mm lash (opening under 1.8 mm high),
     clipped by the lids.
   - The upper lash is a ragged band with spikes (it followed the serrated sculpt of the lid). Make it a designed band
     of constant width 0.40-0.45 mm along the upper lid curve, smooth ends cut square. No black on the lower lid.
   - Eye whites = one clean almond each side of the iris, no wedges.
2. **Groom rim inner/outer edges have teeth at yaw 0 and +-35** (same crops, left lens inner edge, right lens inner
   edge). The crease snap followed a noisy crease. Keep the frame object, but csmooth its boundary (sigma 0.4-0.5)
   wherever the crease is not crisp, then re-snap only where the dihedral is strong. Measure wiggle on the frame chain
   before/after (r1d: 0.279).
3. **Groom side fill at yaw +-60 / +-90** (`coord/face_groom_3_y60_e0.png`): black blobs with ragged outlines seen
   through the lens onto the eye/cheek area. Black may only be on the frame and the fill geometry; the face skin, lash
   and eye behind the lens keep their own colours. Smooth the fill outline (designed line).
4. **Groom shoulder stole** (`coord/body_groom_z2_0.png` y0/y90/y135): the gold border edges on the shoulder top and
   the back stole top are wavy; a ragged green fragment on the back shoulder; the back collar's lower gold edge is
   ragged. Constant-width designed borders (C7) along the sculpted stole edge.
5. **Bride blouse edges** (`coord/body_bride_z2_0.png` y90/y135): the red blouse lower hem against the green saree on
   her back/side is wavy, and both sleeve hems against skin are jagged (with a spike on her right arm at the back).
   Trace the sculpted hem creases (C1), else a designed smooth line.
6. **Bride bangles** (`coord/wrist_a.png`, `wrist_b.png`): the bands are fine in the middle, but where the stack meets
   the saree/skin there are spiky green/gold fringes (y0 e0 bottom, y40 bottom-left, y0 e50 top-right). The outer
   ends of the stack must be a clean circle (plane cut) too; anything outside the end ring takes the saree/skin.
7. **Bride nath** (`coord/face_bride_0_y0_e0.png`): the gold outline is jagged on its outer side; gold must sit on the
   nath geometry exactly (it is a separate added body: colour by body / by the added faces, not by paint).
8. **Bride eyes** (same crop): the iris nearly fills the opening; check RULES 4.10 sizes and that both eyes have the
   same gaze (looks OK) and a clean lash (a bump on the top of her right lash). Change only if it fails the rule.

## Then (as r1d)
- Detectors after each batch: autocheck (0 undeclared; use `color_r1d/declared_autocheck_*.json`), hair_edge (groom
  head frame explicit), wiggle per object, and `coord_sweep.py` on the result. Track in `color_r1e/progress.tsv`.
- Export via the r1d chain (with g11b weld patch) to `models/parts_r1e/`, `fig.py gate --slice` on both, verify_3mf,
  fragile on the groom (must stay 100 % joined, free span 0), pause plans (groom 1 stop -45 / turn -75, bride 2 stops
  -25 / turn -30).
- Renders: `coord_sweep.py` outputs for r1e + before/after crops of each fault + lit turnarounds.

## Rules
- Write only in `color_r1e/` and `models/parts_r1e/`. No commits, no paid calls, `waitfor --ram 3`, kill your children.
- Do not change what is clean: hair, dhoti, saree body, her face skin/bindi/sindoor, the mala beads, his brows.
- No variant zoo; one crop per change.
- Return the full report as your final message (before -> after numbers, PROVEN_METHODS row table, every check,
  render paths, what you could not fix and why).
