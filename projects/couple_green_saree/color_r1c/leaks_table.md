# r1c leak table (autocheck, gate settings: island/strand/contact >= 0.5 mm2, no protect, the six gate yaws)

Coordinates: PART frame (= autocheck `at`, the turn baked in; groom turn -75, bride turn -30). "Working" = the
un-turned couple frame that `color_r1/leaks.py` prints (w = p @ R.T + [0, 0, 1]). Face-on widths from `c6_measure.py`
(local width = 2 x the largest distance from a face of that colour to another colour near the point).
Class: (a) paint error -> fixed; (b) real geometry, thin only from one view -> proposed declaration
(`declared_proposed.json`, per part in `declared_autocheck_{groom,bride}.json`); (open) needs an owner decision.

## Groom (baseline r1b `color_r1/fixed/groom.npz`: 12 leaks)

| id | kind | colours | r1b mm2 | working pos | view | object | class | r1c result | crops |
|---|---|---|---|---|---|---|---|---|---|
| g1 | strand | black->skin | 0.69 | [-0.5, 2.2, 188.5] | a+90 | hair at the right temple, silhouette | b: hair 2.54 mm wide face-on | declared `groom.hairline_temple_edge_on` (0.69) | check/s8_groom/sheet |
| g2 | strand | skin->black | 0.89 | [-11.1, -6.3, 186.9] | a+40 | left lid skin between lash and glasses rim | open: 0.33 mm wide skin strip (thin paint) | 0.89 + g3 1.00 -> one 0.60 strand; 3 crop fixes failed (ragged wedges) | work/g_G3.png |
| g3 | strand | skin->black | 1.00 | [-12.0, -5.8, 186.8] | a+40 | same lid strip | open | merged into g2 | - |
| g4 | island | white->skin | 0.54 | [-5.1, -3.5, 184.3] | a+0 | right eye white behind the glasses rim | b: eye white one piece 1.90 mm2, 1.02 mm wide | declared `groom.eye_white_behind_rim` (0.55) | - |
| g5 | strand | white->gold (now gold->white) | 1.30 | [-27.5, -14.6, 95.5] | a+180 | kurta side border at the silhouette | b: gold band 3.24 mm wide face-on | 1.30 -> 0.87 (global open + csmooth), declared `groom.kurta_border_edge_on_z95` | - |
| g6 | strand | green->gold | 0.68 | [-5.7, 10.5, 58.0] | a+90 | dhoti green past the gold border, cloth turning away | b: part of a 52.8 mm2 green piece | declared `groom.dhoti_green_past_border_z57` | - |
| g7-g12 | strand x6 | green<->gold | 0.60-1.82 | z35-38, [-12..-13.6, -2.5..-4.6] | a-90 | dhoti tongue: ragged gold border, green line in the gold crease | a | FIXED by G1, G2, G4, G5, G9 (crop open/fill/csmooth); one 0.71 strand left = the 5.7 mm wide gold border seen edge-on -> declared `groom.dhoti_tongue_gold_edge_on_z36` | edges/groom_ym90_z36.png, edges/groom_ym60_G9.png |
| g13 (new at batch 3) | island | green->gold | - (0.59) | [-17.2, -6.3, 158.7] | a-40 | green stole seen between two sculpted mala beads | b: stole 1.73 mm wide face-on, 25.8 mm2 piece | declared `groom.stole_between_mala_beads` | - |
| g14 (new at G8) | strand | green->gold | - (3.06) | [-39.1, 7.3, 47.5] | a-90 | dhoti back: green body between the gold border and the silhouette | b: no other colour within 2 mm face-on (54 mm2 in a 1 mm ball) | appeared when the stray gold stroke that cut it (paint error, G8) was filled; declared `groom.dhoti_back_green_edge_on_z47` | edges/groom_y150_G8_after.png, edges/groom_ym90_G8_side.png |
| g15 (new at G8) | strand | green->gold | - (2.71) | [-37.5, 7.3, 38.1] | a-90 | same silhouette lower down | b: 51 mm2 in a 1 mm ball | declared `groom.dhoti_back_green_edge_on_z37` | same |

Groom after r1c (`work/groom_s11.npz`, exported from `work/final/groom.npz`): 9 autocheck leaks, 8 proposed declarations, **1 undeclared: g2 lid strip
(open question)**.

## Bride (baseline r1b `color_r1/fixed/bride.npz`: 4 leaks)

| id | kind | colours | r1b mm2 | working pos | view | object | class | r1c result |
|---|---|---|---|---|---|---|---|---|
| b1 | strand | red->black | 0.70 | [14.4, -11.3, 186.1] | a-40 / a+90 | designed sindoor in the parting | b: 2.17 mm2, 0.80-0.94 mm wide along its length | b1+b2 -> one 0.74 strand; declared `bride.sindoor` |
| b2 | strand | red->black | 0.57 | [14.3, -11.3, 186.0] | | same | b | merged |
| b3 | strand | white->black | 0.61 | [11.7, -10.1, 176.9] | a+0 | her right eye white, tapered outer corner | b: one piece 1.19 mm2, 0.73 mm wide | declared `bride.eye_white_outer_corner` |
| b4 | island | white->skin | 0.54 | [11.8, -10.1, 176.9] | a+90 | same corner half hidden by the lid | b | declared (same entry) |
| b5 (new at batch 3) | strand | red->skin | - (0.56) | [26.4, -2.9, 155.9] | a-40 | red blouse between the pallu edge and her neck | b: 1.66 mm wide face-on | declared `bride.blouse_beside_pallu_edge` |

Bride after r1c (`work/bride_s4.npz`, exported from `work/final/bride.npz`): 4 autocheck leaks, all 4 proposed declarations, 0 undeclared.

## Fixed below the gate size (sweep + piece audit; every crop in `edges/`)
| spot | part | what | how |
|---|---|---|---|
| G6 x2 | groom | brow outlines sawtooth (r1b design edge) | csmooth sigma 0.8, designed faces unlocked in the brow ball only |
| G7 x2 | groom | lash notches (skin specks < 0.25 mm2 in the lash) | speck incl. protected |
| G8 | groom | stray gold stroke 0.67 mm x 3.2 mm2 on the green dhoti back | fill green (first try grow+csmooth moved 0.49 mm2 only: replaced) |
| G9 | groom | dhoti tongue side line ragged + green speck (from a-60) | speck + csmooth sigma 0.5 |
| G10 x3 | groom | 0.145 skin sliver between brow and rim (made by G6), 0.054 / 0.090 skin specks at the bridge / under the arm | speck incl. protected |
| G11 x2 | groom | 0.83 green dot between mala beads (front view), 0.65 green sliver in a white kurta crease | speck |
| B2 | bride | red tip on her hand | fill red->skin |
| B3, B4 | bride | bangle gold/green strands | open + speck + csmooth 3/4, 0/3 sigma 0.5 |
| B5 | bride | 0.10 green speck left by B4 | speck |
| B6 x3 | bride | red slivers on her arm (all CAP faces: split surface), 0.44 gold bit and 0.41 skin slit in the bangles | merge_to_neighbour (cap) / speck |
| G12 x2 | groom | hair_edge: ear-rim wiggle 0.353 (flag), hairline sawtooth 0.89 rad/mm | speck + csmooth skin/black sigma 0.5 |
| B7 x3 | bride | hair_edge: detached 0.27 mm2 black dash past her left lash tip (0.21 mm wide), back-hair notch 0.196 mm + wiggle 1.94 / 0.95 rad/mm | speck incl. protected / speck + csmooth sigma 0.5 |

## Tried and dropped (left as r1b)
| spot | why |
|---|---|
| G3 lid strip (3 tries) | open skin->black left ragged black notches on the lid; open question |
| B1 bride hem wedge | the fix made a new sliver (hem underside) |
| autocheck --fix (2 tries) | views fight: wiggle +23 %, mesh islands 13 -> 81 / 103 |
| G13 his hand cuff | no paint line there: the serrated edge is the hand's silhouette over the kurta |
| G14 mala bead half green (groom z158, next to the declared stole island) | grow + csmooth made new wedges; needs the mala by shape (C6) |
| c13 bangles by shape (dry run) | wrist-axis + groove fit merged bangles (right wrist: 4 grooves for ~7 ridges); not applied |

Full before/after of every leak: `edges/groom_leaks_before_after.png`, `edges/bride_leaks_before_after.png`.
