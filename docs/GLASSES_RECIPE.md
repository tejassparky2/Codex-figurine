# Glasses recipe: strong enough for support removal and the parcel
Owner 2 Jan 2027: "See how we made previously glasses strong so we have receipy for it see what all figurine glass was good previously". Long story: `docs/FRAGILE_PARTS.md`.

## What was printed, same measuring tool (`scripts/fragile_gate.py`)
| figurine | printed | held on the face | longest free piece | thinnest place | result |
|---|---|---|---|---|---|
| Family 00025 r3 | tilted | loose rings, 12-17 % | 68-77 mm | 1.9 mm2 | survived only because the supports missed the glasses |
| Family 00025 v11 (mother) | tilted | loose ring, 0.8 mm deep | whole rim | - | **BROKE** at support removal (26 h print) |
| Family 00025 separate pair v3 | standing | 26-30 mm2 of glue | - | 0.95 mm wide | **BROKE** |
| Family 00025 separate pairs v4, v5 | standing | - | - | pins | **FAILED**, spaghetti |
| Family 00025 separate pair v7 | tilted 60 | glued | - | 3.8 mm2 | good (owner: supports off, intact) |
| Family of 6, boy | tilted 45 | 100 % | 0 mm | 3.6 mm2 | printed, no break noted |
| Family of 6, grandma | upright | 89-97 % | 6.0 mm | 2.75 mm2 | printed, no break noted |
| Family of 6, grandpa | tilted 45 | 86-96 % | 13.8 mm | 2.1 mm2 | printed, no break noted |
| Three men, dad | tilted 45 | 100 % | 0 mm | 2.56 mm2 | printed, no break noted |
| Family of 4, boy | tilted 45 | 100 % | 0 mm | 1.6 mm2 | printed, no break noted |
| Saree couple 20 cm, groom | tilted 45 | 100 % | 0 mm | - | printed, no break noted |
| Couple bust, groom | upright, A1 | 88 % | 6.7 mm | 2.8 mm2 | printed, frame whole, surface rough (A1) |
| Camera man | tilted 45 | 71-74 % | 7.5 mm | 1.5 mm2 | printed, no break noted (weakest of the good ones) |
| Family of four bust, father (15 cm) | upright | 76-89 % | 5.6 mm | 2.04 mm2 | printing 2 Jan 2027; with 2 drops of gel: 95-100 %, 2.4 mm |
"No break noted" = nothing in the owner's messages or photos; he was not asked one by one.

## The recipe (every model with glasses, in this order, without being asked)
1. **In the picture:** frame 1.5 x thicker than in the photo, close to the face, closed rims, no glass.
2. **Deeper, not wider:** `projects/family_70th_birthday/color/tools_ac/deepen_frame.py --depth-level` adds frame behind its own front outline: 1.6 -> 2.6 mm deep. From the front nothing changes. Aim: thinnest place 2.7 mm2.
3. **Hold it on the face, hidden:** lower rim to the cheek, upper rim to the brow line, side arms to the temple, in the frame colour or in skin behind the arm (`color/glasses_fuse/fuse70.py`, `projects/birthday_dad_three_men/ready/s2_rims.py`, `projects/family_four_heart/` `back.py`, `projects/man_on_white_suv/` `arm_fill.py`). **The outer corner (rim meets side arm) is the place everybody forgets.** Joins only to skin, 0.5 mm back from the lens, never to lashes, nothing seen through a lens.
4. **No supports on it:** blockers in the lenses and under the rims (`tools_ac/block_lens_supports.py`), then count in the G-code: 0 support lines within 1 mm.
5. **Test:** `python scripts/qa/glasses_check.py MODEL LABEL --json REPORT.json` (15 s). PASS = one of two ways:
   - A held everywhere: joined 95 % or more, free piece 3 mm or less, thinnest 1.6 mm2 or more (aim for 2.0);
   - B thick frame: thinnest 2.7 mm2 or more, free piece 7 mm or less, joined 85 % or more.
6. **Look** at yaw 0, 35, -35: same as before.
7. If it is printed already and weak: one tiny drop of gel behind each outer corner (`projects/family_four_bust/parts/pic_gel.py` = picture for the owner; the drop can be simulated first).
Parcel: soft tissue round the head first, bubble wrap not tight over the glasses.

## Never
- "As strong as the last one" without measuring; self-supporting fins; blockers alone without a join; `fragile_fix.py` without his OK; small standing pairs on pins; a front printed face down on the textured plate.

## Why the father of 2 Jan 2027 needs the gel
Steps 2 and 3 were skipped: the check only said "0 failing", because its limits (joined 70 %, 1.5 mm2) are far below the recipe. Rule `glasses` now tests the recipe limits on every figure file.
