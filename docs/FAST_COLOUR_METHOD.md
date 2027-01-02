# Fast colour method (2026-12-22): one evening, two models, both styles

Owner, 2026-12-22: "How was it this quick and good save the method but still there are some uncolored edges". This is the DEFAULT for every new model, Pixar and semi-realistic. It replaces the part map + per-job scripts of `QUICK_PIXAR_RECIPE.md` (kept for its face lessons and hiding places).

| Working time, from file dates | Saint (order 52, semi-real, 7 colours) | Hugging couple (order 53, Pixar, 5 colours) |
|---|---|---|
| Body in one step | 17 s | 19 s |
| Body leftovers + eyes + face -> first pictures | 22 min | 17 min |
| Round 2 (uncoloured edges, both models side by side) | 13 min | 13 min |

**Why it is quick:** no code per model. One solver takes the COLOUR from Tripo's texture and the EDGE from the sculpted fold. What it gets wrong is named with a few points on a close-up. Eyes are drawn as shapes and cut into the mesh. Checks run side by side.
**What was missing in round 1 (his complaint):** step 7. The edges sat in the folds but followed the raw triangles, so a thin light rim showed along hair, beard, brows, beads.

## The steps (run from the repo root; `S=projects/JOB/color_r1`, `PAL="$(cat $S/pal.txt)"`)
Start: `python scripts/quick_start.py JOB` (makes the folder and prints these commands with the job name).

1. **Look first, or nothing starts.** Turn the model in Tripo's viewer (back, sides, above, below), then `scripts/qa/model_look.py MESH OUT.jpg --check projects/JOB/model_check.json --people a,b` + close-ups of every hand; fill in the list. Missing hand / arm / bad back = new Tripo run with FRONT + BACK pictures, never a repair (owner 2026-12-23). `quick_start.py` refuses to start until the list is ok. People who look at each other: intake with `--overrides {"turn_deg": 0}`.
2. **Colours.** Measure the texture's real Lab per part, write `colours.json` (one or more Lab values per colour) and `pal.txt` (`skin=#..,black=#..,white=#..`, order = label number).
3. **Body:** `scripts/auto/tex_cut.py intake/mesh.npz $S/work/a1.npz $S/colours.json`. Look at 8 sides (`$S/look.py MESH OUT.jpg`).
4. **What the texture had wrong** (black ear, brown cuff, shadow on a neck, a button):
   `scripts/qa/spot_fix.py sheet MESH $S/s1 --pal "$PAL" --at name:x,y,z:half:yaw,elev ...` -> read pixels off the rulers -> `picks.json` {"name": {"skin": [[x,y],..], "black": [..]}} ->
   `spot_fix.py apply MESH $S/s1 OUT --pal "$PAL" --keep 0.002 --pin .14-.7`. A whole part = 3-7 points per colour. Look at `after_*.jpg` EVERY time.
5. **Eyes.** Lash comb first: `scripts/auto/lash_membrane.py`. Then `scripts/auto/eye_cut.py MESH SHEET design.json OUT`: lid curves, iris, lash and light dot read off the sheet. Pixar: iris r 0.52 x opening height, one dot on the art's side. Semi-real: iris about 0.45 of the width, no dot.
5a. **No black in a mouth (owner 2 Jan 2027: "how many time I have said no black in mouth"):** right after the teeth `scripts/qa/mouth_black.py MESH --pal "$PAL" --fix OUT`: teeth white, everything else in the mouth skin, also when the approved picture shows a dark open mouth. `colour_pics.py` draws no pictures and `face_lines.py` fails (row MOUTH) while black is left.
5b. **Hidden places (new 2027-01-01):** `scripts/auto/hidden_solve.py MESH OUT --pal "$PAL"` (24 s). Then mark the designed eyes and brows as `protect` (`projects/family_four_bust/color_r1/protect.py`), or `edge_finish.py` widens the irises. Lash = the sculpted ridge named with points in `spot_fix.py`, then `eye_cut.py` with `keep_lash: true`. A pick on the glasses can flood the hair behind: look at yaw 0 / 45 / 120 after it (grey temple, family bust).
6. **Review BEFORE the finish:** `scripts/qa/auto_review.py MESH $S/ar --pal "$PAL" --top 72`; look at every sheet; also `scripts/clay_check.py` in 4 parts (`--views="0,0;45,0"` ...). Real spots -> step 4. (After step 7 the checkers call the wanted overlap "spill": do not run them then.)
7. **Finish the edges (never skip):** `scripts/auto/edge_finish.py MESH OUT --pal "$PAL"` (about 45-60 s): specks go, every border becomes a smooth cut line, the raised dark colour reaches 0.10 mm past the fold. Buttons keep a plain edge (`--leave`).
   **Last look, all angles, zoomed (owner 2026-12-22):** `scripts/qa/zoom_sweep.py MESH $S/zoom --pal "$PAL"` = the whole surface in 17 mm squares from 16 views (17-21 sheets, 2-3 min); look at EVERY sheet, the label gives the place in mm for `spot_fix.py`.
   **Then the list (owner 2026-12-23 "Why this didn't got catched?"):** `scripts/qa/off_fold.py MESH --pal "$PAL"`; every row is repaired or answered in writing. A spot seen in a sheet is never passed as too small.
   **And every face, animals too, against the approved picture:** `scripts/qa/art_face.py` (owner 2026-12-23, dog Muffin); every row is repaired or answered.
   **Then the print file:** `fig.py soles --cut` (its own "already flat" counts anything within 0.6 mm: measure the real contact), `scripts/auto/height_recolour.py` (colours that change by height), export, `scripts/print_chain.sh`.
8. **Compare:** `scripts/qa/before_after.py A B OUT.jpg --shot=yaw,elev:x,y,z:half ...` on brows, beard, hairline, beads, buttons, BOTH eyes (light dots there?).
9. **Pictures:** `scripts/colour_pics.py MESH PREFIX --pal "$PAL" --art approved.png --face "Him:-30,0:x,y,z:half"`. Closed mesh (0 open edges) checked. Send; print file only after his OK.

## Traps met (all fixed in the tools)
| What happened | Now |
|---|---|
| spot_fix with a low `--keep` wiped a whole eyebrow nobody had marked | a painted piece without a pick stays; still look at `after_*.jpg` |
| `--free` let black run round a designed eye | `--free` only works within 0.8 mm of a pick |
| the speck cleaner ate the white light dot of one eye | light dots are kept |
| shifting the edge by a rough distance frayed beads and brows | true distance from the edge line, no splinters |
| clay_smooth on overhanging lash teeth folded them inside out | lash_membrane |
| slow checks | split by view, run side by side |

Not proven yet: neither model is printed, and the owner has not answered on round 2.
