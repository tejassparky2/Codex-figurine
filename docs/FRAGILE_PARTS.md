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
| 12-02 | v5 (`new_frames/export5.py`): same pair, one solid wall under each arm and hinge block (62-78 mm² base on a 178-217 mm² foot, 0.16 mm gap + small fused teeth), front facing the bed front (seam on the glue side), slow travel (150 mm/s, 3000 mm/s²), brim 6 mm joined to the part | Bambu CLI no warning; **0 thin columns** in the G-code (v4: 10); first layer 809 mm² per set (v4: 109). Not printed yet. |
| 12-02 | 70th `fuse70.py`: rims >= 1.25 mm face-on and >= 1.6 mm deep, joined to skin within 1.8 mm, 0.5 mm back from the lens, not on the outer quarter; arms >= 1.5 mm | gate PASS; front unchanged. But supports still landed on free rim: grandpa 43 % of touches on joined frame. |
| 12-02 | Self-supporting fins under the frame (45-70 deg, coloured as skin/hair, from a layer simulation) | **REJECTED**: skin curtains under the lenses, skin dots on the rims. Code kept in `color/glasses_fuse/rejected/`. |
| 12-02 | `GMAX_ARM=5 GMAX_UP=4 GMAX_LOW=4 fuse70.py`: arms joined to the head, upper rims to the brow line, lower rims to the cheeks, none at the outer ends | grandpa 61 %, grandma 72 %, boy 100 % of touches on joined frame; arms and lower rims ~100 %. Still free: the lens tops. Black "wings" at the outer ends: removed with `~outer`. |
| 12-02 | Wide arm joins on the boy | **bug**: a blue bar across each eye. Fix: clip any arm join that projects into the lens opening. |
| 12-02 | Fable: flat "lintel" under each upper rim + support blockers (`paint_supports`) on the lens tops | grandpa: 99 % of touches on joined frame, 0 inside the lenses, lens tops print as bridges up to 11.3 mm anchored at both ends. Front unchanged; darker lens tops from below. Not printed yet. |
| 12-02 | Blockers alone, without the lintel | **FAILED** in G-code: 73 mm of overhang wall in the air, 19 loose ends. |

## Numbers to remember
| model | rim width x depth | section | joined | longest free span | outcome |
|---|---|---|---|---|---|
| r3 (printed tilted) | 1.20 x 1.65 mm | 1.9-2.0 mm² | 12-17 % | 68-77 mm | survived |
| v11 (printed tilted) | same sections as r3 at the same cuts | same | - | - | broke at support removal |
| v3 separate pair | 2.0 mm deep | weakest at 0.95 mm wide | 26-30 mm² glue | - | broke |
| 70th grandpa, joined | >= 1.17 x 2.2 mm | 2.4 mm² | 73 % | 12.5 mm (outer ends) | not printed |

## How to, on a new job
1. **Find the fragile features.** `scripts/fragile_gate.py` (being built by Fable, 2026-12-02; until it lands, use
   `color/tools_ac/support_contacts.py` + `support_joined.py` and Fable's `frame_measure.py` in
   `projects/family_70th_birthday/color/glasses_fuse/fable/`). Run it at the real print tilt, with `--slice`.
2. **Fix glasses printed as part of the figurine**, in this order:
   - widen and deepen the rims (>= 1.25 mm face-on, >= 1.6 mm deep) and arms (>= 1.5 mm);
   - join, hidden and in frame colour: arms to the head, upper rims to the brow line, lower rims to the cheeks, never
     at the outer ends; clip anything that shows through a lens;
   - lintel under each upper rim, plus support blockers on the lens tops;
   - `scripts/fragile_fix.py` will do this automatically (being built).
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
6. **Before sending:** renders from the front, below, above and 3/4; state the checks actually run and that nothing
   has been printed yet if so. For anything new, propose a short test print of the head only (about 2 h).

## Tools
- `color/tools_ac/support_contacts.py <name> <slice_dir> <zmin>`: real support-interface moves mapped onto the part.
- `color/tools_ac/support_joined.py <name> <slice_dir> <label> <zmin>`: joined or free at each touch.
- `color/glasses_fuse/fuse70.py` (env `GMAX_ARM`, `GMAX_UP`, `GMAX_LOW`): widen and join.
- `color/glasses_fuse/layersim70.py`: layer simulation (overhangs, islands).
- `color/glasses_fuse/fable/`: `frame_measure.py`, `lintel70.py`, `blockers3mf.py`, `contacts2.py`, `gcode_air.py`,
  `cmp_views.py`, and `FABLE_REPORT.md`.
- `projects/family_portrait_compare/new_frames/`: separate pairs (`build4.py`, `export4.py`, `export5.py` (walls, not
  pins), `rim_sections.py`, `floating.py`, `gcode_islands.py`, `gcode_columns.py` (standing-column check), `gmap.py`).
- (all paths under `projects/family_70th_birthday/` unless they say otherwise)
