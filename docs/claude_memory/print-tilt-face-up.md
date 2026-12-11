---
name: print-tilt-face-up
description: "OWNER RULE 2026-12-03: tilt ~45 deg face up ONLY when 0-2 stops; 3+ -> STRAIGHT. 2026-12-11: upright + set_support.py printed the bust with no face marks; Kylo pet upright by owner (ask tilt or upright)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-11-22T09:28:52.353Z
---

Owner (2026-11-22, barista in Snapmaker Orca): "always tilt model like this so support won't build on face which causes marks on face". The tilt measured from Orca's size readout (70.19 x 106.954 x 133.532 mm from 70.19 x 53.95 x 150) is **-34.5 deg about X**: the figure leans back, face toward the sky. Same angle as the garland couple on 2026-11-18. Tree supports (auto) then land on the back, cup and arms, never the face. He also paints support enforcers under the shoe soles.

**Why:** support contact on the face leaves marks that are impossible to clean on a 20 mm face.
**How to apply:**
- Plan every job for printing tilted at -34.5 deg: tell him the tilt in print instructions.
- Check the height-swap and pause plans at the TILTED Z, not upright. Tilting moves the colour bands; see [[tilt-breaks-height-swaps]].
- Check that nothing painted ends up under an overhang facing the bed where supports would touch it (face, apron text).
- A file with a fixed number of tool heads and no swaps (e.g. the barista) is unaffected by the tilt.
- 2026-11-27 hiker: owner REFUSED upright ("I want it tilted"); he sliced at -53 deg (0.86 scale). At any tilt > ~5 deg the hiker has 5 colours on the same layers (skin hands, grey mat, navy, blue, black), so no 4-head pause plan existed. Fix offered: merge one colour (mat+scarf -> blue, or straps+shoes -> navy), which leaves ONE pause (T3 -> white). Find the tilted plan first (superseded on 2026-12-01, see below).
- The rule is written for every agent in figurines/CLAUDE.md, Codex-figurine AGENTS.md/CLAUDE.md/FIGURINE-AGENT-PROMPT.md/wedding-u1-skill PLAYBOOK.md.
- 2026-11-28 army-doctor couple: the owner DOES weigh hand-painting against the tilt. Upright needed 297 mm2 of yellow hand-paint; at -39 deg it needed ~480 mm2 plus the ankles. His answer: "if this needs more painting lets print straight only". So always quote the hand-paint area for upright AND tilted side by side, and let him choose. With 5 colours on 4 heads some paint is unavoidable at every angle; this couple's minimum is ~160 mm2 upright and ~400 mm2 at -39 deg.
- **2026-12-01 owner rule (family 70th): "If tilt makes pauses swap not possible we print straight".** So: try the tilt first; if no 4-head pause plan exists at the tilt, plan the part UPRIGHT instead and say so. Multi-person models are split per person and glued on the base (local segmentation or Tripo segment, whichever works better). See [[minimize-hand-painting]].
- **2026-12-03 family 70th: the owner tilts every part about 45 deg face up** (grandpa G-code: 128.20 mm tall = -45 deg at
  scale 1). Grandpa had a plan at that tilt (one pause, layer 580 / 92.84 mm, found from the G-code). Grandma had none
  (5 colours at 12-71 mm). Between "full tilt" and "upright", offer the LARGEST tilt whose narrowest pause window is
  still about 1 mm: grandma 12 deg (15.5 is the limit, but at 15 one window was 0.05 mm). At 12 deg the glasses got
  0 support touches (155 upright). Compute windows from the part's per-face labels (npz), not the exported 3MF:
  `pause_plan.py` on a slot-per-head 3MF cannot see swaps. `color/export_parts.py` takes `TILT=-12`.
- **OWNER RULE, 2026-12-03 evening (supersedes the "largest tilt" offer above):** "Na let this print straight note this
  1 to no pause let's tilt so support won't grow on face more then 2 pause let it print straight".
  - Tilted (about 45 deg, face up) **only when the tilted print needs 0, 1 or 2 stops** (owner answered "2 stops:
    tilt", 2026-12-03). 3 or more stops -> print STRAIGHT.
  - Grandma (5 pauses at 12 deg, no plan at 45) -> straight; the 12 deg file was withdrawn. Grandpa 1, boy 1,
    dad / mom / girl 0 pauses at 45 deg -> tilted.
  - Count printer STOPS: swaps whose windows overlap are one stop (`pause_plan.count_stops`); grandma straight is
    3 swaps but 2 stops. Plan with `assign_heads_min_pauses` (fewest swaps).
  - Count the pauses with a planner that MINIMISES them. The greedy `pause_plan.assign_heads_segments` gave the boy
    2 pauses at 45 deg where 1 is enough (T1 tan -> black at 42.6-52.4 mm), which would have sent him straight wrongly.
  - Upright prints put supports on the glasses: blockers + joined frames matter most there (see [[glasses-must-be-fused]]).
- **OWNER RULE 2026-12-04: "for tilted models always paint support like this so it prints right being tilted"**
  (screenshot: the 130 mm bust's flat bottom painted with a green support enforcer in Snapmaker Orca). Every tilted
  READY file gets a support enforcer on the base (bust bottom, figure soles). `tilt_project.py` does it by default
  (`--support-base 2.0`, Orca `paint_supports="4"`; blockers are "8"). Do NOT rebuild a file the owner has already
  painted and started ("dont rebuild which i alrady made and starting print").
- **OWNER RULE 2026-12-05 (replaces the split below): "from now let all print in 0.16 only by saving 1 hours quality getting loss".** Every READY file is 0.16 mm
  top to bottom: `tilt_project.py` default `--layer 0.16`; `--fine-from` is refused unless `--mixed-layers`. Costs about
  1 h per figure (jeans 6 h 18 -> 7 h 25); the owner chose quality.
- RETIRED 2026-12-05. Owner 2026-12-04: "keep 0.20mm for all and 0.16mm only for face": READY files used 0.20 mm layers and 0.16 mm from
  the face up (`tilt_project.py --fine-from Z`, Z = tilted height where the front of the face starts). Jeans 130 mm:
  all 0.16 = 7 h 25, split = 6 h 18, all 0.20 = 5 h 53. Owner asked why the 130 mm bust took 11 h: 697 head changes
  (4 colours on most layers) + 743 layers at 0.16 + a big solid bust; answer with those numbers.
- **Confirmed 2026-12-05:** the teal bust 130 mm printed this way (tilt 45, 1 stop at 73.3 mm, 0.16 mm from the face up,
  enforcer on the flat bottom). Owner: "The bust model coloring came out quick and good". Keep this recipe for busts.
- **Owner 2026-12-05: "save it for future so you delever right files".** A READY file must list `layer_height` in
  `different_settings_to_system[0]`, or the Orca GUI resets the body to the "0.16mm Standard" preset and the 0.16
  height range does nothing. Measured in the owner's Orca on the white tee: old file 683 layers / 7 h 07 / 630 changes
  / 85.1 g; fixed v2 602 layers / 6 h 11 / 558 changes / 78.6 g (56 min saved). `tilt_project.py` now writes it and
  `verify_3mf.py` FAILS a file that misses it. The headless CLI slice cannot catch this (it reads the value directly).


Infill for figurines (owner 2026-12-07, "Go for gyroid"): **Gyroid, 3 walls** at **10 %** (owner 2026-12-07 chose 10 over 15); tilt_project.py writes it by default (RULES 5.16). Gyroid 10 % = +5 min vs Cross Hatch; 15 % = +13-15 min more.

**UPDATE 2026-12-11 (owner):** the 130 mm bust printed UPRIGHT (no tilt) "gone well no problem on face with support settings" (the easy-removal set: `projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py`: top/bottom Z 0.2, XY 0.5, 2 interface layers at 0.3, tree(auto) organic, support walls 0). Then for the Kylo pet: "No tilt for this". So upright + set_support.py is a proven option with no face marks; it saves hours (bust 11 h 47 upright vs 15 h 14 tilted). Ask "tilt or upright?" when the job does not say; default upright + set_support.py for busts and pets now.
