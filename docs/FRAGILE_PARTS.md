# Fragile parts: glasses and anything thin that breaks at support removal or in shipping

Written 2026-12-02 by Opus and Fable after three broken or failed glasses prints. Read this before delivering any
figurine with glasses, fingers, staffs, strands or other thin features, and before making a separate small part.
Day-by-day detail: `SESSION_LOG.md` (search "glasses"). Owner rules in memory: `docs/claude_memory/glasses-must-be-fused.md`.

## Rules (read this first)
1. **Never answer "is it strong enough?" by comparing with an earlier print.** Measure, reinforce, measure again.
   The 2026-12-01 check said v11 was "OK, same as the r3 print that survived". v11 broke (26 h print).
2. **Supports are what break thin features, so check where the real supports touch.** Slice with supports, map
   every support-interface move back onto the model, and test whether the material there is joined to the body.
   Predicting supports from downward faces is not enough.
3. **Print orientation matters more than the design.** r3 survived because it was printed tilted face-up, where the
   supports miss the glasses. Its rims were free rings (12-17 % joined). Upright prints put supports on the glasses.
4. **Join thin frames to the body, hidden behind them, in the frame's colour.** Do not add skin- or hair-coloured
   fins underneath: they show as curtains and dots.
5. **Nothing may touch inside a ring.** No support inside a lens opening; block supports there and let the lens top
   print as a short bridge (at most 12 mm), anchored at both ends.
6. **Measure strength as true cross-sections along the centre line** (`rim_sections.py`, `frame_measure.py`).
   A face-on projection invents "0.1 mm necks" at block edges, and `strength_check.py` thickness flags every rounded
   edge on a small part.
7. **Check every change in renders**: level front (must match the art), 15-35 deg from below, 20 deg from above, both
   3/4 views. Numbers looked fine every time a join showed as a blob or a bar across an eye.
8. **An empty slicer warning does not prove a small standing part prints.** The v4 replacement glasses passed the
   Bambu CLI check (no warning, 0 G-code islands) and printed as spaghetti on the A1 (a bed-slinger): they stood on
   thin pins that got knocked over. Run `gcode_columns.py` (0 thin columns) and support with walls, not pins.
   v5 then passed that too and still failed: its front stood on edge. **Lay small parts flat**, and run
   `gcode_overhang.py` as well (see "Separate small parts" below).
9. In manifold3d booleans, build the mesh with an explicit `face_id`. `as_original()` scrambles the colours.
10. Owner's look rules for glasses: slim from the front (rims about 1.2-1.3 mm face-on, never "very wide in front"),
    frame colour only, no hand-painting, the front never printed face-down on the textured plate.

## What we tried: worked and failed
| when | what | result |
|---|---|---|
| 2026-12-01 | `strength_check.py` on family #00025 v11: thickness only, compared with r3 | said OK. **FAILED**: v11 broke at mom's glasses during support removal (26 h print). Its frames were ~0.8 mm deep rings standing off the face. |
| 12-02 | `fuse_glasses.py`: fill the gap behind rims and arms down to the skin, frame colour, manifold union | worked as a first repair; joining to whatever is behind glued lashes and eyelids into blobs. Join to skin (or same-colour brows) only. |
| 12-02 | Separate replacement pairs v1/v2 (glued on): slim traced rims, nose pads over the old marks, arms over the hair to the ear | built and checked; not printed. Lumpy pads fixed by smoothing the signed distance. |
| 12-02 | v3 one-piece pair, printed standing up with supports | **FAILED** in print: "no depth or strong". 2.0 mm deep, 26-30 mm² face contact, 0.95 mm at the lower inner corner by the nose. |
| 12-02 | v4 (`build4.py`): at least 3.2 mm deep, back follows the face (61-64 mm² glue), weakest section 2.72-2.89 mm², arms 2.2 x 2.75 mm, built-in snap-off posts, supports off, Bambu CLI no warning | **FAILED** in print: spaghetti on the A1. Fable's diagnosis on the G-code: the pairs stood on 16 pins (0.34-1.2 mm², 0.5-0.8 mm wide, 3.2-6 mm tall); up to 22 separate islands per layer until 7 mm; travel 700 mm/s at 10,000 mm/s². A knocked pin left the arm printing in air. The first layer stayed on the plate. |
| 12-02 | v5 (`new_frames/export5.py`): same pair, one solid wall under each arm and hinge block (62-78 mm² base on a 178-217 mm² foot, 0.16 mm gap + small fused teeth), front facing the bed front (seam on the glue side), slow travel (150 mm/s, 3000 mm/s²), brim 6 mm joined to the part | Bambu CLI no warning; **0 thin columns** in the G-code (v4: 10); first layer 809 mm² per set (v4: 109). **FAILED** in print (12-03): arms and walls printed, the standing front became a tangle. |
| 12-03 | v6 (`new_frames/export6.py`): same pair cut into front + two arms. Front lying face up, its two hinge-block cut faces on the plate, the back on slicer supports; arms standing on their straight bottom edge; arm glued flat to the hinge block | `gcode_overhang.py` PASS (v4 and v5 FAIL), 0 thin columns, Bambu CLI no warning, 5.84 mm tall, first layer 2043 mm² per set. Not printed yet. |
| 12-02 | 70th `fuse70.py`: rims >= 1.25 mm face-on and >= 1.6 mm deep, joined to skin within 1.8 mm, 0.5 mm back from the lens, not on the outer quarter; arms >= 1.5 mm | gate PASS; front unchanged. But supports still landed on free rim: grandpa 43 % of touches on joined frame. |
| 12-02 | Self-supporting fins under the frame (45-70 deg, coloured as skin/hair, from a layer simulation) | **REJECTED**: skin curtains under the lenses, skin dots on the rims. Code kept in `color/glasses_fuse/rejected/`. |
| 12-02 | `GMAX_ARM=5 GMAX_UP=4 GMAX_LOW=4 fuse70.py`: arms joined to the head, upper rims to the brow line, lower rims to the cheeks, none at the outer ends | grandpa 61 %, grandma 72 %, boy 100 % of touches on joined frame; arms and lower rims ~100 %. Still free: the lens tops. Black "wings" at the outer ends: removed with `~outer`. |
| 12-02 | Wide arm joins on the boy | **bug**: a blue bar across each eye. Fix: clip any arm join that projects into the lens opening. |
| 12-02 | Fable: flat "lintel" under each upper rim + support blockers (`paint_supports`) on the lens tops | grandpa: 99 % of touches on joined frame, 0 inside the lenses, lens tops print as bridges up to 11.3 mm anchored at both ends. Front unchanged; darker lens tops from below. Not printed yet. |
| 12-02 | Blockers alone, without the lintel | **FAILED** in G-code: 73 mm of overhang wall in the air, 19 loose ends. |
| 12-03 | `deepen_frame.py`: rims 1.6 -> 2.6 mm deep, only straight behind their own front outline | grandma weakest rim 1.7 -> 2.6 mm², boy 2.0 -> 3.6 mm²; level front unchanged, brow gap kept. Gates PASS. Not printed. Gate needed the sheet-skeleton fix first. |

## Numbers to remember
| model | rim width x depth | section | joined | longest free span | outcome |
|---|---|---|---|---|---|
| r3 (printed tilted) | 1.20 x 1.65 mm | 1.9-2.0 mm² | 12-17 % | 68-77 mm | survived |
| v11 (printed tilted) | same sections as r3 at the same cuts | same | - | - | broke at support removal |
| v3 separate pair | 2.0 mm deep | weakest at 0.95 mm wide | 26-30 mm² glue | - | broke |
| 70th grandpa, joined | >= 1.17 x 2.2 mm | 2.4 mm² | 73 % | 12.5 mm (outer ends) | not printed |

## How to, on a new job
1. **Find the fragile features: the gate (ready, 2026-12-03).**
   ```
   python scripts/fragile_gate.py part.3mf -o out/ --slice --tilt-x 0 --frame-labels 1 [--box x0 x1 y0 y1 z0 z1]
   python scripts/fig.py gate JOB.yaml parts/*.3mf --fragile --slice      # same, for every part
   ```
   - Exit 0 PASS, 1 FAIL; writes `fragile.json` and `fragile.png` with the failing features circled.
   - It finds thin features in ANY colour (voxels, 0.2 mm). The body is everything at least 3.5 mm thick; a feature is
     anything standing more than 1 mm clear of it. A point is joined when its path through material back to the body
     is at most 6 mm.
   - With `--slice` it slices with Orca tree supports and maps every real support touch onto the part.
   - For a big group model, pass `--box` around the person, or the voxels get coarser.
   - The ruler follows the path through material, not the face-on view the thresholds were measured with. Bridges read
     up to 25 % short and sections within about 15 %.
   - `scripts/strength_check.py` (thickness only) is replaced by this gate.
2. **Fix glasses printed as part of the figurine**, in this order:
   - widen and deepen the rims (>= 1.25 mm face-on, >= 1.6 mm deep) and arms (>= 1.5 mm);
   - join, hidden and in frame colour: arms to the head, upper rims to the brow line, lower rims to the cheeks, never
     at the outer ends; clip anything that shows through a lens;
   - lintel under each upper rim, plus support blockers on the lens tops.
   - **`scripts/fragile_fix.py` does this automatically, but it is EXPERIMENTAL** (2026-12-03): on grandpa and grandma
     the upper join and lintel merge into the eyebrows, so a black block shows between brow and rim **from the level
     front**. That changes the approved face. Never ship its output without the owner's OK on renders. Start it from
     the un-fused part:
     `python scripts/fragile_fix.py prefuse_part.npz -o out/ --frame-labels 1 --front x y z --src-3mf part.3mf --slice`
     (writes `_fixed.npz/.3mf`, `before/`, `after/`, `fix.json`; never in place).
   - Non-frame thin features (fingers, staffs, strips): the fix lists four options and changes nothing.

### Trial on the family 70th (2026-12-03, `projects/family_70th_birthday/color/fragile_trial/`)
| part | un-fused | current print part (with supports) | after `fragile_fix` (with supports) |
|---|---|---|---|
| Grandpa | FAIL: joined 46 %, span 33.9 mm | FAIL: span 18.2 mm, 200 touches trapped in the lenses | FAIL, narrowly: joined 86-96 %, span 13.8 mm (right hinge end), 0 trapped, 92 % / 88 % of touches on joined frame |
| Grandma | FAIL: 63 %, span 16.6 mm, section 1.63 mm² | FAIL: 128 trapped | glasses PASS (93-99 %, 0 trapped); part FAILS on an unidentified thin strip (label 7 near x -7, y -1, z 50) |
| Boy | FAIL | FAIL: 19 trapped | PASS: 58 touches, all on joined frame |
| Girl (no glasses) | - | PASS: 7 thin features | - |

- The current print parts FAIL the gate: the joins from 12-02 are not enough on their own; the lens tops are the gap.
- `GMAX_UP=0` + lintel (to lose the black slabs seen from 20 deg above): front is cleaner, slabs smaller but not gone,
  gate worse (span 16.1 mm, 4 trapped, 93 % / 91 %). The slabs cannot go for free.
- **Shipped as the print parts (owner chose option 3, the automatic fix as it is, 2026-12-03)**, after the full chain:
  `fix_parts_topology.py` -> `export_parts.py` (pause plan) -> `color/tools_ac/paint_blockers.py` (re-paints the
  fix's blocker mask into the exported 3MF by centroid match: 315,696 / 266,312 / 135,695 triangles, max match
  0.003 mm; the export writes a fresh 3MF WITHOUT blockers, so this step is needed) -> `print_gate.py --slice` PASS
  (1.07 / 1.40 / 1.47 % wrong tool) -> `verify_3mf` (watertight, 1 body) -> fragile gate on the exported 3MF:
  grandpa FAIL narrowly (0 trapped, 23 of 340 touches free, span 13.8 mm), grandma glasses PASS (one flag on a gold
  cuff lip at a glue joint, not glasses), boy PASS. Only skin and frame colour changed (<= 28 mm²). Assembly still
  slides in. Supports in the gate slice: tree (auto), build plate only; the slicer honours the painted blockers.
- **Brow-gap alternative (`fragile_fix.py --front-hidden`, Fable, 2026-12-03; NOT shipped, for the owner to compare
  with fix 3).** Same inputs and options as fix 3 plus the flag. Joins and lintel are kept only where the straight,
  level front view cannot see them as new: inside the frame's own front silhouette, or behind what is seen there
  (skin, eye, brow). The rim's own widening to 1.25 mm is kept. Cut away: grandpa 43.9 mm3 of joins and 20.1 mm3 of
  lintel (of 171 and 104), grandma 32.2 and 10.0 mm3 (of 84 and 61).
  - Front: the skin gap between brow and upper rim is back on both. New black against the approved front render:
    0.2 / 0.7 mm2 (fix 3: 4.3 / 3.9 mm2).
  - Gate with supports, grandpa: FAIL as fix 3 does, joined 87 % (fix 3: 86 %), free span **18.0 mm** (13.8), 21 of
    358 touches free (23 of 340), 92 % on joined frame (92 / 88 %), 0 trapped, bridge 8.2 mm (8.3).
  - Grandma: glasses PASS, joined 89-92 % (93-99 %), free span **9.3 mm** (2.5), 0 free of 205, 0 trapped, bridge
    5.4 mm (4.5). The same gold cuff strip still fails the part.
  - Cost: the upper rims are held less (longer free spans; the lintel is thinner and no longer reaches the brow).
    From 20 deg above the black is still there, now as a second band under the brow with a skin slit between; from
    3/4 a thin black line shows between brow and rim. The lashes read thinner and the eye tops flatter than approved.
  - Files: `fragile_trial/{grandpa,grandma}_browgap/` (`_fixed.npz`, `_fixed.3mf` with blockers, `fix.json`),
    sheets `fragile_trial/{grandpa,grandma}_browgap_sheet.jpg` (approved | fix 3 | brow gap). Not run through the
    chain (topology repair, export_parts, print_gate, verify_3mf); not printed.
- Still not done: a real print of the lintel bridge.

### Measured at the owner's REAL print settings (2026-12-03 evening, owner: "make glasses for all strongest ... survive support remove and shipping")
- **The owner's settings differ from the gate's.** Grandpa's saved Orca project: tree (auto) supports **anywhere**
  (`support_on_build_plate_only = 0`), 0.16 mm layers, threshold 30 deg, and a rotation of **-43.6 deg about X plus
  11.0 deg about Y** at scale 1.0084 (not a pure X tilt). The gate slices "build plate only" by default; match the owner
  with `--slice-set process.support_on_build_plate_only=0 --slice-set process.layer_height=0.16` (new option).
- **Best evidence is the owner's own G-code:** put it in a folder as `plate_1.gcode` with their saved project as
  `sliced.3mf` (its item transform maps the G-code back) and run
  `fragile_gate.py clean_export.3mf -o out --gcode-dir folder --frame-labels 1`. Check: at the owner's rotation
  grandpa's light blue ends at 81.64 mm, exactly where the G-code's head 3 stops printing model.
- Results:
  | part | how printed | support touches on glasses | gate |
  |---|---|---|---|
  | Grandpa (fix 3, being printed) | owner's G-code, ~44 deg + 11 deg | **0**; all 2,046 thin-feature touches on ears and hands (joined) | FAIL only on free span 13.8 mm at the right hinge end (no touches there) |
  | Boy (fix 3) | -45 deg, owner settings | **0** (no touch on any thin feature) | PASS |
  | Grandma r17 straight | upright, owner settings | 95 on the left rim, **6 free**, all in one spot under the left arm at the hinge | FAIL (93 % < 95 %) |
- Grandma's 6 free touches: the left arm is free for ~3 mm, from the hinge (part y -13) to where it rests on the
  temple (y -10); section 12 mm² there. Fix: `color/tools_ac/blocker_box.py` paints blockers on the down-facing faces
  under that stretch (a 3.5 mm bridge anchored at both ends). Re-sliced with the owner's settings: 48 touches on that
  rim, **0 free, 0 trapped, 100 % on joined frame**, longest bridge 7.3 mm: glasses PASS (file re-exported straight with
  2 stops, `color/grandma_r17/chain_r17_3p.sh`). Not printed yet.
- The gate now writes where the bad touches are: `fragile.json` -> `slice.bad_touch_xyz` (plate mm + feature id).
- The Orca CLI refuses an owner-saved project as input (`raft_first_layer_expansion: -1 not in range`, exit -18):
  gate a clean export instead, or use `--gcode-dir` with their G-code.
- The owner saved that project OVER our `models/parts/Family70-Grandpa-U1.3mf` (13:05). The clean export is in
  `reference_models/family_70th_birthday/print/`. Never write to an owner-saved file; re-export under a new name.

### Deeper rims, hidden from the front (2026-12-03 night, owner: "i want glasses to be strongest so it survives support remove and shipping")
- **Method: `color/tools_ac/deepen_frame.py`.** Rays straight back along the level front view; where the first hit is
  the frame, the frame is thinner than 3 mm along the ray (a free rim, not a join or an arm) and there is air behind,
  the rim is extended backward to 2.6 mm total, keeping 0.3 mm off whatever is behind (skin, lashes, brows). Only
  inside the rim's own front outline (eroded 0.1 mm), so the level front view cannot change and the brow gap stays.
  Voxel fill, marching cubes, manifold union with face ids; new faces take the frame label. Then the usual chain.
- **Why depth and not width:** the owner wants slim rims from the front (rule 10). A rim's in-plane bending strength
  grows with its depth, its out-of-plane strength with depth squared; section^1.5 is the gate's middle estimate.
- Results (static gate, sheet fix below; slices with the owner's settings: tree supports anywhere, 0.16 mm):
  | part | rim depth | weakest rim section | longest free stretch | joined | support touches at the print angle |
  |---|---|---|---|---|---|
  | Grandma r17 (straight) | 1.59 mm | 1.76 / 1.68 mm² | 5.5 / 10.0 mm | 88 / 81 % | 48, 0 free (with the hinge blocker) |
  | Grandma deeper | 2.60 mm | **2.70 / 2.58 mm²** (+54 %, ~1.9x bending) | **1.2 / 6.0 mm** | 97 / 89 % | 48, **0 free, 0 trapped**, bridge 7.3 mm (same as r17) |
  | Boy fix 3 (45 deg) | 1.57 mm | 1.95 / 1.98 mm² | 0 (100 % joined) | 100 % | 0 |
  | Boy deeper | 2.60 mm | **3.6 / 3.68 mm²** (rest of the rim reads as joined to the face) | 0 | 100 % | 0 |
- Looks: level front unchanged on both; from below and at 3/4 the rims read deeper (grandma's lower rims, the boy's
  inner rim walls). The boy's head is turned ~14 deg, so his face-axis view shows a sliver more inner rim.
- Same pause plans as the sent files (grandma 3 swaps in 2 stops, boy 1). Written as `-strong` files beside them;
  owner OK on renders before they replace anything. Not printed.
- **Gate fix needed for this:** a rim deeper than it is wide skeletonises to a narrow SHEET (or a spur comb on the
  voxel-fill steps), and summing neighbour pairs counted that area as length: grandma's deepened rims read centre line
  68 -> 544 mm, free span 5 -> 76 mm, joined 92 -> 86 % although material was only added and the reach (furthest
  point from the head) did not change. `fragile_gate._curve_skeleton` now pulls sheet-like stretches onto their centre
  curve before measuring (a line skeleton is left alone). Side effect on old numbers: r17 #7 reads 52.9 mm / free span
  10.0 mm (was 88.1 / 9.3). Selftest case "deep stepped blade": summed 48.5 mm / span 37.5, fixed 32 / 19.8 (true 24 / 18).
3. **Then the usual chain**: topology repair, export, `print_gate.py --slice`, `verify_3mf.py`, pause plan, and the
   fragile gate again with supports.
4. **Pass thresholds** (Fable, from the measurements above):
   - centre line joined >= 70 %;
   - free span <= 13 mm, and only at the outer ends where the arm holds;
   - free-stretch section >= 1.9 mm² median;
   - 0 support touches inside a ring;
   - >= 95 % of frame touches on joined material;
   - lens-top bridges <= 12 mm, anchored at both ends.
5. **Separate replacement parts** (glued on later): depth behind the rim plus a large face contact, weakest section >=
   2.7 mm², arms on a wide glue block. Printability on a bed-slinger (Bambu A1) is NOT proven by the slicer's
   warning or by "nothing starts in mid-air". Run `new_frames/gcode_columns.py plate_1.gcode` on the real G-code:
   it follows every island upward and fails any column under 2 mm² that stands more than 2 mm tall (a pin).
   Support small parts with solid walls on a wide foot, not pins; slow the travel; keep the brim joined to the part;
   never let the slicer auto-arrange or auto-orient (it moved the seam and made new mid-air slivers).
   That was not enough for v5: also run `new_frames/gcode_overhang.py plate_1.gcode`, and lay the pieces flat.
6. **Before sending:** renders from the front, below, above and 3/4; state the checks actually run and that nothing
   has been printed yet if so. For anything new, propose a short test print of the head only (about 2 h).

## Separate small parts: the v5 failure and the overhang check (2026-12-03)
- **What failed.** v5 printed the one-piece pair standing, front as a side wall. Arms and walls printed; both
  fronts became a tangle (photo: `projects/family_portrait_compare/output_r2/new_glasses_v5/print_photo/`).
- **Cause, measured on the v5 G-code:**
  - a ring standing on edge grows sideways almost flat just above its contact: the second layer reached 1.0-1.7 mm
    past the first with nothing under it, then 77-82 deg from vertical for 5-11 layers (6 places per set);
  - the same where the rings close at the top (7 places, 1.1-1.4 mm in the air);
  - the ring sides stood 4.8-7.3 mm tall on dots of 4.6-11.3 mm², height over contact width up to 5.2;
  - 257 mm² of unsupported overhang summed over height. The brim held the dots, not the lever above them.
- **The check: `new_frames/gcode_overhang.py plate_1.gcode`** (exit 1 = FAIL; `--help`, `--json`, `--png`).
  Per layer it finds model extrusion more than 0.5 line widths past everything in the layer below (slicer support
  counts, also under its gap), joins the patches over height, and follows every stack up from the plate. It fails:
  more than 1.0 mm in the air in one layer; steeper than 55 deg from vertical for more than 1.5 mm sideways; a
  bridge over 10 mm; a stack over 3 mm tall on less than 25 mm² or taller than 2.5 x its contact width; an island
  starting in mid-air.
  - v4 FAIL (40 problems), v5 FAIL (28), v6 PASS (0.8 mm² overhang, worst layer 0.39 mm, most slender 2.0).
  - Limit: slicer support counts as solid, so a thin wall standing in support can pass. One-piece candidates on
    slicer supports still failed it (standing: 4.8 mm tall on 6.7 mm²; upside down: 3.7 mm on 2.7 mm²).
- **The v6 choice: cut the part so every piece lies low and flat.** A one-piece pair cannot: the arms are at right
  angles to the front. Front face up (the front is the top surface, the glued back is on supports, the rim loops
  are closed rings inside each layer), arms on their straight bottom edge, flat butt joint at the hinge block.
- **Rules from this:**
  - no ring, arch or hook standing on edge without support under its first millimetres and its closing top;
  - nothing over 3 mm tall on less than 25 mm² of its own plate contact;
  - put the cut faces of a split part on the plate: they give flat feet and clean joint faces;
  - with slicer supports, set `independent_support_layer_height=0` for the G-code checks, and
    `support_expansion=0.8` so no support sliver becomes a thin column (v6: 1 thin column without it, 0 with it);
  - the old checks stay: Bambu CLI `warning_message` empty, `gcode_columns.py` 0, `verify_3mf.py`.
- Three versions passed every check of their day and failed on the printer. Say "not printed" until it is.

## Tools
- `color/tools_ac/support_contacts.py <name> <slice_dir> <zmin>`: real support-interface moves mapped onto the part.
- `color/tools_ac/support_joined.py <name> <slice_dir> <label> <zmin>`: joined or free at each touch.
- `color/glasses_fuse/fuse70.py` (env `GMAX_ARM`, `GMAX_UP`, `GMAX_LOW`): widen and join.
- `color/glasses_fuse/layersim70.py`: layer simulation (overhangs, islands).
- `color/glasses_fuse/fable/`: `frame_measure.py`, `lintel70.py`, `blockers3mf.py`, `contacts2.py`, `gcode_air.py`,
  `cmp_views.py`, and `FABLE_REPORT.md`.
- `projects/family_portrait_compare/new_frames/`: separate pairs (`build4.py`, `export4.py`, `export5.py` (walls, not
  pins), `rim_sections.py`, `floating.py`, `gcode_islands.py`, `gcode_columns.py` (standing-column check), `gmap.py`,
  `gcode_overhang.py` (overhang and standing check), `export6.py` + `slice6.sh` (v6: flat pieces, the exact slicer
  settings), `compare_v6.py` (one-piece candidates), `preview_v6.py`).
- (all paths under `projects/family_70th_birthday/` unless they say otherwise)

## 2026-12-03: family #00025 glasses v7 PRINTED and survived support removal (owner)
One piece, tilt 60 face up, tree supports, blockers on the front and lens walls, enforcers on the hidden back kept
>= 3 mm from the lens openings (`new_frames/export7.py --enf-margin 3`), rims 3.76 / 3.97 mm2, Bambu A1 at 0.16 mm
layers with top Z distance 0.20 mm. Owner: "removed all support carefully it's intact". First separate pair to
survive (v3 and v4 broke / printed as spaghetti). Gluing to the figure not yet reported.

## Necks of big-head (chibi / anime) figures (2026-12-12, elf neck snapped while the owner removed supports)
- The fragile gate hunts THIN features (sections < 12 mm2); it cannot see a heavy head on a narrow neck. Measure the
  bare neck between collar and chin on every chibi figure: `projects/anime_elf_staff/work/tools/a22_neck.py fig.npz Z0 Z1 0.5`
  (horizontal sections, area + inscribed width per region).
- Elf at 137 mm: neck 58.5 mm2 (8.3 x 8.8 mm) with 3 walls + 10 % gyroid and supports at Z 0.16 = snapped. Fixed print:
  neck 79.6 mm2 (`a22_neck_column.py`: smooth skin column, ring radii capped inside the collar and domed inside the
  head, front 0.1 % pixels) + `a22_solid_band.py` (Orca height range: 100 % infill + 6 walls over the neck's plate-Z
  band) + set_support.py easy-removal supports (Z 0.2, interface 2 x 0.3, organic).
- FAILED: normal-offset growth of the neck (crumpled surface, +19 % only); hidden-side growth of hair tips at TARGET 7
  (crinkled rim visible from the front) - hair tips left at 3.3 / 4.5 mm2.
- Default from now on for every big-head figure: solid neck band + easy-removal supports, and tell the owner to cut
  supports under the head with flush cutters while holding the head.

## Hidden strengthening of free sheets (feather, crests) - Krishna READY-2, 2026-12-15
Owner: "make feather strong everything should be strong in all models and look same from front" (standing rule: every
fragile feature is strengthened, the change HIDDEN at yaw 0 and +-35).
- Method (`projects/krishna_flute_seated/ready2/s1_strong.py`, deepen_frame idea for a sheet): rays straight back from the
  front (0.1 mm). Feather mask = the largest green region from the front with its holes filled (ring + eye). Material
  is added only BEHIND the feather and only where the pixel lies at least 0.7 x (depth of the added material from the
  feather FRONT) + 0.25 mm inside the outline (tan 35 = 0.70, so it stays behind the feather at +-35):
  web = feather back -> hair/crown behind (+0.4 mm sink) when that surface is within 8 mm of the feather front;
  deepen = feather extended backward to 3.6 mm total (the gate's body is >= 3.5 mm thick), 0.3 mm clear of anything
  behind. Voxels, marching cubes, manifold3d union (fragile_fix._union); new faces take the nearest original label.
- Krishna feather (1.84 mm median thickness, 298 mm2 outline): web 34 mm2 + deepen 92 mm2, +210 mm3. Lit renders
  r1h vs READY-2 at yaw 0 / +35 / -35: **0 pixels differ**; only the back view shows it. Static gate (feather box):
  joined 33 % -> 100 %, free span 24.9 -> 0 mm, thin-feature volume 535 -> 220 mm3 (the core reads as body).
- FAILED: filling the pocket under a hem curl at the plate (supports trapped there): the fill showed through the open
  front slit (5,019 / 7,124 px at yaw 0 / +35). Used a support BLOCKER on the pocket's downward faces instead (37.7 mm2).
- Always prove "hidden" with a pixel diff of lit renders at yaw 0 / +-35, not by eye.

## 2026-12-17 deep rims only where they run level (three men, 150 mm)
- `deepen_frame.py --depth 2.0 --depth-level 5` (`--level-run` 2.0, `--level-ends` 3.0): level stretches go back to the face, upright ones stay 2.0 mm, so nothing looks like goggles at 35 deg. Paint the join deeper than 2.1 mm skin, or a black strip shows between rim and brow from above.
- Left man: joined 58 -> 96 %, free span 15.3 -> 3.2 mm, free section 0.9 -> 2.05 mm2. Sliced gate PASS, 0 support touches. Not printed.
- An arm beside another head: 1.7 mm inward is the most that stays hidden; 2.4 mm showed through the lens at yaw 0.

## 2026-12-17: "joined" hid thin rims and a thin arm root (three men, family-of-4 boy)
- Owner: "please check for glass it should be strong and should not snap while removing support or shipping".
- Blind spot: the gate called a stretch "joined" when material led back to the body somewhere, and then skipped its section. The left
  man's side rims (0.41-0.50 mm wide, 0.8-1.0 mm2) and the arm root beside dad (0.36-0.48 mm2 over 3 mm) therefore passed.
- Gate rule added (`fragile_gate.py`, `neck_mm2` = 1.5): the 5th-percentile section of every frame label and of every centre line >= 25 mm
  must be >= 1.5 mm2, joined or not. The old three-men file now FAILS (0.83), the family-of-4 boy FAILS (1.26).
- Fix that worked: `projects/birthday_dad_three_men/ready/s2_rims.py`: rims grown OUTWARD to ~1.1 mm wide (lens opening kept), 2.5 mm deep
  (3.4 at the corners), tapered at both ends; the arm as one 1.9 x 1.7 mm beam that runs into the head. Seen from the front: the frame is
  a little bolder, nothing else.
- Failed: a thin web arm -> temple (visible through the lens); untapered rim ends (lumps); skin paint on the deep part of the new fills
  down to the rim (shows as a skin patch at yaw -35: only the upward faces more than 2 mm deep may be skin).
- A geometry fix makes new faces and new colour edges: run the leak check again (RULES 6.6b).

## Ankles: the figure's own weight snaps them in the parcel (kurta boy, delivered broken, 2026-12-24)
- Owner: "It delivered broken make sure it won't happens again please". One shoe stayed glued on the base, the leg came off at the ankle; the other foot
  came off the base whole.
- Why no check saw it: `fragile_gate.py` tests parts thinner than 3.5 mm. An ankle is 8-9 mm thick, so it counted as solid body. What breaks it is the weight
  above on a long lever: 49 g, 89 mm up, on two ankles of 64 and 58 mm2, more than 40 % of that air (3 walls, 10 % gyroid), printed UPRIGHT, so the layers cross
  the leg square (the weak direction).
- NEW `scripts/qa/ship_strength.py FILE [--tilt-x -45]`: the shock in g that snaps the weakest height of the legs (strength 25 MPa between layers, x1.5 when printed
  at 45 deg; both ASSUMED, so it is a ruler to compare models, not a promise). It points at 8.1 mm on the kurta boy = where he broke.
  Limit 120 g = twice his 61.
- Readings: kurta boy 61 BROKE | elf 58 (hand delivery, no report) | family-4 dad 79 alone (he is glued between the others) | saree groom 124 | kick girl 161 | camera man 221 |
  hugging couple 259 | girl of 4 300 | three men 480 | beach couple 503 | order 55 man 1274 | scarf lady 1551 | saint 1934 | dog 10223.
- NEW `scripts/auto/strong_ankles.py FILE OUT.npz`: solid inside the legs + the BACK of shoe, ankle and lower trouser pulled backwards until the limit is met. Only points move
  (same triangles, same paint). Kurta boy: solid alone 61 -> 77, + 2.25 mm at the back -> 124; front pixels at yaw 0: 320 of 900 000 differ.
- `check_ready.py` runs it on every file (tilt from the file name or `--tilt`) and FAILS under the limit; `--ship "none: why"` only for arms, props or a figure glued between others.
- Not known: how he was packed. The base must not be the only thing held: foam has to hold the body and the head too, or the ankles carry every knock.
- Found on the way: a print file with a strength box was read TWICE by `mesh3mf.read_3mf` (two components in one file), so `fragile_gate.py` on such a file had an empty model and
  nothing to test. Fixed (read once, boxes left out, part placement used); the gate now stops when the model is empty. Files it concerned: kick girl, Krishna, family-4 mom v8/v9, scarf lady.
