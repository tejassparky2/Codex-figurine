# Family 70th - U1 print notes (round 15 colours, re-split for assembly 2026-12-02; glasses fix "3" 2026-12-03)

Printed **upright**, one part per person, glued together and onto the base. Snapmaker U1, 4 heads.
Pauses are NOT in the files: add each one in Snapmaker Orca with **Add pause** at the height given (layer at or
just above it); at the pause, swap the filament on the head named. Supports: **tree (auto), on build plate only**.
Grandpa, grandma and the boy carry **support blockers painted on their glasses** in the file: keep them (do not
clear the support painting). See "Glasses fix 3" at the end.

## Grandpa - `models/parts/Family70-Grandpa-U1.3mf` (glasses fix 3, 2026-12-03)
- Size W x D x H: 47.9 x 50.7 x 148.8 mm; 2,157,604 faces; with supports (tree, build plate only): 5h 36m, 94.0 g
- Filaments (5, share of surface area): Black #141414 36.5 %, Simply Silver #A0A0A0 28.4 %, Light blue #7FB2E5 20.8 %, Apricot Skin #DEA485 14.2 %, Pure White #F4F4F2 0.2 %
- Heads: T0: Black | T1: Apricot Skin | T2: Light blue > Pure White | T3: Simply Silver
  - PAUSE at **107.23 mm** (window 101.18-113.29 mm): T2 Light blue -> Pure White
- Gate (`print_gate.py --base --tilt-x 0 --slice`, OrcaSlicer 2.4.2 CLI): **PASS**; wrong-tool outer wall 1.07 %; watertight, 1 body
- Fragile gate with supports: FAIL narrowly (see "Glasses fix 3")

## Grandma r17 (2026-12-03 afternoon, owner: "fix glass touching eyebrows, fix color leaks in hair and hands"; "can grandma be tilted like grandpa?")
- Changes: brow-gap glasses (`fragile_fix.py --front-hidden`: skin gap between brows and rim), and the gold that
  spilled from the left cuff onto the kurta painted red (about 100 mm2; a 2-3 mm2 gold tab is left at the back of
  that cuff, where it meets the hip, on grandpa's side). Hair had no real leak: Orca shows it gold because the head
  that prints it starts with gold and is swapped to silver at a pause.
- Tilt: at grandpa's angle (about 45 deg) grandma has 5 colours at the same heights (12-71 mm), so no 4-head plan.
  The most is 15.5 deg; at 15 deg one pause window is 0.05 mm, so **12 deg** (narrowest window 1.04 mm, like upright).
- **Recommended: `Family70-Grandma-U1-tilt12.3mf`, tilt 12 deg back (face up, same direction as grandpa)** in Orca
  about X before slicing. Size 44.7 x 42.2 x 132.0 mm upright; 1,768,248 faces.
  - Heads: T0: Simply Silver > Apricot Skin | T1: Apricot Skin > Red > Pure White | T2: Pure White > Black | T3: Yellow/gold > Simply Silver
  - PAUSE at **16.44 mm** (window 10.75-22.13 mm): T1 Apricot Skin -> Red
  - PAUSE at **44.73 mm** (window 9.91-79.56 mm): T0 Simply Silver -> Apricot Skin
  - PAUSE at **88.95 mm** (window 88.43-89.47 mm): T3 Yellow/gold -> Simply Silver
  - PAUSE at **97.02 mm** (window 88.08-105.96 mm): T1 Red -> Pure White
  - PAUSE at **100.05 mm** (window 96.65-103.45 mm): T2 Pure White -> Black
  - The heights hold only at exactly 12 deg: send the G-code and the pauses are checked against it.
  - Gate (`print_gate.py --base --tilt-x -12 --slice`): **PASS**, wrong-tool outer wall 1.60 %; verify_3mf watertight,
    1 body. Gate slice (0.20 mm, no supports): 4h 27m, 66.1 g.
  - Fragile gate at -12 with tree supports: glasses get **0 support touches**; one flag, the cuff lip at the wrist glue
    joint (same as fix 3; no touches on it).
- Upright file `Family70-Grandma-U1.3mf` (same model): pauses 22.94 / 45.76 / 90.50 / 96.05 / 100.16 mm as below.
  Gate PASS (1.42 %), verify watertight 1 body; fragile gate: glasses 155 touches, all on joined frame, 0 free,
  0 trapped; the same cuff-lip flag.
- Filaments (6, share of surface area): Red #C8202C 35.5 %, Simply Silver #A0A0A0 24.7 %, Apricot Skin #DEA485 14.6 %, Pure White #F4F4F2 12.5 %, Yellow/gold #D9A520 8.6 %, Black #141414 4.1 %
- Not opened in Snapmaker Orca by us; not printed. Glasses-fix-3 version kept in `models/parts/old/*.fix3`.

## Grandma (upright) - `models/parts/Family70-Grandma-U1.3mf` (r17 model; heads and pauses unchanged from fix 3)
- Size W x D x H: 44.7 x 42.2 x 132.0 mm; 1,768,248 faces
- Heads: T0: Simply Silver > Pure White > Black | T1: Apricot Skin | T2: Pure White > Red | T3: Yellow/gold > Simply Silver
  - PAUSE at **22.94 mm** (window 21.75-24.13 mm): T2 Pure White -> Red
  - PAUSE at **45.76 mm** (window 9.55-81.97 mm): T0 Simply Silver -> Pure White
  - PAUSE at **90.50 mm** (window 88.79-92.20 mm): T3 Yellow/gold -> Simply Silver
  - PAUSE at **96.05 mm** (window 88.60-103.49 mm): T2 Red -> Pure White
  - PAUSE at **100.16 mm** (window 99.60-100.72 mm): T0 Pure White -> Black
- Gate (`print_gate.py --base --tilt-x 0 --slice`, OrcaSlicer 2.4.2 CLI): **PASS**; wrong-tool outer wall 1.42 %; watertight, 1 body. Gate slice (0.20 mm, no supports): 4h 21m, 65.2 g
- Fragile gate with supports: glasses PASS (155 touches, all on joined frame); one flag on the cuff lip at the wrist glue joint (see "Glasses fix 3")

## Dad - `models/parts/Family70-Dad-U1.3mf`
- Size W x D x H: 53.0 x 43.7 x 150.0 mm; 1,139,520 faces; slice estimate 4h 1m 59s, 63.76 g (no supports)
- Filaments (4, share of surface area): Pure White #F4F4F2 34.8 %, Black #141414 25.4 %, Tan #C49A6C 20.4 %, Apricot Skin #DEA485 19.5 %
- Heads: T0: Pure White | T1: Apricot Skin | T2: Tan | T3: Black
  - no pauses
- Gate (`print_gate.py --base --tilt-x 0 --slice`, OrcaSlicer 2.4.2 CLI): **PASS**; wrong-tool outer wall 0.91 %; watertight, 1 body

## Girl - `models/parts/Family70-Girl-U1.3mf`
- Size W x D x H: 50.5 x 33.5 x 82.3 mm; 817,970 faces; slice estimate 3h 2m 32s, 36.90 g (no supports)
- Filaments (4, share of surface area): Black #141414 43.3 %, Apricot Skin #DEA485 20.4 %, Pure White #F4F4F2 20.2 %, Pink #F08CAA 16.1 %
- Heads: T0: Pure White | T1: Pink | T2: Black | T3: Apricot Skin
  - no pauses
- Gate (`print_gate.py --base --tilt-x 0 --slice`, OrcaSlicer 2.4.2 CLI): **PASS**; wrong-tool outer wall 1.64 %; watertight, 1 body

## Mom - `models/parts/Family70-Mom-U1.3mf`
- Size W x D x H: 48.4 x 48.0 x 137.3 mm; 1,091,420 faces; slice estimate 4h 27m 27s, 63.45 g (no supports)
- Filaments (4, share of surface area): Black #141414 45.5 %, Pure White #F4F4F2 22.2 %, Apricot Skin #DEA485 20.4 %, Red #C8202C 12.0 %
- Heads: T0: Red | T1: Apricot Skin | T2: Pure White | T3: Black
  - no pauses
- Gate (`print_gate.py --base --tilt-x 0 --slice`, OrcaSlicer 2.4.2 CLI): **FAIL: 11 enclosed islands >= 15.0 mm2 whose border is mostly NOT on a sculpted crease: likely paint leaks (list in json); soles: flat contact 259 of 324 mm2 (80 %) < 80 %: plane-cut the bottom 1-1.5 mm**; wrong-tool outer wall 1.17 %; watertight, 1 body

## Boy - `models/parts/Family70-Boy-U1.3mf` (glasses fix 3, 2026-12-03)
- Size W x D x H: 32.3 x 32.5 x 97.0 mm; 1,051,788 faces; with supports (tree, build plate only): 2h 49m, 38.5 g
- Filaments (5, share of surface area): Pure White #F4F4F2 33.1 %, Apricot Skin #DEA485 23.4 %, Tan #C49A6C 21.9 %, Black #141414 19.1 %, Light blue #7FB2E5 2.6 %
- Heads: T0: Pure White | T1: Tan > Black | T2: Apricot Skin | T3: Light blue
  - PAUSE at **58.00 mm** (window 41.65-74.34 mm): T1 Tan -> Black
- Gate (`print_gate.py --base --tilt-x 0 --slice`, OrcaSlicer 2.4.2 CLI): **PASS**; wrong-tool outer wall 1.47 %; watertight, 1 body
- Fragile gate with supports: **PASS**

**Grandma, fewer stops:** pauses whose windows overlap can be ONE pause swapping both heads:
~23 mm (T2 white -> red AND T0 silver -> white), ~90.5 mm (T3 gold -> silver AND T2 red -> white), 100.16 mm (T0 white -> black).

## Assembly (checked: every step slides in with <= 0.1 mm interference, one 0.25 mm spot at 0.57 mm)
Re-split so nothing interlocks: dad's arm that wraps behind grandma is printed ON GRANDMA (joint at dad's shoulder,
behind her); grandma's hand that holds the girl's hand is printed ON THE GIRL (joint at grandma's gold cuff).
Hidden contact surfaces were given 0.15 mm clearance along each slide direction. Dry-fit every step before glue.
1. Girl to dad: push the girl straight back against dad, angled slightly toward dad's side (~22 deg). Glue.
2. Grandma to dad + girl: start grandma ~15 mm to her right (your left), ~7 mm behind and ~7 mm higher; slide her
   across toward dad, a little forward and down, until her cuff meets her hand (on the girl) and dad's arm (on her)
   meets his shoulder and all feet are level. Glue. Then glue the trio onto the base.
3. Grandpa: glue next to grandma (he touches no one).
4. Mom on the base; then the boy: start ~15 mm to his right (your left), ~9 mm in front, ~5 mm higher; slide him
   across, back and down until he sits under mom's hand. Glue.
Picture: renders/assembly_steps.jpg.

## Notes
- Mom's gate FAIL = her designed red/white stripes (plane cuts) + soles 79.9 % flat (sand lightly).
- Contact/glue faces may show a neighbour's colour; they are hidden once assembled.
- Not opened in the Snapmaker Orca GUI, not printed.

## Layer height 0.16 mm (checked 2026-12-02)
Sliced with the stock "0.16 Optimal @Snapmaker U1 (0.4 nozzle)" profile (OrcaSlicer 2.4.2 CLI, supports off) and
colour-checked (verify_gcode): all six PASS, wrong-tool outer wall 0.87-1.55 % (slightly better than 0.20 mm).
Estimates without supports: grandpa 6h07 / 80 g, grandma 5h44 / 73 g, dad 5h16 / 70 g, girl 4h02 / 43 g,
mom 5h55 / 72 g, boy 3h15 / 35 g; total ~30 h 20 min, ~371 g. Pause heights stay the same in mm: put each pause on
the first layer at or just above the height given.

## Glasses made strong (2026-12-02, after family #00025's printed glasses broke at support removal)
Grandpa (black), grandma (black) and the boy (light blue) - `color/glasses_fuse/fuse70.py`, originals kept in
`color/parts_prefuse/` and `models/parts_prefuse/`:
- rims at least **1.25 mm** wide face-on (were 1.02 / 0.80 / 0.82 mm; the earlier family-of-3 print that survived had
  1.2-1.3) and at least 1.6 mm deep;
- rims joined to the face (skin, or black brows behind black frames) wherever the face is within 1.8 mm, set back
  0.5 mm from the lens openings and not on the outer quarter of each side, so the eyes stay clear from the side:
  joined along 42 % (grandpa), 39 % (grandma), 54 % (boy) of the rim centre line; the earlier print had about 10 %;
- arms at least 1.5 mm thick (thickened on the hidden inner side) and joined where they nearly touch the head;
- nothing else changed colour (area check): only frame colour grew, by the skin it covers.
Gate after the change (`print_gate.py --base --tilt-x 0 --slice`): **PASS** for all three (wrong tool 1.08 / 1.42 /
1.49 %), watertight, 1 body. Pause plans unchanged except grandma's T0 white -> black pause, now 100.16 mm.
Before/after picture: `renders/glasses_strong_before_after.jpg`. Support blockers on the glasses and faces if any
support would touch them.

## Base with shoe pockets + glue check (2026-12-02, owner: "each and everyone to glue correctly, as in art, enough space to glue, correct angles, correct height")
File: `base/out/Family70-base-U1.3mf` (base 215 x 88.5 x 22 mm, black; plaque 188.7 x 22.3 x 2.4 mm, white letters
"HAPPY 70TH BIRTHDAY MAA!" as in the original art; glue the plaque into the pocket on the sloped front).
OrcaSlicer CLI (U1, 0.20 mm): about 2 h 58 min, 121 g black + 0.7 g white. `verify_3mf` passes.
- **Top: 12 shoe pockets, 0.8 mm deep**, cut from the six parts standing exactly as in the model. Each person drops in
  one way only: right place, right facing angle (about +/-2 deg play), and all feet at one height.
  Clearance shoe to rim: 0.15-0.28 mm at the tightest point, about 0.6 mm typical; no shoe touches a rim.
  If a shoe does not drop in, sand the shoe edge lightly, not the pocket.
- **Glue faces between people** (parts put together as in the model; `color/tools_ac/glue_check.py`):
  | joint | glue area (gap <= 0.3 mm) | gap |
  |---|---|---|
  | dad - girl (her back) | 667 mm2 | 0.17 mm |
  | grandma - girl (side + her hand at the gold cuff) | 361 mm2 | 0.19 mm |
  | grandma - dad (his arm, joint at his shoulder) | 277 mm2 | 0.16 mm |
  | mom - boy (her hand, joint at her wrist) | 138 mm2 | 0.18 mm |
- **Soles on the base:** flat area grandpa 429, grandma 328, dad 320, girl 210, mom 170, boy 199 mm2. Heel and toe
  pads are flat; the arch between them is hidden inside the pocket.
- **Heights:** every sole is on one plane, so heights are as in the model: dad 150, grandpa 148.8, mom 137.3,
  grandma 132, boy 97, girl 82.3 mm (+21.2 mm standing in the base).
- **Slide-in check** re-run after the glasses change (`assembly_search.py parts steps`): girl into dad, dad+girl into
  grandma, boy into mom all slide in. Only specks rub: 0.1-0.3 mm2, at most 0.84 mm, at grandma's cuff.
- **As in the art:** the assembled front outline matches the approved art (whole group IoU 0.92; each adult's column
  0.89-0.97). Pictures:
  - `renders/assembled_vs_art_overlay.jpg`;
  - `renders/base_with_family_vs_art.jpg` (art with base next to our parts standing in the new base);
  - `renders/base_pockets_top.jpg`.

### Assembly with the base (replaces "Then glue the trio onto the base" above)
1. **Dry-fit everything, no glue.**
   - Grandpa into his 2 pockets.
   - Girl into dad, then grandma, as in steps 1-2 above. Lower the trio straight down into its 6 pockets.
   - Boy under mom's hand (step 4). Lower mom and the boy into their 4 pockets.
   - Every foot must sit flat in its pocket.
2. **Glue the trio's joints** with 5-minute epoxy: girl's back, grandma's side and cuff, dad's shoulder.
   - Slide them together and stand the trio in its pockets while it sets. Put no glue in the pockets yet.
   - The pockets hold every foot at the right place, angle and height while the joints cure.
3. **Glue mom and the boy** the same way.
4. **When set,** lift each group out, put a thin layer of epoxy in its pockets, and drop it back in. Then grandpa.
   - The groups must go in straight down. The joints slide together sideways, so join each group first, then lower it.
Not printed; not opened in the Snapmaker Orca GUI.

### Hand / arm / body joints, one by one (2026-12-02, owner: "not only base, hands joining body joining glueing")
Measured on the parts put together as in the model.
- Tools: `color/tools_ac/joint_check.py` (cut faces), `joint_views.py` (close-ups), plus a check of each seam
  against the approved model `whole/final_cut.npz`.
- Map: `renders/joints_map.jpg`, front and back; joint lines red, numbers as below.

| # | joint | glue face | gap | flush? | seen from |
|---|---|---|---|---|---|
| 1 | grandma's wrist at the gold cuff (her hand prints on the girl) | 35 / 43 mm2 (32 mm2 within 0.3 mm) | 0.24 mm | yes, both sides on the sculpt within 0.06 mm | front, on the cuff's lower edge |
| 2 | girl's back against dad | 635 mm2 | 0.19 mm | yes | hidden |
| 3 | grandma's side against the girl and dad | 280 mm2 | 0.20 mm | yes | hidden (a sliver at the girl's hair from the back) |
| 4 | dad's shoulder (his arm prints on grandma) | 225 mm2 | 0 (faces touch) | yes, within 0.06 mm | front and back, a line across the top of his white sleeve where a shirt's sleeve seam would be |
| 5 | mom's wrist (her hand prints on the boy) | 97 mm2 | 0.14 mm | yes | hidden behind the boy's head, at her red bracelet |

- **Angles:** every hand and arm is printed on the person it rests on. Its joint closes only when both bodies stand in
  their pockets, so the angle cannot be glued wrong.
- **Visible change from the approved model above the soles:** only the strengthened glasses. Nothing at any joint.
- **Glue:** 5-minute epoxy on joints 2-4; gel super glue or epoxy on the wrists (1 and 5). Use a thin film: the gaps
  are 0.14-0.24 mm. Wipe the squeeze-out at joint 1 (gold cuff edge) and joint 4 (white sleeve) before it sets.

## Glasses fix 3 (owner, 2026-12-03: "let's go for 3") - grandpa, grandma, boy
The 12-02 joins were not enough: sliced with tree supports, 200 (grandpa), 128 (grandma) and 19 (boy) support
touches landed INSIDE the lenses, on free rim, where removing them snaps the frame. Option 3 = the automatic fix
`scripts/fragile_fix.py`, applied as it is, then the usual chain (topology repair, export with the pause plan,
`print_gate`, `verify_3mf`) and the fragile gate again with supports:
- thin rim spots widened; joins in frame colour, hidden behind the frame: arms to the head, upper rims to the brow
  line, lower rims to the cheeks (never the outer ends);
- a flat frame-colour **lintel** under each upper rim, so each lens top prints as a short bridge, not on supports;
- **support blockers painted on the frames** in the file (grandpa 352 mm², grandma 299, boy 154). Keep them.
- **Visible change (owner accepted):** from the level front, black fills between grandpa's and grandma's eyebrows
  and the upper rims (brow and rim read as one black band). The boy shows no visible change. Area check: only skin and
  frame colour changed (grandpa skin -28 mm², black -10; grandma skin -22, black +11; boy at most 2 mm²).
  Pictures: `renders/glasses_fix3_faces.jpg` (approved vs print file: front, below, above, both 3/4),
  `renders/glasses_fix3_turnarounds.jpg` (4 sides, finish colours).

Fragile gate (`scripts/fragile_gate.py <part>.3mf --slice`, OrcaSlicer 2.4.2, tree auto, build plate only):

| part | glasses support touches | trapped inside a lens | on free frame | longest lens-top bridge | result |
|---|---|---|---|---|---|
| Grandpa | 340 (was 693) | **0** (was 200) | 23 (92 % / 88 % on joined, gate wants 95 %) | 8.3 mm | FAIL narrowly: free span 13.8 mm (limit 13) at his right hinge |
| Grandma | 198 | **0** (was 128) | 0 | 4.5 mm | glasses PASS |
| Boy | 58 | **0** (was 19) | 0 | 2.1 mm | PASS |

- Grandma's one remaining flag is NOT the glasses: the thin gold lip of her left cuff at the wrist glue joint (her
  hand prints on the girl), free section 1.2 mm², no support touches it, unchanged from the approved part. Once glued
  to her hand it is backed; until then do not hold the loose part by that cuff.
- Removing grandpa's supports: cut the tree branches at his hinges (outer ends of the frame) with flush cutters;
  do not twist or pull them off the frame.
- Not printed. The lintel bridges and blockers have not been tested on a real print: a short test print of grandpa's head
  only (cut at the neck in Orca) would prove them before the 5 h 36 min full print.
- Assembly re-checked on the new parts (`assembly_search.py parts steps`): girl into dad 0.65 mm over 0.1 mm², dad+girl
  into grandma 0.93 mm over 0.3 mm² (the speck at her gold cuff, as before), boy into mom 0.12 mm over 0.0 mm²: all slide in.
- Backups of the 12-02 parts: `color/parts_prelintel/`, `models/parts/old/*.before-lintel.*`.
