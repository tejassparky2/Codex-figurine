# Family of 6, 70th birthday: reference result and acceptance criteria

One of the hardest jobs so far, kept on GitHub as a reference: what "done" looks like, and how it is checked.
Six people from one Tripo H3.5 model (4.7 M faces), split into one part per person, printed **upright** on a
Snapmaker U1 (4 heads, pause swaps), glued together and into a base with shoe pockets. 150 mm tall.

- Approved art: `approved_art.png` (the owner approved this render; the base was removed from the art on request).
- Print files: `print/` (Bambu `paint_color` 3MF for Snapmaker Orca, one per person, plus the base), each with its
  pause plan (`*.plan.json`).
- Pictures: `renders/`.
- How it was built: `projects/family_70th_birthday/README.md` (every decision and command),
  `projects/family_70th_birthday/models/parts/PRINT_NOTES.md` (heads, pauses, assembly steps), and the job code
  under `projects/family_70th_birthday/` (colour, contacts, parts, glasses, joints, base). Day-by-day in
  `SESSION_LOG.md`.

## Why it was hard
- Ten colours on a 4-head printer: solved by one part per person plus pause swaps, not hand-painting.
- Six people touching each other: re-split so nothing interlocks (dad's arm behind grandma is printed on grandma,
  grandma's hand on the girl), with 0.15 mm clearance on hidden contact faces.
- 20-25 mm heads: faces, glasses and eyes at the limit of a 0.4 mm nozzle.
- Glasses on three people, printed upright with tree supports touching them. The family-of-3 glasses broke during
  support removal, so these were joined to the head (see `glasses_strong_before_after.jpg`), then given a lintel under
  each upper rim plus support blockers (`scripts/fragile_fix.py`, owner's option 3, 2026-12-03; `glasses_fix3_faces.jpg`).
  Checked by the fragile parts gate (`scripts/fragile_gate.py --slice`, `docs/FRAGILE_PARTS.md`).

## Acceptance criteria (all must hold before a file goes to the owner)
| # | criterion | how it is checked | pass |
|---|---|---|---|
| 1 | Looks like the approved art from the front | assembled front outline vs art (`assembled_vs_art_overlay.jpg`) | group IoU >= 0.9; each adult column >= 0.89 |
| 2 | Previews in slicer colours, not the Tripo texture; 4-side turnaround | `preview_sheets.py`, renders | owner OK |
| 3 | Colours only from the shelf; zero hand-painting | palette in each `*.plan.json` | 0 mm² to paint |
| 4 | At most 4 colours at any height; every swap is a pause | `pause_plan.py` / `export_parts.py` | a plan exists per part |
| 5 | Slices and the G-code has the right colours | `print_gate.py --base --tilt-x 0 --slice` (OrcaSlicer 2.4.2 CLI) | PASS |
| 6 | Loads as a real model | `verify_3mf.py` | watertight, 1 body |
| 7 | Flat soles that glue | gate sole check; pockets in the base | >= 80 % flat contact |
| 8 | Parts go together | `assembly_search.py`, `glue_check.py` | every step slides in (<= 0.1 mm rub); glue >= 138 mm² per joint at gap <= 0.3 mm |
| 9 | Glasses survive supports and shipping | `scripts/fragile_gate.py <part>.3mf --slice` (real Orca tree supports) | rims >= 1.25 mm face-on, >= 1.6 mm deep, arms >= 1.5 mm; centre line joined >= 70 %; free span <= 13 mm; 0 support touches inside a lens; >= 95 % of frame touches on joined frame |
| 10 | Base fits | shoe pockets 0.8 mm deep | clearance 0.15-0.28 mm, one way in |

## Result now (2026-12-03, glasses fix 3)
| part | size W x D x H mm | filaments | pauses | gate | fragile gate with supports |
|---|---|---|---|---|---|
| Grandpa | 47.9 x 50.7 x 148.8 | black, skin, light blue > white, silver | 1 (107.23 mm) | PASS 1.07 % | FAIL narrowly: 0 touches in the lenses (was 200); 23 of 340 touches on free frame; free span 13.8 mm at the right hinge (limit 13) |
| Grandma | 44.7 x 42.2 x 132.0 | silver/white/black, skin, white/red, gold/silver | 5 (3 if merged) | PASS 1.40 % | glasses PASS (0 in the lenses, was 128); flag on the gold cuff lip at the wrist glue joint (1.2 mm², no support touches it) |
| Dad | 53.0 x 43.7 x 150.0 | white, skin, tan, black | 0 | PASS 0.91 % | - |
| Girl | 50.5 x 33.5 x 82.3 | white, pink, black, skin | 0 | PASS 1.64 % | PASS (no glasses) |
| Mom | 48.4 x 48.0 x 137.3 | red, skin, white, black | 0 | PASS | - |
| Boy | 32.3 x 32.5 x 97.0 | white, tan > black, skin, light blue | 1 (58.00 mm) | PASS 1.47 % | PASS (0 in the lenses, was 19) |
| Base | 215 x 88.5 x 22 | black + white letters | 0 | sliced, verify passes | - |

## Grandma r17 (2026-12-03 afternoon)
Owner: "for grandma fix glass touching eyebrows fix color leaks in hair and hands"; "can grandma be tilted and printed
like grandpa?". Brow-gap glasses (skin gap between brows and rim) and the left-cuff gold spill painted red (about
100 mm2; a 2-3 mm2 gold tab left at the back of that cuff). No real hair leak (Orca shows the first spool per head).
At grandpa's tilt (about 45 deg) grandma has 5 colours at one height: no plan. 12 deg is the most with a roomy plan.

| file | tilt | pauses | gate | fragile gate with supports |
|---|---|---|---|---|
| `print/Family70-Grandma-U1.3mf` (evening re-export) | **upright (owner: "let this print straight")** | 3 swaps in **2 stops** (~16.8 mm T0 silver->red; ~90.5 mm T0 red->silver + T3 gold->black) | PASS 1.44 % | with the owner's supports (anywhere, 0.16 mm): glasses 48 touches, 0 free, 0 trapped, bridge 7.3 mm; cuff-fold flag (no touches) |

The 12 deg file (5 pauses) was withdrawn by the owner's rule (tilt only with 0-1 stop). Fewer stops came from
`pause_plan.assign_heads_min_pauses` + `count_stops`; the blocker under the left arm hinge from `tools_ac/blocker_box.py`.

Renders: `renders/grandma_r17_turnaround.png`, `renders/grandma_r17_face.png`. Not printed yet.

## Stronger glasses, grandma and boy (2026-12-03 night, owner approved: "Yes, use strong")
Owner: "i want glasses to be strongest so it survives support remove and shipping grandpa already in printimg".
Rims made 2.6 mm deep instead of 1.6 mm, only straight behind each rim's own front outline
(`color/tools_ac/deepen_frame.py`): the level front view is unchanged and grandma's brow gap stays. Same pause plans.
`print/Family70-Grandma-U1.3mf` and `print/Family70-Boy-U1.3mf` are now these files; the sent ones are in
`projects/family_70th_birthday/models/parts/old/*.r17-2stop-sent` / `*.fix3-sent`.

| part | weakest rim section | longest free rim stretch | supports at the owner's settings | gates |
|---|---|---|---|---|
| Grandma (straight, 2 stops) | 1.68 -> **2.58 mm²** | 10.0 -> **6.0 mm** | 48 touches, 0 free, 0 trapped, bridge 7.3 mm | print PASS, verify 1 body, glasses PASS (cuff-fold flag as before) |
| Boy (45 deg, 1 pause) | 1.95 -> **3.6 mm²** | 0 -> 0 | 0 touches | print PASS, verify 1 body, fragile PASS |

Before/after pictures: `projects/family_70th_birthday/color/glasses_strong/*_deep_sheet.jpg`. Not printed yet.

Assembled vs art: group IoU 0.92, adults 0.89-0.97. Glue: dad-girl 667, grandma-girl 361, grandma-dad 277,
mom-boy 138 mm².

**Status:** the Girl went to the owner as the first print. Grandpa, grandma and the boy now carry the glasses fix the
owner chose (option 3), with the visible cost the owner accepted: black between the eyebrows and the upper rims on grandpa
and grandma from the front. Criterion 9 is met for the boy and for grandma's glasses; grandpa misses it narrowly
at one hinge. None of these three has been printed; the lintel bridges and blockers are not proven on a real print.
Dad's shoulder seam (keep it, or move it behind grandma's head) is the owner's call.

## Learnt here (details in SESSION_LOG)
- The family-of-3 print whose glasses survived (r3) was NOT better attached; it was printed tilted face-up, where
  supports miss the glasses. Upright prints need the glasses joined, and no supports inside the lenses.
- Support blockers ALONE fail (supports reroute under the lens tops); a frame-colour lintel under each upper rim plus
  blockers took the touches inside the lenses from 200 / 128 / 19 to 0. It costs black between brow and rim from the front.
- Self-supporting fins under the glasses (skin/hair coloured) were rejected: skin curtains under the lenses.
- An empty slicer warning does not prove a small standing part prints on a bed-slinger (the family-of-3 v4 glasses
  printed as spaghetti on the A1).
