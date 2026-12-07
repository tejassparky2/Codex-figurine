# couple_green_saree round r1d: groom face + glasses, bride bangles, groom mala (Opus, high effort)

Coordinator review of r1c, 2026-12-08 ~04:40. The owner is asleep and expects a leak-free model with clean edges in the
morning. His words: "Not only leak detector it may be not perfect you see pixel by pixel every edges all 3 dimensions
keep improving please".

## Start from
- `color_r1c/work/final/groom.npz` and `color_r1c/work/final/bride.npz`: turned parts (the gate frame).
  - Groom: 1 undeclared autocheck leak, at his left lid.
  - Bride: 0 undeclared leaks.
  - Proposed declarations: `color_r1c/declared_proposed.json`. NOT installed yet; I review them at the end.
- The r1c tools are in `color_r1c/` (`c2`-`c14`). r1b's face and glasses tools are in `color_r1/` (`s4b_groom_face.py`,
  `glasses/fuse_r1b.py`, `face/*`). Re-use them.
- Read `docs/PROVEN_METHODS.md` and apply every row. Also read `color_r1/LESSONS.md` (Top 15) and `color_r1c/leaks_table.md`.

## What is wrong (from my renders: `color_r1c/renders/r1c_face_groom.png`, `r1c_hands_bride.png`, `r1c_turn_*.png`)
1. **Groom glasses rims.** The INNER and outer edges of the black frame are ragged: notches and teeth in front of the
   eyes at yaw 0 and ±35.
   - Make the frame ONE object by geometry: the depth-proud sculpted frame plus the r1b fuse fill.
   - Every frame edge must sit on the frame's own silhouette crease, so the black ends exactly where the frame
     geometry ends. Conforming cut, then csmooth only where there is no crease.
   - Family 70th grandpa printed with clean glasses: see `projects/family_70th_birthday/color_r14` and
     `color/glasses_fuse/`.
2. **Groom glasses fuse fill seen from the side.**
   - From yaw ±60 and ±90 the r1b fill shows as big stepped black lumps: marching-cubes steps in the grey render.
   - Smooth the added fill geometry (Taubin or Laplacian, fill vertices only, keeping the frame and face vertices
     fixed). Trim it to stay behind the rim's own outline where possible, as in deepen_frame's rule: only inside the
     rim's front outline.
   - Strength must stay at or above r1b: re-run the fragile gate, weakest section at least what r1b had, sliced with
     supports at -45 / turn -75.
3. **Groom eyes.** The eye whites are broken into pieces, with white wedges outside the opening and a small iris on
   one side.
   - Redo both eyes per RULES 4.10 in his face frame, with the glasses hidden from the face camera: one mirrored
     almond per eye on the sculpted opening, the iris clipped by the lids at the same size and gaze, a thin upper lash.
   - The lash must meet the rim or the lid cleanly. This also removes the 0.60 mm² lid strip (option a).
4. **Groom brows.** They are irregular blobs: draw designed smooth pads on the sculpted brow ridge, symmetric, and
   visible above the rims as in the art (`approved/couple_green_saree_v2.png`).
5. **Bride bangles.** The stripes wobble and ignore the sculpted rings (`r1c_hands_bride.png`).
   - Fit the wrist axis.
   - Find each sculpted bangle ring by its ridge (groove-to-groove, along the axis).
   - Colour whole rings: green and gold stacks as in the art (look at the art for the order), with each colour
     boundary in a groove between rings.
   - Inside surfaces and hidden faces take their ring's colour. No skin between rings unless the sculpt shows a gap
     to the wrist.
   - F1 small_parts `sp_bangle` and the r6/r8 couple scripts did wrist-axis fits.
6. **Groom mala.**
   - One bead is half green beside the stole (z ~158): `color_r1c/edges/groom_G14_mala_bead.png`.
   - Trace the mala beads by relief (height above the fitted chest/stole surface, `r6/s_b56.py`, F1 `sp_necklace`).
   - Every bead is fully gold. The stole/kurta between the beads keeps its own colour.
7. **Groom stole inner border.** Check the art: the stole has a gold border on BOTH long edges.
   - If the sculpt has a border ridge on the inner edge (chest down to the hem), trace it.
   - If it has none, draw a designed constant-width gold band (same width as the outer border).
   - Show it next to the art.

## Then
- Run all the automatic detectors: autocheck, hair_edge (on the groom give the head frame explicitly: the gate's
  auto-finder returns 0 heads on him), object_score, wiggle per object. Plus the full edge sweep: 41 views at
  40 px/mm, elevation 0 and ±35, top and bottom.
- Fix what they show, crop-local, until a sweep is clean and both parts have 0 undeclared leaks.
- Export, `fig.py gate --slice` on both parts (with r1c's declarations as `--autocheck-declared`), `verify_3mf`,
  fragile on the groom, the pause plans (groom 1 stop, bride 2 stops), and `progress.tsv`.
- Renders:
  - turnaround per person, LIT (not flat), in filament colours, next to the art;
  - groom face at yaw 0 / ±35 / ±60 / ±90, above and below, before vs after;
  - bride hands before vs after;
  - the mala bead, the stole border.

## Rules
- Write only in `color_r1d/` and `models/parts_r1d/`.
- No commits, no paid calls. `waitfor --ram 3`. Kill your own leftover children.
- Do not change what is already good: her face, the nath, the bindi, the sindoor, her back, his hair.
- Work efficiently: no variant zoo; a crop render to judge each change.
- You cannot write REPORT.md: return the full report as your final message. Include:
  - before -> after numbers;
  - the PROVEN_METHODS row table;
  - every check with its result;
  - render paths;
  - anything you could not fix, and why.
