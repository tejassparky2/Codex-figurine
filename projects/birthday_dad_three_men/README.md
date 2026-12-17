# birthday_dad_three_men (Pixar, 3 men: two sons + dad in the centre)
Approved art: approved/three_men_art.png (customer approved; owner "Make this", 2026-12-13).
Base text: "Happy Birthday Dad!" (customer). One piece as Tripo makes it (never split without asking).
Art checklist (2026-12-13): hands - L man R hand on dad's shoulder (fingers shown), L hand in pocket; dad hands clasped
(fingers shown); R man both hands in pockets. No bindi/mole. Hair solid (dad: grey sides, bald top). Clothes plain.
Whole figure in frame. Glasses on the L man (thin rims: fragile-parts check later).
Colours (shelf): Apricot skin, Black (hair, trousers, belts, cardigan, shoes, glasses), Pure White (polos),
Simply Silver grey (R man trousers, dad's hair), brown shoes on the L man (Tan / Rust Copper / Dark Brown: owner picks).
5 colours -> needs a pause plan (brown only at the feet).
Open: height (130/150/180), Tripo sign-in.

## Colour round 1 (2026-12-17), 150 mm (owner: "150mm"), waiting for the owner's OK
Tripo task 6f7ef311-0497-47d8-bc22-5799922eace1 (H3.5 Ultra, 2 M, 70 credits, 220 -> 150). GLB sha1 e27197499df6..., 1,998,438 faces,
watertight, 1 body, 109.0 x 48.0 x 150.0 mm. Soles 34 % on the floor: plane-cut 0.8 mm before export.
Chain (repo root): `partmap.py` (prompts `color_r1/prompts.json`, 348 s) -> `tools/b1_body.py` (colour zones per person) ->
`face_features.py --style pixar` (kept from it: teeth, hairline, sons' rim) -> `tools/f2_design.py f1.npz` (eyes, brows) ->
`tools/f3_apply.py f1 f3` (conforming cut) -> `tools/run_tail.sh` (rim on the nose, brow tails from a 40 deg camera, buckles, edges)
-> `work/final_r1.npz` (4.90 M faces, 0 open edges). Checks by eye: `sheet.py`, `zoom.py`, `rimview.py`.
- Worked: eye opening = sphere fitted to the sculpted eyeball (f2_design); rim = tube round its centre line with depth read off the clay.
- Failed: face_features alone on these faces (catchlight on the wrong side, dad's brows black, rim gap, ragged iris);
  brow tails from the front camera only (forked at 35 deg); rim from the front mask (painted the nose behind it).
- Part map in real use: brown spill 219 mm2 and grey 34 mm2 in the sons' hair, removed by the per-person zones; body edges good.
- Heights at -45 deg: brown 0.1-25.7, white 54.2-113.0 mm -> 1 pause (brown -> white) should work; not planned with pause_plan yet.
- NOT run yet: autocheck, B4 sweep, fragile gate (glasses), pause_plan, soles cut, export, slice.

## Print file + base (2026-12-17, owner "Yes do rest")
Files and numbers: `models/print_ready/PRINT_NOTES.txt`. Scripts in `ready/` (repo root):
`p1_specks.py` (51 small wrong pieces, 1.07 mm2) -> `deepen_frame.py p2o g2 --label 1 --seed -21.9 -17.4 130 --box -38 -12 -22 -10 119 133
--front 0 -1 0 --max-thick 2.5 --clear -0.35 --depth 2.0 --depth-level 5` -> `s1_glasses.py p2 g2 g3` (join painted skin, arms thicker
inward) -> `fig.py soles` -> `d1_light.py s1 d1 2000000` -> `scripts/weld_safe.py d1 w1` -> `r1_ready.sh w1` (export, tilt, supports, blockers, band, slice).
- Worked: deep rims only on the level stretches (hidden at 0 and +-35 deg), upright stretches 2.0 mm. Weakest free section 0.9 -> 2.05 mm2.
- Worked: 4.97 -> 2.00 M faces away from colour edges: shape moved <= 0.06 mm, area per colour within 0.04 %.
- Failed: all rims 3.2 mm deep (goggles at 35 deg); right arm 1.35 mm (1.65 mm2, gate FAIL) and 2.4 mm (black block through the lens).
- Failed: `compact_paint.py` removes nothing on this mesh (no coplanar stars). Collapse alone left 6 doubled edges in the 3MF: `weld_safe.py` fixed them.
- autocheck: 376 findings, the big ones looked at and false (grey/black trousers overlap, brows, glasses, belts).
- Necks: smallest cut 173 mm2 (right man), so only the solid band was added.

## Right man's trousers: dark grey in the art, Simply Silver in our file (owner 2026-12-17: "But 3rd one has different pant right")
No dark grey on the shelf list. Measured on `ready/parts/threemen.npz` at -45 deg: trousers 4.4-68.7 mm, dad's grey hair 84.2-116.1 mm.
So a dark grey spool still prints as ONE piece: T3 Dark Grey -> Simply Silver with one more pause near 76 mm (any height 69.0-83.9);
the two belt buckles (17 mm2) then print dark grey. Waiting for the owner: dark grey spool, or keep silver. READY file unchanged.

## READY v2: strong glasses + clean edges (2026-12-17, owner: "it should be strong and should not snap", then "Please always check for uncolored edges and color leak")
The first READY file is withdrawn. Run: `ready/s2_rims.py` + `ready/d2_jitter.py` (geometry `g5.npz`) -> `bash ready/r2_chain.sh` (paint `c1_trace.py` -> soles ->
lighten -> weld -> READY v2). Numbers: `models/print_ready/PRINT_NOTES.txt`. Section tools: `ready/tools/rims.py, leftarm.py, sec.py`; before/after `ready/tools/ab.py`.
- Found on the LEAK SHEETS of the finished print mesh, after two rounds of "clean" by eye: a hook under the hair tip (my own el 50 outline ran on to the
  forehead), dad's brow tail bare from above, the right man's brow tail and underside, skin on the inner edge of the glasses arm. All fixed.
- Trap 1: the soles cut lowers the print mesh 0.8 mm, so outlines traced on `w5.npz` must go up 0.8 x cos(elevation) on `c1` input.
- Trap 2: an outline seen from above or past an edge also paints what lies 0.6 mm behind it: use `only=1` (added glasses faces only) or a trim, and look from the front again.
- Trap 3: `ready/parts/threemen.npz` is overwritten by every export: take the "before" picture from `p2.npz`.
- wrong_colour on an earlier paint: 29 findings, the main ones looked at = eye whites, teeth, belt loops, buckle, collar, glasses. Not re-run on the final paint.

## 2026-12-18: bare-edge check (owner: "also do the same check you did on family of 4 to family of 3")
Input `ready/w5.npz` (the mesh of READY-v2). `edge/be3.sh` runs `scripts/qa/bare_edge.py` per head and on the body, eyes declared (`edge/dec.json`).
Real bare edges: left man's brow top edge 7 mm x 0.33 from above; dad's brow end; skin strips inside the collars of both sons (up to 7 x 0.6 mm); white strips on dad's jacket edges and cuff (up to 6.8 x 0.5 mm); skin along pocket edges.
Repairs, paint only: e1 (left), e2 (dad), e3 (right), e4 (pockets), e5 (white -> black jacket, 26.9 mm2). `edge/e5.npz`: 0 open, 0 non-manifold, volume unchanged. Pictures: `edge/before_now.py`.
Left alone: lid/lash hits (designed) and the skin join between the left man's brow and glasses rim.
WAITING for the owner's OK -> then `ready/r1_ready.sh edge/e5.npz` as READY-v3 + fragile gate + readback. Do not print v2.

### 2026-12-17 23:56: approved ("Yes make three men print file"), READY-v3 sent
`ready/r3_chain.sh` (e5 -> weld w6 -> r1_ready), then `ready/move_pause.py` moved the pause from layer 250 to 334 (brown ends at 25.7 mm, white starts at 54.2), so a midnight start needs no hand until about 7 AM.
verify_3mf, check_ready, fragile gate (5 + 21 thin features, 0 failing), readback (0 wrong), leak sheet looked at: all PASS.
