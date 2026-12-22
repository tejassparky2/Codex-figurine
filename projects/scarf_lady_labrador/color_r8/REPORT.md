# Scarf lady r8: her eyes (proven semi-real method) + teeth valleys

Owner on r7b: "Please see how we made eyes for previous all semi realstic models the iries should be same size on both eyes and many more",
then "Even theeth has skin color in it". Start mesh `color_r7/work/final_r7b.npz`. Result `color_r8/work/final_r8.npz`
(2,231,540 faces, same keys and dtypes as final_r7b, 0 open edges, 0 non-manifold edges, 0 zero-area faces, min face 2.6e-10 mm2).
Rebuild: `color_r8/tools/run_r8.sh` (run end to end into a scratch folder: the result is identical to final_r8.npz in every key). Only her eyes (white, iris, upper lash) and the teeth valleys changed; brows, hair, hairline, dog and
body are as in r7b. Worker time 21:32 to about 22:15 IST.

## Rows

| # | Row | State | Numbers / evidence | Script |
|---|---|---|---|---|
| 1 | Face frame measured on her mesh | DONE | mirror cost 0.420 mm (r7 frame 0.540); normal 29.95 deg from r7's. The r7 frame looked at her face 30 deg from the side, which is why r7 measured her eyes 4.85 / 3.75 mm wide. In the new frame both are about 4.6 mm. | `tools/f0_frame.py` -> `work/frame_r8.json` |
| 2 | Reset black/white in each eye zone to skin, brows kept | DONE | 18.07 mm2 reset; brow parts kept (2.80 + 0.21 mm2, rule: bottom > upper apex + 0.55 mm; e2's 0.85 mm took the lower edge of her left brow) | `tools/f3_eyes.py` |
| 3 | ONE almond = mean of both eyes, mirrored, on each eye's own corners | DONE | measured on the clay: her right W 4.59, Hu 0.90, Hl 0.23; her left W 4.65, Hu 0.605, Hl 0.255 -> design W 4.62, Hu 0.752, Hl 0.242, opening 0.995 mm. Corners measured by hand on clay / relief pictures, because `eye_opening.trace_eye` is wrong on her sculpt (support 0.97 on a cornea-sized trace, 0.83 on the other eye) | `tools/f3_eyes.py` (EYES) |
| 4 | Iris r = 0.58 x opening, same in both eyes, centred, clipped by the lids, no catchlight | DONE | r 0.577 mm by design; measured 0.580 / 0.575 | `tools/f3_eyes.py`, `tools/f5_measure.py` |
| 5 | Upper lash = 0.42 mm band outside the upper lid, ends square, nothing black under the lower lid | DONE, 1 gap | measured mean 0.409 / 0.441 mm, p95 0.46 / 0.46; black under the lower lid 0 / 0 mm2. Gap: her right eye has 0.14 mm of white without lash above it near the inner corner (a -2.68..-2.54; the lash starts 0.55 mm from the inner corner, LASH_T0 0.12) | `tools/f3_eyes.py` |
| 6 | Outer-corner tails | DONE, PARTLY CLEAN | OUT_KEEP 1.4 + a 0.6 mm tail at 22 deg past each outer corner. Her LEFT outer corner is clean. Her RIGHT outer corner still shows the sculpted comb (skin teeth with black slits under 0.4 mm) at e0 / L35 / L60 | `tools/f3_eyes.py` |
| 7 | Islands < 0.03 mm2 left by the cut | DONE | 8 islands of 0.019 mm2 and 7 of 0.001 mm2 -> surrounding colour | `color_r7/tools/islands.py` (2 boxes) |
| 8 | Stub patch made black at her right outer corner | TRIED, NOT KEPT | made a ragged black clump with skin flecks (work/zR2.jpg) | `tools/f4_stubs.py` |
| 9 | Teeth: skin valleys under her upper crowns -> white | DONE | 0.584 mm2 traced in the front view (3 pieces); on the mesh 0.33 mm2 skin -> white, all on her LEFT half (the pieces on her right half were already white); the white stops at a smooth curve through the crown tips, so it never reaches the lower lip. Lips stay skin. | `tools/t1_band.py` + `scripts/auto/retouch.py apply` (deep 0.12) |
| 9a | Teeth, tries not kept | FAILED | (a) the up-facing run under each column (deep 0.6): white points hanging on the lip at every crown junction (work/tz_t1.jpg, work/tz_diff.jpg); (b) a flood from the teeth across edges under 12-28 deg: 4-10 mm2, ran onto the outer lower lip, because her lip crease is not a sharp edge (work/tz_diff2.jpg) | `tools/t1_band.py` (old versions), `tools/t2_flood.py` |
| 10 | "Skin triangles on top of the last tooth at her left corner" | NOT FOUND | at 0 / R35 / R60 the last tooth is white up to the upper lip (work/tz_corner.jpg). The skin above it is the inside of the upper lip in the clay. Nothing changed there. | look only |

## Gates, before (final_r7b) -> after (final_r8)

| Gate | r7b | r8 |
|---|---|---|
| `scripts/qa/eye_rules.py --style semi_real` (frame_r8.json) | FAIL, 9 rows | FAIL, 6 rows |
| ... iris d L/R | 1.67 / 1.044 FAIL | 1.544 / 1.461 PASS |
| ... her right eye: iris d/W, white sides, lash cover | 0.527 FAIL, 0.49/0.93, 1.0 | 0.487 PASS, 1.12/0.66, 1.0 |
| ... her right eye lash p05 / mean | 0.236 / 0.373 FAIL | 0.214 / 0.319 FAIL (see note) |
| ... her left eye | trace UNSURE (support 0.831, W 2.73 x H 2.55, the cornea) | the same wrong trace: white sides 0, lash cover 0.14, iris d/W 0.536 |
| `scripts/qa/bare_edge.py` her head (be.sh zone) | HOLD 23 / 15.21 mm2 / 41.0 mm | HOLD 24 / 15.76 mm2 / 39.6 mm |
| open / non-manifold / zero-area | 0 / 0 / - | 0 / 0 / 0 |

eye_rules note: its trace is wrong on both of her eyes. On her right eye it finds a 3.17 mm almond (we drew 4.62 mm on the clay corners).
On her left eye it finds the cornea (W 2.73, H 2.55, support 0.831, "UNSURE"). So the lash rows measure across the wrong lid line, and
the left-eye rows (white sides 0, lash cover 0.14, iris d/W) are about its trace, not the paint. Our own measurement is below.

bare_edge note: the largest rows are at the eyes. 3.30 mm2 "skin on black clay" at her right outer corner is the sculpted comb (row 6). At
her left eye there are 1.17 mm2 "skin on white clay" at the inner corner plus 0.96 + 0.52 mm2 white / skin swaps at the upper lid. These
come from the mean almond: her left eye's own upper lid is 0.15 mm lower than the mean (Hu 0.605 vs 0.752). The brief required that
trade (one almond for both eyes).

## Our own measurement (`tools/f5_measure.py`, face frame, 100 px/mm, final_r8)

| | her right (l) | her left (r) | L - R |
|---|---|---|---|
| iris radius mm | 0.580 | 0.575 | 0.005 |
| iris centre (a, b) mm | (-4.48, -0.095) | (6.725, 0.495) | - |
| iris to the inner / outer white edge along the almond axis | 0.58 / 0.58 | 0.575 / 0.565 | 0.005 / 0.015 |
| white inner / outer of the iris, along the almond axis | 1.30 / 1.28 | 1.265 / 1.285 | 0.035 / -0.005 |
| iris centre vs almond centre on the horizontal iris row | -0.085 | -0.305 | (her left almond is tilted 5 deg, so a horizontal row cuts it unevenly. Along the almond axis it is centred, see the rows above) |
| almond W on the iris row / design W at the chord | 3.73 / 4.62 | 3.70 / 4.62 | 0.03 |
| opening H at the iris | 0.925 | 0.930 | -0.005 |
| lash p05 / mean / p95 mm | 0.00 / 0.409 / 0.46 | 0.42 / 0.441 / 0.461 | p05 from the 0.14 mm without lash (row 5); mean -0.032 |
| black under the lower lid mm2 | 0 | 0 | 0 |

Every L/R pair is within 0.05 mm except lash p05 (row 5).

## Pictures (all looked at)

- `renders/r8/checkpoint.jpg`: the design on the face-frame clay.
- `renders/r8/eyes_close.jpg`: clay | paint at 0 / L35 / R35 / L60 / R60. Irises are round, the same size and centred at 0 and +-35, and
  the lash is one even band. Her left eye looks narrower at 0 because her head is turned.
- `renders/r8/face_close.jpg`: --noclay front / L35 / R35 / L60 / R60.
- `renders/r8/compare.jpg`: the approved bust r3n groom eyes beside her eyes at 0 and +-35 (zoomed about 8 x).
- `renders/r8/mouth.jpg`: clay | paint at 0 / L35 / R35 / L60 / R60, 900x700.

## Still wrong (stated plainly)

1. Her RIGHT outer eye corner: the sculpted comb (skin teeth with thin black slits, each slit under 0.4 mm) shows at e0, L35 and L60. Both
   the OUT_KEEP 0 / stub-black try and the OUT_KEEP 0.9 try were worse. A clay fix (`scripts/auto/clay_smooth.py` on the comb) is the
   proper next step. It was not done: clay was out of scope for this round.
2. Her LEFT eye in the 8 x compare picture: the lower edge of the lash has a small step above the iris. The white sits slightly above her
   own sculpted upper lid, which is 0.15 mm lower than the mean almond (bare_edge rows above).
3. Her right eye inner corner: 0.14 mm of white without lash above it (LASH_T0).
4. Teeth: a small white flap (about 0.3 mm) at her far left mouth corner at m0 / mR35, where the band meets the corner teeth.
5. The frame's mirror plane may sit about 0.9 mm off the nose / mouth centre. This does not matter for the design, which is placed on each
   eye's own corners.
6. `eye_opening.trace_eye` (and so eye_rules) cannot trace her eyes. The corners were measured by hand (f3_eyes.py docstring).

---

# Round r8b + r8c (CHECKPOINT written 22:38 IST; final numbers below it)

Asks: (A) r8b fringe / lash step / inner corner / mouth flap, (B) "Check in every angles positions all zoomed in", (C) "Please fix all
uncolored edges uncolored places colors leaks all use all tools we have", (D) "pupil not looking right": the gaze must follow the art.
Start `work/final_r8.npz`. r8b = `work/final_r8b.npz` (`tools/run_r8b.sh`), r8c = `work/final_r8c.npz` (`tools/run_r8c.sh`, from r8b).
The final mesh is **final_r8c**; every picture in `renders/r8b/` is rendered from it.

## Rows (r8b: eyes and mouth)

| # | Row | State | Numbers / evidence | Script |
|---|---|---|---|---|
| D1 | Gaze from the art (PROVEN_METHODS C3: both irises shift the same way) | DONE | art: her right iris +0.08 W, her left +0.12 W toward image right (her left, toward the dog), vertical ~0 -> both irises +0.46 mm (0.10 x W 4.62) in +a. Measured centres: her right a -4.015 (r8 -4.475), her left 7.185 (r8 6.725). White inner / outer on the iris row: her right 1.71 / 0.95, her left 1.34 / 1.05 -> white stays on both sides. Radius 0.575 both, no catchlight. | `tools/f3_eyes.py` IRIS_DA=0.46 |
| D2 | Sculpted iris discs in the clay as the gaze? | NOT USED | the clay domes sit outward on each eye (her right ~a -5.0, her left ~7.35: they diverge), eye_rules disc support 0.60 / 0.69 (weak). So the art offsets were used. eye_rules "painted iris edge off the sculpted disc" is WARN (dome, not dish) 0.91 / 1.10 mm. | look only |
| D3 | Compare art / r8c / approved bride | DONE | `renders/r8b/compare.jpg`: both irises look to her left like the art, at 0 and +-35. | |
| A3 | Her right inner corner: lash starts AT the corner | DONE | LASH_T0 0 (r8: 0.14 mm of white without lash); width 40 % at the corner growing to full at 15 % of the lid (no blob at the corner). f5: no columns without lash on either eye, lash p05 / mean / p95 0.42 / 0.437 / 0.46 and 0.42 / 0.44 / 0.46. | `tools/f3_eyes.py` LASH_T0=0 LASH_TAPER=0.15 |
| A1a | Her right LOWER lid outer half: serrated clay teeth | DONE, fine crinkle left | clay_smooth along the lower-lid design curve (a -6.95..-4.9, r 0.30, feather 0.30, wave 1.2), every vertex of a non-skin face put back (eyeball never moves): 2997 skin vertices moved, max 0.598 mm, min face 4.3e-9 mm2. The big teeth are gone; a fine crinkle + a thin dark crease remain (geometry, also in clay; --fast render shows no paint there). | `tools/t4_lidsmooth.py` (calls `scripts/auto/clay_smooth.smooth_along`) |
| A1b | Her right OUTER corner flick (skin teeth with black slits) | DONE as one black wing | every skin face of the sculpted flick within 0.75 mm of the designed outer corner, above the corner line (b > chord - 0.03), hidden or seen -> black: 3262 faces 1.481 mm2, + crumbs < 0.06 mm2 merged. Now ONE black lash wing at 0 / L20 / L35 / L60 / R35, no skin slits (`work/tight_d2.jpg`). Its outline follows the clay comb, so it is finely serrated (0.1-0.2 mm teeth, under the nozzle). | `tools/t5_corner.py` ALLVIS=l |
| A1c | Her left outer corner | DONE | the clay has 2-3 skin knobs 0.65-1.6 mm past the corner with black flecks on them -> 680 black faces 0.527 mm2 to skin; the lash now ends in the designed 0.6 mm tail and the knobs are plain skin (`work/corner_r_d7.jpg`, before: `work/corner_r.jpg`). | `tools/t6_tipclear.py r 0.65 1.6` |
| A2 | Her left eye lash step above the iris | DONE (looks smooth) | the band is drawn along the design curve; at 0 / R20 / R35 (`work/tight_r8c.jpg`) the lower lash edge follows the almond with no step. | `tools/f3_eyes.py` |
| A4 | White flap at her far left mouth corner | DONE | teeth band capped at 0.14 mm below the crown row (HMAX): 0.14 mm2 skin -> white instead of r8's 0.33; no flap at m0 / mR35 / mR60 (`renders/r8b/mouth.jpg`). | `tools/t1_band.py ... 0.0 0.14` + `retouch.py apply` |
| A5 | Hidden black inside the eye zone (DEEPFIX) | DONE | her left 0.583 mm2 / her right 0.002 mm2 hidden black that was not designed black -> white inside the almond, skin outside. It did NOT remove the lower-lid "slits": those are geometry. | `tools/f3_eyes.py` DEEPFIX=1 |

Tried and NOT kept (r8b): `tools/t3_trim.py` (pull lid vertices in-plane to the lid curve: a 0.48 mm cliff with the sphere mask; only 74
vertices x 0.03 mm with the skin mask; the eyeball sphere fit was poor, r 1.58, residual p50 0.30); `t4_lidsmooth.py STUB=1` (a second line
across the outer-corner fin: crumpled it into spikes, `work/fast_b2s.jpg`); t5 first try with the region down to chord - 0.12 (turned the
lower-lid corner crinkle black at 0 / L20, `work/za_c1.jpg` first version); a solid wing over her LEFT corner knobs (RAD 0.75: skin knobs
poke out of the black; RAD 1.25: a 2 mm black blob with saw edges, `work/corner_r_ab.jpg`, `work/corner_r_d5.jpg`).
Straight right edge of the irises in the face-frame looks: not a bug. The disc is clipped by both lids (opening 0.89 mm, R 0.577), so
what shows is the narrow middle of the circle, whose sides are nearly vertical (0.16 mm of curve over 0.85 mm of height).

## Rows (r8c: whole-model sweep)

| # | Where | Fault | mm2 | Fixed? | Tool |
|---|---|---|---|---|---|
| S1 | scarf fold, front (-32.8, -30.7, 86.9) | grey on blue clay (spill) | 0.95 | PARTLY: now 0.54 "blue on grey" at the same fold (the edge overshoots the crease by ~0.2 mm, under the nozzle) | `bare_edge.py --fix` |
| S2 | her right forehead hair edge (-36.7, -41.6, 133.3) and (-40.1, -40.7, 133.2) | ragged black shards on skin under the hair wave | 0.74 + 0.58 | YES: shards gone; 5 chips < 0.06 mm2 merged (0.107 mm2) | `bare_edge.py --fix` + `color_r7/tools/islands.py` |
| S3 | hair end on the scarf (-55.4, -22.1, 105.2) | blue on black clay | 0.62 | YES (0.25 mm2 sliver left, 0.1 mm wide) | `bare_edge.py --fix` |
| S4 | low, by the dog (56.7, -8.2, 40.2) | cream / black swap pair | 0.54 + 0.48 | YES | `bare_edge.py --fix` |
| S5 | scarf blue / yellow by the mug (-20.5, -18.3, 93.2) | blue on yellow clay | 0.54 | PARTLY: 0.41 mm2 "yellow on blue" 0.19 mm wide left | `bare_edge.py --fix` |
| S6 | treat / tongue (30.5, -39.9, 83.7) and (31.9, -37.6, 87.2) | yellow on pink clay | 0.45 + 0.19 | YES on the block's side face; 0.42 mm2 pink notch left under the block | `bare_edge.py --fix` |
| S7 | trousers / scarf end (-67.4, 6.0, 44.5), (-55.1, -30.5, 22.4), (-40.7, -35.6, 61.5) | black/blue, black/cream, yellow/grey slivers | 0.43 + 0.25 + 0.21 | YES | `bare_edge.py --fix` |
| N1 | dog eyes (47.3, -42.2, 99.0), (45.6, -40.9, 98.7), (47.9, -41.7, 98.8), (48.0, -40.6, 96.5), (34.8, -37.9, 100.7), (34.4, -37.6, 102.8) | cream lid fold over the black eyeball (bare_edge reads the fold as eye) | 1.76 + 1.21 + 1.08 + 0.98 + 0.32 + 0.30 | NO, on purpose: the fix painted a thick black upper-lid band the art does not have (`work/find_c3.jpg` first version, f1). The dog eyes stay as approved. | tried `bare_edge.py --fix` |
| N2 | dog nose lower edge (34.6, -53.5, 89.2) | black on cream clay | 0.90 | NO: the fix notched the edge into steps (worse than the straight edge now) | tried `bare_edge.py --fix` |
| N3 | her eyes, all rows | lash shelf / mean almond trade (row 3 of r8) | 4.63 + ~4 | NO: never undo the accepted eyes; the corners were fixed above | - |
| N4 | her hairline / temples (z 126-131, both sides) | hair edge 0.2-0.5 mm off the clay crease | 0.3-1.2 each | NO: accepted hairline, not touched | - |
| N5 | MUFFIN letters on the harness | white / black specks on letter edges | 0.03-0.92 each (clay_check spill) | NO: specks 0.1-0.3 mm on 0.5 mm letter walls, under the nozzle | - |
| N6 | scarf end stripe yellow / blue (-38.2, -37.4, 53.2) | stripe edge 0.3 mm above the sewn crease (offcrease 1.18 mm) | ~0.3 | NO (designed flat stripe, under 0.4 mm) | - |
| S9 | scarf stripe edges, both hanging ends (-28.4, -19.9, 55.7), (-37.4, -20.1, 64.7), (-34.5, -21.7, 58.5) | yellow / grey edge saw-toothed by 0.2-0.3 mm, seen from the front (autocheck strands 2.83 / 1.46 / 1.28 mm2, `work/find_ac.jpg`) | ~5.6 | NO: `scripts/auto/clay_snap.py` (pairs yellow:grey, yellow:blue, grey:blue) left them ("the clay has no clear line here"); `scripts/auto/edge_cut.py` as-is (sigma 0.25 and 0.6) and with crease pinning off (`tools/t7_stripes.py`, crease_deg 181, valley_k0 0, sigma 0.4: 4.24 mm2 moved elsewhere) did not change these teeth (`work/find_ac2.jpg`, `find_ac3.jpg`, `find_ac4.jpg`). Not kept. Next: find why (the scarf triangles are 0.40 mm median here), then a per-stripe retouch line. | tried 3 tools |
| S8 | her right forehead under the hair edge (-38.4, -41.4, 132.8) | one black chip on skin (leak sheet yaw 0) | 0.138 | YES -> skin | `color_r7/tools/islands.py` |
| N7 | small rows left on the body | yellow on blue (-36.9, -26.6, 78.8) 0.13, cream on black (63.4, -11.0, 73.3) 0.19 and (-28.6, 9.9, 22.3) 0.17, blue on skin (-50.7, -35.0, 96.4) 0.12, pink on yellow (30.4, -43.4, 83.1) 0.14 | 0.12-0.19 each | NO: each under 0.2 mm wide (under the nozzle); listed | - |
| N8 | her left outer corner knobs (-23.6, -33.6, 125.7) | bare_edge now reads the 2-3 skin knobs past the corner as "skin on black clay" (the comb goes on) | 1.79 | NO, on purpose: painting them black makes a 2 mm black blob (row A1c) | - |

colour_cleanup.py / cleanup.json: this job has no cleanup.json (searched the job folder), so it was not run; its speck job was done by
`islands.py` in the boxes above. Autocheck: the job's gates are bare_edge + clay_check + leak_sheet (as in r7 / r8).

## Gates, final_r8 -> final_r8b (before the sweep) -> final_r8c (final)

| Gate | r8 | r8b | r8c (final) |
|---|---|---|---|
| open / non-manifold / zero-area faces | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 (2,234,260 faces, min 2.6e-10 mm2; same keys and dtypes as r7b) |
| bare_edge her head (be.sh zone) | HOLD 24 / 15.76 mm2 / 39.6 mm | HOLD 38 / 20.44 / 68.7 | HOLD 36 / 19.08 / 60.6 |
| ... biggest row: strip round her right eye (lash shelf vs designed lash) | 3.30 mm2, 6.0 mm | 4.70 mm2, 15.2 mm | 3.52 mm2, 6.7 mm |
| bare_edge dog head | - | HOLD 10 / 7.64 | HOLD 9 / 7.43 (dog eyes / nose kept on purpose, rows N1 N2) |
| bare_edge whole model | - | HOLD 54 / 30.34 / 90.8 | HOLD 49 / 27.26 / 83.6 |
| ... rows outside her face, not dog eyes / nose | - | 10 rows, 4.67 mm2 | 9 rows, 2.38 mm2, each <= 0.54 mm2 |
| eye_rules --style semi_real (frame_r8.json) | FAIL 6 rows | FAIL 12 rows | FAIL 12 rows |
| clay_check whole model (exit 2 = HOLD) | - | HOLD: spill 6.59 mm2 (33), off-crease 11.8 mm (9), uncoloured 0.37 mm2 (2) | HOLD: spill 6.52 mm2 (32), off-crease 11.7 mm (9), uncoloured 0.37 mm2 (2). Biggest: the MUFFIN letter edges (spill 0.03-0.92 each), her hairline / temples (off-crease 0.9-3.4 mm), the scarf end stripe (N6). |
| autocheck.py --kinds island,strand (report only, 1 round) | - | - | 345 findings over the overlapping views = 211 places: islands 38 her head (4.1 mm2), 17 dog head (1.1), 38 body (2.4); strands 52 her head (12.3), 14 dog head (3.1), 52 body (17.3). The big body strands are the scarf stripe edges (S9) and the MUFFIN letter walls (N5); her head strands are the lash shelf rows (N3). |
| leak_sheet her / dog / body | - | looked | looked (`color_r8/look/leak_r8c/`) |

eye_rules note: its trace is still wrong on both eyes, and the gaze shift makes it worse. On her right eye it now joins the iris with the
upper lash into one black region (it reports iris d 2.65 mm, white sides 0 / 0.02 mm; we drew a 1.15 mm iris and measure 1.71 / 0.95 mm of
white). On her left eye it still traces the cornea (W 2.73). Our own measurement below and the pictures are the check.

## Our own measurement, final_r8c (`tools/f5_measure.py`, face frame, 100 px/mm)

| | her right (l) | her left (r) | L - R |
|---|---|---|---|
| iris radius mm | 0.575 | 0.575 | 0.000 |
| iris centre (a, b) mm | (-4.015, -0.115) | (7.185, 0.535) | both +0.46 from r8 (gaze) |
| white left / right of the iris on the iris row mm | 1.71 / 0.95 | 1.34 / 1.05 | white on both sides of both irises |
| white inner / outer along the almond axis mm | 0.90 / 1.80 | 1.725 / 0.825 | each eye has LESS white on its side toward her left = same gaze |
| opening H at the iris mm | 0.885 | 0.89 | -0.005 |
| lash p05 / mean / p95 mm | 0.42 / 0.437 / 0.46 | 0.42 / 0.44 / 0.46 | 0 / -0.003 / 0 |
| columns without lash | none | none | r8 had 0.14 mm at her right inner corner |
| black under the lower lid mm2 | 0 | 0 | 0 |

## Pictures (all rendered from final_r8c and looked at)

- `renders/r8b/compare.jpg`: approved art eyes | r8c at 0 / L35 / R35 | approved bust r3n bride. Both irises look to her left (toward the
  dog) as in the art; white on both sides; no catchlight.
- `renders/r8b/eyes_close.jpg` (clay | paint, 0 / L35 / R35 / L60 / R60), `renders/r8b/face_close.jpg` (--noclay), `renders/r8b/mouth.jpg`.
- `renders/r8b/zoom_all.jpg`: each eye (6.4 x 6.4 mm box) paint + clay and the mouth paint, at yaw 0 / +-20 / +-35 / +-60 / +-90 (elev 7)
  and elev +25 / -25 at yaw 0 / +-35: 75 tiles, every tile looked at (as three crops, `work/zaf_0..2.jpg`).
- `color_r8/look/leak_r8c/` (her, dog, whole body; clay | paint; front, +-35, +-60, above, below, back), `color_r8/look/be_r8c_*.jpg`
  (bare_edge sheets), `color_r8/look/clay_r8c_whole/` (clay_check views).
- Working pictures: `work/tight_r8c.jpg`, `work/tight_d2.jpg`, `work/corner_r_ab.jpg`, `work/corner_r_d5.jpg`, `work/corner_r_d7.jpg`,
  `work/za_eL_ab.jpg`, `work/find_r8b.jpg`, `work/find_c3.jpg`, `work/find_head.jpg`, `work/find_cc.jpg`, `work/hair_ab.jpg`.

## zoom_all, tile by tile: what can still be seen (stated plainly)

- Mouth, all 15 tiles: teeth white to the lips, no skin in the valleys, no flap at either corner. Nothing to list.
- Her RIGHT eye outer corner, tiles 0 e7, L20 e7, L35 e7, L60 e7, L90 e7, 0 e25, L35 e25: one black lash wing now (no skin slits), but
  its outline is serrated (the clay comb teeth, 0.1-0.2 mm) and at 0 e7 / 0 e25 there is a small skin notch where the designed lash meets
  the wing. From below (0 e-25, R35 e-25) the wing's underside shows ragged black edges.
- Her RIGHT eye lower lid, 0 e-25 / L35 e-25: a thin dark line along the lower lid. It is in the clay row too (a gap between eyeball and
  lid), not paint.
- Her LEFT eye outer corner: from the front clean (lash ends in the tail, the knobs are skin). From below (0 e-25, L35 e-25) the tail end
  still shows a few serrated black points (the comb), and from above at yaw 35 elev 40 (leak sheet) a few black points under the brow tail.
- Her LEFT eye, R90 e7: the skin knobs past the corner can be seen as small bumps (clay, plain skin).
- Final zoom_all on final_r8c (`work/zaf_final_0..2.jpg`, looked at 22:54): the outer-corner faults are CLAY FINS, seen in the clay rows
  too: her right outer corner at 0 e-25 / L35 e-25 / R35 e-25 / R60 e7 (thin spikes ~0.5 mm long, a few px = well under 0.1 mm thick at
  this scale, estimate from the picture, not measured), her left outer corner at 0 e-25 / L35 e-25 / R90 e7. The paint on them is black,
  so from below and from the far side the wing outline reads as a ragged tuft. Her left lower lid has a knobbly comb in the clay (R60, R90,
  0 e-25): skin on skin, so it shows only as bumps. Smoothing across the fin crumpled it into spikes (r8b, `t4_lidsmooth STUB=1`).
- Irises: the +a side of each iris looks straight in the tight looks. Not a fault: the disc is clipped by both lids, so only its nearly
  vertical middle shows.
- Hairline: one more black chip under the hair edge seen at yaw -35 (leak sheet her_0, about 0.3 mm) and a few 0.1-0.2 mm points;
  the hairline is the accepted one and was not redrawn.

## Still wrong / open (stated plainly)

1. Her right outer corner wing: serrated outline + small skin notch at 0 / 0 e25. The proper fix is the proven clay row for lash combs
   (`couple_bust_glasses_saree/color_r3m/tools/m1_membrane.py` + `m2_band.py`, READ_FIRST_TOOLS sec. 2). It is written for the bust's
   upper-lid comb (its own m0 frame and shelf finder), so it needs a port to this face frame and to an OUTER-corner / lower-lid comb:
   not possible inside this time box. The paint-only answer (one black wing) is what ships in r8c.
2. Dog eyes and nose (bare_edge 6.55 mm2): left as approved, on purpose (the fix added a black lid band / steps).
3. bare_edge her head is still HOLD 19.08 mm2: eye rows (mean almond trade, row 3 of r8) and the accepted hairline. eye_rules FAIL is
   about its own wrong trace (see the note).
4. Small body rows (2.38 mm2 total, each <= 0.54 mm2, most <= 0.2 mm wide) listed in N7 / S1 / S5 / S6.
5. The approved art shows brown irises; we print black (owner rule for printed eyes). Not changed.
6. Scarf stripe edges (S9): 0.2-0.3 mm saw teeth on the yellow / grey / blue edges of both hanging ends, seen in zoomed pictures from the
   front. Three edge tools did not move them; not fixed. At 0.2-0.3 mm they are under the 0.4 mm nozzle (owner rule: print resolution
   is the bar), so they should not print as teeth, but this is not proven by a slice.

Housekeeping: the four scarf edge_cut trial meshes (`work/h1..h4.npz`, made 22:50-22:51, not kept, h1 = final_r8c unchanged) were deleted;
`tools/t7_stripes.py` and the commands in row S9 remake them. `color_r8/work` holds 2.9 GB of round meshes and the C: drive is at 96 %:
`scripts/npz_store.py pack` was NOT run (its store lives outside the job folder; left to the coordinator).

Final mesh for the next step: `color_r8/work/final_r8c.npz` (chain: `tools/run_r8b.sh` then `tools/run_r8c.sh`).

# Round r8d (from final_r8c; started 22:55 IST; time box 65 min incl. +20 for the iris)

## I. Iris size and place (owner: "What is that iris why that small please compare with art and other semi realistic model";
## then he circled the CLAY of both eyes: "It had right" = the sculpt HAS an iris disc on each eyeball)

Same lesson as the couple bust bride 2026-12-16: the paint must follow the sculpted iris discs. r8 / r8b / r8c drew the iris from a rule
(R = 0.58 x opening) and missed the discs: too small (d/W 0.25) and 0.25 mm too low.

Measured iris diameter / eye width (art pixels read on `work/art_eyes_grid.jpg`, 2x zoom, 20 px grid):

| Source | eye width | iris d | d / W |
|---|---|---|---|
| art, her right eye (image left) | 375-382 px (outer corner x 140-145, inner x 515-520) | 133-135 px (x 292-426) | 0.35 |
| art, her left eye (image right) | 333 px (inner (842, 205), outer (1147, 70)) | 130 px (x 966-1096) | 0.39 |
| approved bust r3n groom eye0 / eye1, yaw 0 (`couple_bust_glasses_saree/color_r3n/renders/eyes.jpg`) | 312 / 295 px | 148 / 145 px | 0.47 / 0.49 |
| approved bust r3n bride (only yaw 47-97 tiles: foreshortened) | - | - | ~0.5, not reliable |
| `scripts/qa/eye_rules.py --style semi_real` rule | | | 0.40-0.50 |
| r8 / r8b / r8c (ours) | 4.62 mm | 1.15 mm (r 0.577) | **0.25** |
| **r8d (on the sculpted disc)** | 4.62 mm | **1.84 mm (r 0.92)** | **0.40** |

The sculpted disc (`tools/t10_disc.py`; sphere fitted to the eyeball pixels of a 100 px/mm face-frame height map, robust refit;
residual = height above the sphere): each eyeball has a FLATTENED round bowl 0.35-0.37 mm below the ball, with a soft raised rim.
Pictures: `color_r8/look/disc_r8d_paint/disc_both.jpg` (clay | residual | curvature per eye; red = half-depth rim fit, green = the
painted iris), `look/disc_r8d_f0.4|0.5|0.6/` (rim fits at 40 / 50 / 60 % depth: centre moves <= 0.02 mm).

| | her right eye (l) | her left eye (r) |
|---|---|---|
| eyeball sphere r / residual p05..p95 (mm) | 2.77 / -0.32..+0.43 | 4.18 / -0.28..+0.15 (the two balls are sculpted differently) |
| disc centre (a, b), face frame | (-3.995, 0.128) | (7.303, 0.681) |
| old r8c iris centre | (-4.015, -0.144) | (7.185, 0.462) |
| bowl depth (floor) | 0.368 mm | 0.347 mm |
| bowl back at ball level (resid 0) at r | 0.84 mm | 0.78 mm |
| rim crest at r | 1.10-1.15 mm | 0.90-0.95 mm |
| half-depth rim fit r | 0.53 | 0.54 |
| disc offset from the almond centre (gaze) | +0.48 mm = +0.10 W toward her left | +0.58 mm = +0.13 W toward her left |
| art offset (same grid) | +0.08 W | +0.11 W |

Painted radius: 0.92 in BOTH eyes = the mean over the two eyes of the middle of the bowl wall (ball-level crossing .. rim crest:
l 0.97, r 0.86). It agrees with the art (0.39 -> r 0.90) and is the low end of the semi_real rule (0.40). The disc centres agree with
the art gaze (toward her left = the dog, slightly up under the upper lid: the iris is clipped by the upper lid and touches the lower lid).

| Row | What | Result | Tool / evidence |
|---|---|---|---|
| I1 | trial: iris r 0.90 at the old design centre | made, NOT kept (centre 0.25 mm below the disc) | `t9_iris.py final_r8c i1 0.90` -> `work/i1.npz`, `i2.npz`; r 0.92 trial `i1_r092`, `i2_r092` |
| I2 | iris = circle r 0.92 at each SCULPTED disc centre, true circle in the face frame (round at 0), conforming cut along it, only black / white inside the designed almond changed (skin, lash, tail, lids untouched) | DONE: white -> black 0.615 (her right) / 0.706 mm2 (her left); 0 open / 0 non-manifold | `DISC=look/disc_r8d_f0.5/disc.json tools/t9_iris.py final_r8c.npz j1.npz 0.92` + `r5b_final.py` -> `work/j2.npz` |
| I3 | checkpoint pictures | DONE 23:03 | `renders/r8d/iris_checkpoint.jpg` (art | r8d 0 / L35 / R35 | r8c old irises | r3n bride; `tools/cmp_pic.py`), `renders/r8d/iris_clay_paint.jpg` (clay | paint at 0, each eye) |

Looked at: the iris now sits on the flattened disc seen in the clay, is 1.6x wider than r8c, clipped by the upper lid and touching the
lower lid; her right eye shows white on both sides (more on the outer side), her left eye white mainly on the inner side, as the art.

## I-b. Disc direction check (coordinator point 1, reviewer: "r8 D2 measured the domes diverging")
`renders/r8d/disc_fit.jpg` = clay | residual to the fitted eyeball sphere, both eyes, red = half-depth rim fit, green = painted r 0.92.
Both discs are DISHES (the same polarity: a bowl 0.37 / 0.35 mm below the sphere), the same size, and both sit on the +a side of their
almond = toward her left = toward the dog (+0.48 / +0.58 mm). The r8 D2 "domes at -5.0 / 7.35" were the cornea bulge, not the disc; not used.
Rim edges row by row (face frame b, edges of the bowl at half depth | at the sphere level), a few rows:

| b | her right eye (l) half depth | at sphere level | b | her left eye (r) half depth | at sphere level |
|---|---|---|---|---|---|
| 0.34 | -4.44 .. -3.56 (0.87) | -4.92 .. -3.34 (1.57) | 0.72 | 6.98 .. 7.82 (0.84) | 5.48 .. 8.18 (2.69, runs into the inner hollow) |
| 0.14 | -4.53 .. -3.44 (1.08) | -4.86 .. -3.18 (1.68) | 0.62 | 6.80 .. 7.86 (1.06) | 5.42 .. 8.14 (2.73, same) |
| -0.06 | -4.50 .. -3.50 (1.01) | -4.84 .. -3.22 (1.63) | 0.47 | 6.82 .. 7.80 (0.98) | 6.58 .. 8.09 (1.50) |
| -0.26 | -4.39 .. -3.66 (0.73) | -4.78 .. -3.32 (1.47) | 0.27 | 6.92 .. 7.60 (0.68) | 6.64 .. 7.96 (1.32) |
Widest half-depth row 1.08 / 1.06 mm (r 0.54 / 0.53), sphere-level 1.68 / ~1.6 mm (r 0.84 / 0.80): same radius within 0.04 mm.
The rows above b 0.44 (l) and 0.77 (r) are under the upper lid (the iris is clipped there).

## M. Outer corners, lower lids, almond (coordinator points 4-8)
Chain (`tools/run_r8d.sh`): j2 -> t14 crossings of the Tripo clay -> `t8_membrane.py` (+ crossing seeds, stop-before-crossing) ->
`t15_unx.py` -> `t11_tail.py` with TAIL=0 -> `t12_rim.py` -> `t15_unx.py` -> `t13_almond.py` (her right eye) -> `final_r8d.npz`.

| Row | What | Done? | Numbers | Tool |
|---|---|---|---|---|
| M1 | outer-corner clay fins -> membrane (port of bust `m1_membrane.py`; thin test along the normal AND along the face front, eyeball masked by the disc iris + white) | DONE | her right: 2825 fin faces (+92 front test, +32 faces that already cross each other), patch 4611 faces 3.14 -> 1.33 mm2, 1880 vertices moved, median 0.10 / max 0.52 mm; her left: 1401 fin faces (+486 front), patch 2665 faces 1.99 -> 1.50 mm2, 1071 vertices, median 0.06 / max 0.32 mm. Eyeball vertices moved 0 (5412 white-face vertices of r8c all at the same place in r8d). Zero-area 0. | `tools/t8_membrane.py`, `tools/t14_selfx.py` |
| M2 | lash end at both outer corners = the accepted designed lash band carried into the corner (conforming cut along its SDF), NO tail / flick; old black wing outside the band -> skin | DONE | black -> skin: her right 1.216 mm2, her left 0.845 mm2 (incl. 0.23 mm2 of the old tuft at a 10.6, just past her left corner); band black kept 0.56 / 0.41 mm2 | `tools/t11_tail.py` TAIL=0 |
| M2b | m2_band.py itself (geodesic band) | NOT ported as code | the r8b band is already one designed 0.42 mm band and was accepted ("do not touch the lash band"); m2_band would redraw the whole band. The corner uses the same band field, so it is one band end to end. | - |
| M3 | no flick on women unless the art has one (point 5) | DONE | art checked (`work/art_eyes.jpg`): her upper-lid line ends along the lid, no wing; the r8 0.6 mm tail at 22 deg is removed in both eyes | t11 TAIL=0 |
| M4 | lower lids: crinkle / comb + the dark slit seen from below (point 6, port of bust `color_r3n/tools/n2_rim.py`, biharmonic + 0.15 Laplace, 1.25 mm, same triangles) | DONE | her right: 477 seed vertices, 6124 moved, p50 0.12 / p95 0.29 / max 0.46 mm; her left: 354 seeds, 3591 moved, 0.15 / 0.29 / 0.44 mm; eyeball 0; zero-area 0. Her right lower-lid slit seen from below is CLOSED (`renders/r8d/clay_before_after.jpg`, rows 0 e-25 / R35 e-25 / L35 e-25); her left lower-lid crinkle is smooth; the lid crease below both eyes is kept. | `tools/t12_rim.py` |
| M5 | no eyelid self-crossing (point 7) | PARTLY | The Tripo clay at her right outer corner (a -7.4..-7.0, b -0.5..0) already crossed itself: 220 face pairs in j2. After the membrane 168 pairs; after the rim fill the new crossings it made (inner corners a -2 / 5, her left outer corner a 9-10; 38 + 2 faces) were undone by `t15_unx.py` (moved vertices eased back to their old place near each new crossing): 0 NEW crossings left; 72 crossing faces remain, all at the old Tripo spot at her right outer corner. Sharp folds (>120 deg) in the moved faces 392 -> 135 (membrane), 208 -> 118 (rim). | `tools/t14_selfx.py`, `tools/t15_unx.py` |
| M6 | white = each eye's whole sculpted almond (point 8) | DONE her right eye; her left eye tried and DROPPED | her right: skin faces on the eyeball sphere joined to the white -> white 0.156 mm2 (+0.004 iris); skin left on the eyeball 0.003 mm2. Her left: +0.31 mm2 white made a jagged white edge next to the iris on the outer side at 0 e7 / 0 e-25 / R35 e-25 (`work/za_t13_cmp.jpg`), so not kept; her left sphere fit is poor (r 4.18 mm vs 2.77), the test also counts 0.93 mm2 of lash black as "on the eyeball" there. | `tools/t13_almond.py` (ONLY=l) |
| M7 | her right outer corner seen from below and the lower-lid corner crack | NOT FIXED | a ragged dark chunk under the lash end at 0 / R35 / L35 e-25 and a thin dark crack along the lower-lid outer corner at 0 / L20 / L35 / L60 / L90 e7 and L35 e25: both are in the CLAY (the 72 crossing faces of the Tripo corner), smaller than r8c but still visible. Size: crack ~1.0 x 0.05-0.1 mm; chunk ~0.5 x 0.3 mm. | needs a clay rebuild of that corner (cut the crossing piece out and re-close), not paint |

## Own measurement, final_r8d (`tools/f5_measure.py` with DISC=..., IRIS_R=0.92; eye_rules traces are wrong here, FACE_LESSONS E10)
| | her right eye (l) | her left eye (r) | rule |
|---|---|---|---|
| iris d | 1.84 | 1.84 | same both |
| eye W (corner chord) | 4.59 | 4.67 | |
| d / W | 0.401 | 0.394 | 0.40-0.50 (art 0.35 / 0.39) |
| iris hidden under the upper lid | 11.3 % | 8.7 % | >= 10 % (her left is 1.3 % short: the disc sits that high on the clay) |
| hidden under the lower lid | 5.1 % | 8.1 % | |
| white above the iris | 0.001 mm2 | 0.0013 mm2 | <= 0.02 |
| white beside the iris (widest row) inner / outer | 0.98 / 2.04 mm | 2.26 / 0.81 mm | >= 0.2 both sides |
| lash p05 / mean | 0.42 / 0.43 | 0.42 / 0.43 | >= 0.38 |
| black under the lower lid | 0 | 0 | 0 |
Same-scale picture next to the art: `renders/r8d/compare_same_scale.jpg` (eye spacing matched): the irises read the same size as the art's,
not a flat bar; her right eye white on both sides, her left eye mostly inner, as the art.

## Gates, final_r8c -> final_r8d
| Gate | r8c | r8d |
|---|---|---|
| bare_edge her (zone) | HOLD 36 / 19.08 mm2 / 60.6 mm | HOLD 26 / 14.90 mm2 / 47.7 mm (eye-zone findings 18 -> 12) |
| lash_shelf (front, +-30, hero 0,-1,0, below 0,-0.9,-0.42) | FAIL worst 0.25 mm2 | PASS worst 0.081 mm2 |
| eye_rules semi_real | FAIL 12 rows (wrong trace) | FAIL 9 rows, same wrong trace (her left W read 1.89 mm, real 4.67): own table above instead |
| clay_check, box her head | HOLD uncoloured 0.54 (2), spill 2.13 (12), offcrease 11.13 (8) | HOLD uncoloured 1.18 (4), spill 2.00 (12), offcrease 11.13 (8); none inside the eyes (nearest: her left brow b 1.8-3.8, unchanged). The 2 extra uncoloured (0.34 + 0.31) sit at the box's bottom edge z ~99.5 (mug / hand), where labels and vertices are identical to r8c: a box-edge artefact, not a change |
| leak_sheet her | sheets | `look/leak_r8d/her_0.jpg`, `her_1.jpg`, looked at |
| open / non-manifold / zero-area | 0 / 0 / 0 | 0 / 0 / 0 (2,235,816 faces) |
| changed outside the eyes | - | brows, hairline, mouth, rest of face: 0 mm2 labels, 0 vertices (only change past the eye ellipses = the 0.23 mm2 old tuft at her left corner, row M2) |

## Pictures (final_r8d, all looked at)
`renders/r8d/`: eyes_close.jpg, face_close.jpg (--noclay), compare.jpg (art | r8d 0 / L35 / R35 | r3n bride), compare_same_scale.jpg,
zoom_all.jpg (75 tiles), disc_fit.jpg, clay_before_after.jpg, iris_checkpoint.jpg, iris_clay_paint.jpg.
zoom_all, faulty tiles stated plainly: her right eye outer corner = crack line (0 / L20 / R20 / L35 / L60 / L90 e7, L35 e25) and dark chunk
from below (0 / L35 / R35 e-25, R60 e7: crumpled clay); her left eye L20 e7 = the lash end shows a small black tab past the lid in profile;
her left eye R60 / R90 e7 = the eyeball bevel step (as r8c). Mouth: all 15 tiles unchanged. Hairline: the 0.3 mm black chip under the hair at
yaw -35 (leak sheet her_0, top-left of the forehead) is still there, unchanged (outside this round's items).

## Trial meshes kept (keep-all-rounds)
`work/`: i1, i2, i1_r092, i2_r092, j1, j2, k1-k12, k9f (first r8d final with the 0.6 mm tail), m7-m12 (no crossing seeds), n7, n7u, n10-n13,
n13f (almond on both eyes), n13l, n13lf_final_prev, p10-p13lf (= final), x_j2.npy (crossing faces of the Tripo clay).

## Circle log (for the coordinator: docs/ is outside my folder)
Same lesson as the couple bust bride 2026-12-16: the scarf lady's clay HAS an iris disc in both eyes (dish 0.35 mm deep, r ~0.8 mm at the
sphere level, both toward the dog); the paint must follow the sculpted discs. r8c painted r 0.58 at a designed centre 0.25 mm low.

# Round r8e (from final_r8d; 23:36-24:00 IST; Opus only) + owner circles on r8d compare_same_scale (2026-12-21, 4 circles, no words)
Owner picture: `docs/owner_circles_local_scarf_r8d_eyes_2026-12-21.jpg`. Circles: (a) her right outer corner, (b) her right lower lid under
the iris and outward, (c) her left inner corner, (d) her left lower lid under the iris. Target (art): one clean smooth lower-lid curve
corner to corner, crisp edge, no grey / white sliver, a clean pointed white inner corner, the lash starting cleanly.
Chain: `tools/run_r8e.sh` -> `work/final_r8e.npz` (2,239,458 faces; open / non-manifold / zero-area 0 / 0 / 0).

| Row | Item | Done? | Numbers | Tool |
|---|---|---|---|---|
| E1 | (a) + coordinator 1: her right outer corner clay | DONE | 90 crossing faces (92 pairs) found in the corner region; patch = them + a 0.6 mm ring = 6369 faces, one disc (Euler 1, one loop of 225 vertices); deleted and refilled: constrained triangulation in the loop's plane (ear clipping + point insertion with Lawson flips that never flip a loop edge; every loop edge kept), 3447 inner points, 7117 new faces, lifted by a biharmonic fill (loop + one outer ring fixed). AFTER: 0 crossing faces in the region; eyeball faces deleted 0; r8d white-face vertices moved 0 of 5147; zero-area 0. A 0.3 mm ring was tried first (`work/q1..q5f`): 5 crossing faces left, so not kept. | `tools/t16_fill.py` |
| E2 | corner paint: skin, lash band ending at the corner | DONE | band repainted with the conforming cut along the designed band (TAIL=0): skin->black 0.46 mm2 (the band end on the new clay), black->skin 0.001 | `tools/t11_tail.py` ONLY=l |
| E3 | (b) + (d): ONE smooth lower-lid curve per eye | DONE | lid margin per column = the first face below the iris centre whose normal turns up (the lid-rim top), outside the iris dish; used where it agrees with the painted edge within 0.15 mm (her right 293 / 345 columns, her left 198 / 349), else the painted edge; one pinned curve per eye (straight corner line + t(1-t) * cubic, 3 robust refits): residual to the margin p50 / p90 = 0.053 / 0.137 mm (her right), 0.028 / 0.088 mm (her left). Conforming cut along it (386 / 288 cuts); below it white (and iris) -> skin 0.268 / 0.133 mm2; skin just above it on the eye -> white 0.205 / 0.062 mm2. Face-frame picture: the white / iris now ends on the curve (`work/ff_lowlid.jpg`). | `tools/t17_lowlid.py` |
| E4 | (c) her left inner corner | DONE (small) | lash black off the corner tip -> skin 0.061 mm2 (within 0.3 mm of the corner, outside the almond); black inside the almond -> white 0.0002 mm2 | `tools/t18_inner.py` |
| E5 | coordinator 2: her left eye L20 e7 black tab | PARTLY | band end squared at a = 8.99 (conforming cut, 184 cuts, black -> skin 0.272 mm2) + black on the thin clay blade at the lash end -> skin 0.007 mm2. The flag is gone; a thin black edge of the band end still shows at L20 (`work/tab_cmp.jpg`). | `tools/t19_fixes.py` |
| E6 | coordinator 3: the 0.3 mm black chip under the hair at yaw -35 | NOT CHANGED | the tooth search (black minus its 0.2 mm opening, pieces < 0.4 mm2 touching skin) found no piece at the two places tried ((-39, -41, 132.5) r 3 and the bare_edge spill (-40.3, -40.5, 132.9) r 1.5). The yaw -35 render of that hairline (`work/chip_cmp.jpg`) shows only a ~0.1 mm dark notch where a hair strand root meets the skin. Left as it is. | `tools/t19_fixes.py` |

Before | after per circle at yaw 0, the same scale as compare_same_scale (x2 crops): `renders/r8e/circles_before_after.jpg`.
- (a) the ragged black chunk and the crumpled clay are gone; the band ends in one clean taper at the corner.
- (b) the white's lower edge is one smooth curve; a thin skin line with a white hairline under it still shows under the outer half at
  this camera (about 0.1 mm, below the 0.4 mm nozzle), where the lid rim is crumpled.
- (c) the black tip is off the corner; the corner tip is now skin, the white point starts just inside it.
- (d) the white / iris lower edge under the iris is one smooth curve; no sliver.

## Gates, final_r8d -> final_r8e
| Gate | r8d | r8e |
|---|---|---|
| bare_edge her | HOLD 26 / 14.90 mm2 (eye zones 12 / 7.38 mm2) | HOLD 22 / 13.54 mm2 (eye zones 8 / 6.00 mm2) |
| lash_shelf | PASS 0.081 | PASS 0.06 |
| clay_check box her head | HOLD uncoloured 1.18 (4), spill 2.00 (12), offcrease 11.13 (8) | HOLD uncoloured 2.16 (5), spill 2.11 (14), offcrease 12.28 (9). New items: 1 in the eyes (spill 0.05 mm2 at her right inner corner, a -2.94); the others sit where labels and vertices are identical to r8d (box bottom z 101, a 16.5, a -10.8): detector / box-edge artefacts |
| self-crossing at her right outer corner | 72 faces | 0 |
| changed outside the eyes | - | 0 mm2 labels, 0 vertices; brows unchanged (only 0.05 mm2 of faces re-cut, same colour, near her left outer corner) |

## zoom_all (75 tiles, `renders/r8e/zoom_all.jpg`), what still shows
- her right outer corner: front 0 / L20 / L35 e7: a thin black line where the band end runs into the corner (cleaner than r8d);
  L60 / L90 e7: a small crack notch in the clay just outside the filled patch; R35 e-25: the band end is a small black wedge (no ragged chunk).
- her left eye: L20 e7: thin black edge at the lash end; R60 / R90 e7: the eyeball bevel step (as r8d).
- mouth: unchanged.
Other pictures: `renders/r8e/eyes_close.jpg`, `face_close.jpg` (--noclay), `compare_same_scale.jpg`.

Kept: `work/q1..q5f`, `q5f_final_try.npz`, `s1..s5f`; trial pictures `work/cz_*.jpg`, `za_q2s.jpg`, `za_s5s.jpg`, `wf_q4f.png`, `ff_lowlid.jpg`.

# Round r8f (from final_r8e; 00:04-00:32 IST 2026-12-21; Opus only)
Owner on r8e: "Clearly visible uncolored edges jagged lines why are you not catching it". Circles (`docs/owner_circles_local_scarf_r8e_lefteye_2026-12-21.jpg`,
`..._righteye_...`): (1) her left brow top edge, (2) her left brow inner end / lash start, (3) her left eye inner corner, (4) her right brow inner end
(sculpted tail past the black), (5) her right eye outer corner thin black line.  Chain: `tools/run_r8f.sh` -> `work/final_r8f.npz` (open / non-manifold 0 / 0).

| Row | Item | Done? | Numbers | Tool |
|---|---|---|---|---|
| F1 | brows = the whole sculpted pad, both brows, ends, top and bottom (circles 1, 2, 4) | DONE | watershed on the clay's concave crease between the brow core and a ring 0.9 mm out (the method of s_brows2 / r5_brows, face frame 50 px/mm): pad her right 9.93 mm2 (was 8.12), her left 8.58 (was 6.45); outline on the foot crease (`work/brow_dbg.jpg`), conforming cut, faces within 0.45 mm of the front surface. Then csmooth sigma 0.2 on both outlines (r5_bsmooth). The relief (thin-plate) variant over-grew to 16 / 12 mm2 (not kept); a rerun of r5_brows broke the brows (`work/zb_cmp.jpg`, not kept). | `tools/t20_brows.py` MODE=ws, `color_r5/tools/r5_bsmooth.py --sig .2` |
| F2 | brow lower edges seen from below | DONE | the pad growth below the r8e lower edge (a broken black line from e-25) went back to skin, except 0.8 mm at each inner end (circled): 1.29 mm2 | `tools/t22_browlow.py` ENDS=0.8 |
| F3 | a black spike csmooth made on her right brow top (a -5.0, b 3.5) | DONE | its 8 faces (0.08 mm2) back to skin (csmooth-added black clusters listed, this one reverted) | inline, logged in `run_r8f.sh` |
| F4 | her right outer corner thin black line (circle 5) | DONE | bare_edge row "black on skin clay" at a -6.65 b -0.13 (0.60 mm2) fixed (cut along the fold); the white sliver on the rim there (0.19 mm2) too | `scripts/qa/bare_edge.py --fix` |
| F5 | her left inner corner (circle 3) | DONE (small) | skin nub at the white tip -> white 0.062 mm2; the lash start is not thickened | `tools/t18_inner.py` NUB=0.45 |
| F6 | every other face row of bare_edge (hairline, temples, parting, brow ends) | DONE | fixed with `--fix` in two passes (rows listed below) | `scripts/qa/bare_edge.py --fix --fix-only` |
| F7 | specks around the brows | DONE | 8-30 one-face islands merged (0.003-0.03 mm2) | `color_r7/tools/islands.py --fix` |

## bare_edge on her FACE box (-46,-20,-50,-26,112,138), before | after
Before (final_r8e): HOLD 16 rows, 11.22 mm2 (`work/be_f0.json`):
0 her right upper lid skin on black clay 3.60 | 1 her left forehead hairline black on skin 1.16 | 2 her left temple hair 1.08 | 3 her left temple 0.88 |
4 parting skin on black 0.69 | 5 her right forehead hairline 0.60 | 6 her right outer corner black on skin 0.60 | 7 her left inner corner white on black 0.45 |
8 her left brow inner end skin on black 0.36 | 9 parting black on skin 0.35 | 10 her left upper lid skin on black 0.32 | 11 her right ear/temple 0.32 |
12 parting skin on black 0.25 | 13 her right inner corner white on black 0.23 | 14 forehead hairline 0.16 | 15 her right temple 0.15.
After (final_r8f): HOLD 4 rows, 4.98 mm2, ALL on the eyes; each one was tried with `--fix` and made the eye wrong, so it is listed, not fixed:

| row | where | mm2 | what `--fix` did when tried | evidence |
|---|---|---|---|---|
| skin on black clay, a -4.64 b 0.76 | her right UPPER LID between the lash band and the lid crease | 3.92 | paints the lid black up to the crease: a 0.9 mm lash on one eye only; the art shows lid skin there | (not applied; the lash stays the accepted 0.42 mm band) |
| white on black clay, a 4.91 b 0.32 | her left eye inner corner | 0.51 | black wedge over the inner corner white (the opposite of "clean pointed white") | `work/za_u5.jpg` row 2 |
| skin on black clay, a 5.75 b 1.16 | her left upper lid by the lash start | 0.32 | thick black lash start | `work/za_u5.jpg` row 2 |
| white on black clay, a -2.63 b -0.06 | her right eye inner corner | 0.23 | black in the inner corner | `work/za_u5.jpg` row 1 |
Two more rows that came back between passes and were NOT fixed for the same reason: "black on skin clay" a -5.28 b 0.68 (fixing it thinned her right
lash to p05 0.08 mm, `work/v3f.npz`) and "white on skin clay" a 8.39 b 0.20 (fixing it erased the outer white of her left eye 0.81 -> 0.04 mm,
`work/v6f_dropped.npz`).  The rule "each listed row < 0.05 mm2" is NOT met by these 4 rows; they are the detector reading the lid / lash clay.

## Other gates, r8e -> r8f
| Gate | r8e | r8f |
|---|---|---|
| bare_edge her zone (-60..-12 ...) | HOLD 22 / 13.54 mm2 | HOLD 11 / 7.76 mm2 |
| lash_shelf | PASS 0.06 | PASS 0.083 |
| clay_check her head box | HOLD uncoloured 2.16 (5), spill 2.11 (14), offcrease 12.28 (9) | HOLD uncoloured 1.68 (4), spill 2.81 (13), offcrease 9.03 (6) |
| eyes (f5) | lash p05 0.42 / 0.42; white beside iris 0.97-1.43 / 2.32-0.81 | unchanged |

## Pictures (`renders/r8f/`, all looked at): circles_before_after.jpg (r8e | r8f per circle, compare_same_scale scale), compare_same_scale.jpg,
zoom_all.jpg (both eyes + BOTH BROWS + mouth, 15 views, paint | clay), eyes_close.jpg, face_close.jpg, bare_edge_face.jpg, checkpoint_circles.jpg.
Still visible, stated plainly:
- under both brows' inner ends, seen from the side (R90 / R60) and from below (L35 / R35 e-25): small black bits on the curled tip's underside, about 0.1-0.2 mm (the tip curls under; r8e had them too, smaller);
- her right eye: the clay crumple at the outer corner from R60 (geometry), the outer corner from below shows a short black end;
- her left eye: lash end at L20 e7 a thin edge; R60 / R90 the eyeball bevel step;
- the 0.3 mm hair-edge notch at yaw -35 (r8e row E6) unchanged.
Kept trials: see `tools/run_r8f.sh` (u1..u6, v1..v9, x1, w1..w5, *_final_try).

# Round r8g (from final_r8f; 00:35-00:55 IST 2026-12-21; Opus only)
Coordinator check of the lit face render (r8f): hairline skin chips / jagged edge, her right temple, a black triangle by her right ear; then the
owner: "Cut that raised skin lashes, make it smooth" (see the semi-real Krishna-getup family figure and family_four_heart men.py).
Chain: `tools/run_r8g.sh` -> `work/final_r8g.npz` (2,256,468 faces; open / non-manifold / zero-area 0 / 0 / 0).

| Row | Item | Done? | Numbers | Tool |
|---|---|---|---|---|
| G1 | hairline = outer edge of the sculpted strands, one smooth edge (top of the forehead + both temples) | DONE (mostly) | crease watershed in a 1.0 mm band round the hair edge (strand ends left skin -> hair, hair flecks past the strand foot -> skin), outline smoothed 0.22 mm: skin -> hair 7.2 mm2, hair -> skin 1.0 mm2; a second deeper pass for the chip under the lock at the top left (+4.5 / -0.1 mm2); 16 skin islands in the hair merged (0.92 mm2); edge_cut sigma 0.4 on the top; bare_edge --fix passes on the hairline boxes | `tools/t23_hairline.py` (new), `color_r7/tools/islands.py`, `scripts/auto/edge_cut.py`, `scripts/qa/bare_edge.py --fix` |
| G2 | black triangle by her right ear | CHECKED, kept | the clay has a narrow hair LOCK in front of the ear there (`work/hl_zoom.jpg`, `hl_g4side.jpg`): the black follows the lock; its edges are straight. A small skin wedge (~0.15 mm2) where the lock leaves the hair mass is left | - |
| G3 | raised skin lash clay on the upper lids (owner) | DONE (partly) | the skin clay above the lash band, 1.1 mm from the eyeball's upper border, refilled by a biharmonic fill with the black band and the eyeball FIXED (paint unchanged): her right lid 3976 vertices, p50 0.05 / p95 0.14 / max 0.35 mm; her left lid 1547 vertices, max 0.32 mm; the knob past her left outer corner flattened by the corner membrane (928 vertices, max 0.21 mm). Eyeball vertices moved 0 (3874 white-face vertices checked); crossings after the clean-up 0 new; zero-area 0. Lit picture: the ragged ridge above her right lash band is gone (`renders/r8g/lids_lit_before_after.jpg`); the knob past her left corner is a much smaller spike. men.py itself was not ported (model-specific splines); the bust m1 membrane / n2 fill ports were used | `tools/t12_rim.py` UPPER=1 FIXBLACK=1 (UPGEOM=1 for her left eye), `tools/t8_membrane.py` |
| G4 | eyes, brows, mouth not touched otherwise | CHECKED | mouth: 0 mm2, 0 vertices; brows: 0.012 mm2 colour (re-cut faces at the temples), 49 vertices of black faces near her left outer corner moved <= 0.09 mm (lash end); eyes: lash p05 0.42 / 0.42, white beside the iris unchanged | - |

Hairline bare_edge (boxes top / her right temple / her left temple / by her right ear): r8f PASS / PASS / HOLD 0.70 / PASS -> r8g HOLD 1 row / PASS / PASS / PASS.
The one row left (top box, at (-41.1, -40.2, 132.4) = the corner of her right forehead under a strand tip folded 155 deg): each --fix pass flips it
between "black on skin" and "skin on black" (0.35 / 0.44 / 0.92 mm2); NOT PASS.
Face box bare_edge: HOLD 7 / 5.19 mm2: 6 eye rows (lid skin on lash clay, inner-corner whites, as r8f; two of them now sit on the smoothed lids) + the hairline row above.
lash_shelf PASS 0.088.  Pictures (`renders/r8g/`, looked at): face_front / L35 / R35 / L60 / R60 (lit quick_render 1400 px), hairline_tiles.jpg
(r8f | r8g at 0 / L35 / R35 and from above e25), eyes_lids_before_after.jpg (paint | clay per eye at 0 / L35 / R35 / R90), lids_lit_before_after.jpg.
Still visible: a few small black teeth where strand tips meet the forehead at the top middle (~0.2 mm), a slightly ragged edge at her right temple low end,
the small spike past her left outer corner, the remaining lid creases (anatomy, kept).

# Round r8h (from final_r8g; 00:54-01:28 IST 2026-12-21; Opus only)
Brief: hairline still jagged on the lit r8g face_front (top middle teeth, skin flecks top right, ragged her-right temple); then the coordinator's
second item: the owner circled her RIGHT upper lid on `renders/r8g/lids_lit_before_after.jpg` ("It's still there"; before: "Cut that raised skin
lashes, make it smooth"). Chain: `tools/run_r8h.sh` -> `work/r8h_hair.npz` (hairline only) -> `work/final_r8h.npz` (2,260,016 faces, 1,129,944 vertices; keys v f l frgb protect parent).

Method (hairline): new `tools/h1_hairline.py` (port of t23 + FACE_LESSONS H1/H2): in the WORLD-front camera (the owner's view; the face-frame
camera of r8g saw the strand walls at grazing angles) the strand edge = crease watershed in a 1.2 mm band round the hair, then the outer envelope
(closing 0.3 mm: notches between strand tips -> hair; skin pockets inside the hair -> hair; black flecks not joined to the hair -> skin), then ONE
curve (gaussian 0.4 mm on the mask, clamped to stay within 0.08 mm of the traced edge), cut into the triangles (face_trace.cut_split) and labelled
by side, front faces only. Second pass with the camera turned -45 deg for her left temple (chips on the lock wall). Specks < 0.3 mm2 merged
(islands.py) outside the face-feature box. Lids: `t12_rim.py` UPPER=1 FIXBLACK=1 with W1 2.4 mm (r8g used 1.1 mm, which left the ledge and its
step line between 1.1 mm and the fold), both eyes, then `t15_unx.py` (new crossings undone).

| Row | Item | Done? | Numbers | Tool |
|---|---|---|---|---|
| H1 | top middle teeth (face_front px 830-1060, y 260-340) | DONE | one smooth arc in place of the notch + broken edge (`renders/r8h/hairline_before_after.jpg` row "top", `hairline_above_e25.jpg`) | h1_hairline.py |
| H2 | top right: skin flecks + ragged edge (px 1060-1260, y 320-500) | DONE | flecks gone, edge follows the bundle in one line (rows "top", "right") | h1_hairline.py (front + -45 deg) |
| H3 | her right temple ragged edge (px 210-340, y 380-580) | DONE (mostly) | smooth edge along the lock (row "left"); a very thin pale line along the edge at 2x zoom (~0.03 mm, below print resolution) | h1_hairline.py |
| H4 | spot (-41.1,-40.2,132.4) that flipped under --fix | DECLARED, black | forehead pocket enclosed between a sculpted wisp and the lock: hair (no skin sliver inside the hair). In `work/declared_r8h.json` | - |
| H5 | bare_edge on the hairline boxes | PASS 3/3 | top / her right temple / her left temple: 0 / 0 / 0 findings, with 4 declared strips (2.98 + 0.70 mm2): the wisp pocket, the underside of the top-right bundle tip (1.26 mm2), a strand-tip side top left (0.58), the inner face of the lock by her left ear (0.70). Without the declared list: top HOLD 3 / 2.98 mm2. Reason: bare_edge --fix painted those strips skin = pale chips on the strand tips from the front and L35/L60 (tests j4 / k5 / m1 rendered, worse than without) | bare_edge.py |
| H6 | nothing else changed by the hairline step | PROVEN | `tools/h3_proof.py final_r8g r8h_hair`: old vertices moved 0; eyes/lids/brows/nose box (-9.5<u<10.6, -1<v<5.8 in her face frame) 0 faces relabelled, 0 split; below v=-1 (mouth/ears/body) 0 / 0; hairline 4061 faces relabelled 3.24 mm2, 1552 split 6.06 mm2. (A first run took her right brow as hair because it touched the window border: hair now needs >= 25 mm2; that run was discarded) | h3_proof.py |
| H7 | specks < 0.3 mm2 at the hairline | DONE | 35 islands, 0.93 mm2, none in the face box | color_r7/tools/islands.py + h2_keepface.py |
| L1 | her right upper lid: raised skin ledge + step line (owner circle) | DONE | biharmonic fill from the lash band to the fold, W1 2.4 mm: 6871 vertices, move p50 0.12 / p95 0.47 / max 0.58 mm (limit 0.85); the step line is gone in `renders/r8h/lids_lit_before_after.jpg` (same framing as r8g's, re-rendered for both rows) and `eyes_lids_before_after.jpg` (paint/clay per eye, 0 / L35 / R35 / 90) | t12_rim.py ONLY=l UPPER=1 FIXBLACK=1 2.4 0.05 |
| L2 | her left upper lid (same ledge, smaller) | DONE | 3593 vertices, p50 0.13 / p95 0.33 / max 0.53 mm; the crease spike past the outer end is gone | t12_rim.py ONLY=r UPGEOM=1 2.4 |
| L3 | eyeball fixed, band outline kept, no crossings | PASS | eyeball (white-face) vertices moved 0; black vertices near the eyes moved 0; labels identical to r8h_hair (paint unchanged); new crossings 18 + 12 undone by t15_unx (0 left); 546 moved vertices sit at the corners below the eye line (v -0.44..-0.3) | t12_rim asserts, t15_unx.py |
| G1 | mesh | PASS | open 0 / non-manifold 0; zero-area (< 1e-10 mm2) 2 = the same 2 faces as r8g in her left eye white (-27.78,-35.67,123.75), inherited, not touched (eyes were out of scope); < 1e-8: r8g 126 -> r8h 96 | r5b_final.py |
| G2 | lash_shelf | PASS 0.133 | r8g 0.088 -> r8h 0.133 mm2 (limit 0.15), her right eye, front -30 view | lash_shelf.py |
| G3 | face-box bare_edge | HOLD 5 / 2.05 mm2 | r8g same args: 6 / 4.27 mm2. The two lid "skin on black clay" rows (1.65 + 1.04 mm2) shrank to one 0.57 mm2 row after the lid fill; the rest are the eye-corner rows of r8g (white/black corners, -27.7 / -37.04 / -24.58 / -34.56) | bare_edge.py |
| P | pictures | DONE | `renders/r8h/`: face_front / L35 / R35 / L60 / R60 (lit, 1400 px), hairline_before_after.jpg (r8g | r8h at 0 top/left/right, L35, L60, R60), hairline_above_e25.jpg, checkpoint.jpg (traced curve on the clay), lids_lit_before_after.jpg, eyes_lids_before_after.jpg | quick_render.py, h0_probe.py |

Still visible / not done: from L35 / L60 the top edge has small waves (~0.2 mm) where strand tips end; the skin pocket by her left ear (behind the
face silhouette, skin under the lock) keeps a ragged right edge with black flecks (kept out on purpose: in R60 it reads as temple skin; not in the
brief's boxes); the inner-corner knob of her right eye is unchanged; the brief's "above, elevation +25" hairline view was done with the probe
renderer (quick_render has no elevation).
Tried and dropped: h2a (her right temple, camera +40) made the thin wisp hair = two black spikes in the front view; bare_edge --fix on the top box
(pale chips on strand tips); edge_cut sigma 0.4 on the top (more waves from L60); lid W1 1.6 / 2.0 (a faint line stayed above the band at 2.0).

# Round r8i (from final_r8h; 02:05-02:26 IST 2026-12-21; Opus only)
Coordinator's list = r8h's "still visible" rows. Chain `tools/run_r8i.sh` -> `work/final_r8i.npz` (2,261,088 faces). New tools: `h5_innercorner.py`,
`h6_weld.py`, `h4_corner.py` (tried, dropped); `h1_hairline.py` gained HAIRMIN / TUBEREF.

| Row | Item | Done? | Numbers | Tool |
|---|---|---|---|---|
| I1 | top hairline waves seen from L35 / L60 | NOT DONE (kept r8h edge) | re-traced at yaw -35: smooth from L35/L60, but the whole top edge moved 0.13-0.14 mm below the strand foot (bare_edge black on skin clay 18.9 x 0.14 mm, 2.7 mm2); +35: 7.6 x 0.24 mm (the tube is in the camera plane, the top is foreshortened there); a tube of 0.09 mm round the r8h edge gave the same strip. The remaining waves are the strand tips on the clay. Options for the owner: accept, or allow the -35 envelope (smoother, ~0.14 mm onto the forehead, declared) | h1_hairline.py CAMW=+-35 (tests s1 / s2 / q1a / q3) |
| I2 | skin pocket by her left ear: ragged right edge, black flecks | DONE (mostly) | lock re-traced at -55 deg (outline smooth, tip fully black, hair-underside chips -> hair; 2.41 mm2 skin->hair); pocket edge re-traced in the front with a 0.4 mm band so the pocket stays skin (0.63 / 0.19 mm2); 31 specks merged. Front: one clean vertical edge, one ~0.1 mm black fleck left low on the edge; L60: lock clean, the r8h sliver gone (`renders/r8i/ear_pocket_before_after.jpg`) | h1_hairline.py, islands.py |
| I3a | her right eye inner-corner knob | DONE | clay knob ironed (1083 vertices, max 0.275 mm, r 0.65 mm), eyeball + black vertices moved 0, new crossings 0; reads as a soft swell (`eyes_inner_corners_before_after.jpg` rows 1-3) | h5_innercorner.py |
| I3b | her left eye inner corner: lash start notch + jagged white corner | DONE (small) | lash start = the band's own convex taper, white corner smoothed, cut (0.012 mm2 relabelled, 0.10 mm2 split); bare_edge row (-27.7, -35.97, 124.14) white on black clay 0.51 mm2 GONE | h5_innercorner.py |
| I3c | her right eye inner-corner bare_edge rows | NOT DONE | still: skin on black clay (spill) 0.52 mm2 at (-34.05, -37.85, 121.74), white on black clay (spill) 0.23 at (-34.56, -38.01, 121.68). bare_edge's own clay targets there (h4 test) painted the knob and the corner white black = a black blob; no clean design found in the box | h4_corner.py (dropped) |
| I3d | other face-box rows | NOT TOUCHED (outside inner corners) | upper-lash spill 0.47 mm2 at (-37.04, ...), her left outer corner white on skin 0.27 | - |
| I4 | the 4 declared strips | KEPT DECLARED | no honest fix: --fix makes pale chips on strand tips (r8h j4/k5/m1 tests); re-tracing at +-35 moved the whole edge off the strand foot (I1) | `work/declared_r8h.json` |
| G | gates | see right | bare_edge top / her right temple / her left temple PASS (with the 4 declared); ear box HOLD 5 / 2.61 mm2 (r8h 4 / 3.27): 1 = lash spill of her left eye's outer half (-25.35, not an inner corner), 4 = strips round the lock's foot (0.25-0.4 mm wide, the -55 trace); face box HOLD 4 / 1.48 mm2 (r8h 5 / 2.05); open 0, non-manifold 0, zero-area 0 (< 1e-10 mm2; the 2 inherited faces welded: 5 vertices within 3.5e-5 mm, 8 white faces dropped); lash_shelf PASS 0.133 | |
| P | proof (h3_proof r8h -> r8i) | PROVEN | old vertices moved 1083, all at u -2.39..-1.13, v -0.44..0.79 (her right inner corner); face-box label changes only at u 3-5, v -1..0 (her left inner corner, 0.012 mm2 + 0.10 split); below v=-1 only u 11-14 (the ear pocket / lock, 1.93 mm2); top hairline unchanged | h3_proof.py |
Pictures (`renders/r8i/`, looked at): face_front / L35 / R35 / L60 / R60 (lit 1400 px), eyes_inner_corners_before_after.jpg (paint + clay, 0 / 35),
ear_pocket_before_after.jpg (front + L60), hairline_before_after.jpg (no change at the top, for the record).

# Round r8j (from final_r8i; 03:16-03:58 IST 2026-12-21; Opus only)
Owner circles on r8i (`docs/owner_circles_local_scarf_r8i_L35_2026-12-21.jpg`, `..._L35b_...`, `..._R35_...`): "Eyebrows seem extending more the clay and Still
color leaks on theeth and lashes see how we did theeth and lashesh traces and colors on previous models"; coordinator: reuse the proven smooth-job tools
(beach couple edge_all / c_fix = `scripts/auto/edge_cut.cut_region`, crease pins off), quick_render `--fast` for own checks, no Blender.
Chain `tools/run_r8j.sh` -> `work/final_r8j.npz` (2,285,262 faces, 1,142,571 vertices; keys v f l frgb protect parent). Checkpoint: `renders/r8j/checkpoint.jpg`.
Tools reused: `t20_brows.py` (relief mode, + new CLOSE option), `color_r5/tools/r5_bsmooth.py`, football `b14_crowns10.py` logic (ported as `tools/j2_crowns.py`),
beach `edge_all.py` / `c_fix.py` (ported as `tools/j3_edges.py` = edge_cut.cut_region, and the specks merge in `tools/j5_close.py`), `h1_hairline.py` (CAMW),
`scripts/auto/retouch.py` (specs `tools/rt_r8j_eyes.json`, `rt_r8j_temple.json`, `rt_r8j_mouthR.json`), `scripts/qa/bare_edge.py --fix` (mouth rows only, looked at first).
New small tools: `j0_probe.py` (feature coordinates), `j1_look.py` (clay | paint A | paint B zooms, quick_render Studio).

| # | Circle | Done? | Numbers | Tool |
|---|---|---|---|---|
| 1 | top hairline wavy / jagged (L35) | DONE (trade-off) | re-traced as ONE smooth curve from the owner's camera (world yaw -35): skin->hair 2.45 mm2, hair->skin 0.09; brows kept out (KEEPOUT, a first run broke her right brow end). From L35 / front the notches and teeth are gone, one smooth hump stays at the parting (the sculpted strand bundle). bare_edge top box: r8i PASS -> r8j HOLD 2 / 2.78 mm2 = the smooth line sits 0.17-0.21 mm below the strand foot along 15.5 mm (the r8i I1 trade-off, now taken because the owner circled the waves again; under the 0.4 mm nozzle) | `h1_hairline.py` CAMW=-35,0 |
| 2 | her right temple (L35, image left) + L35b skin chip in the hair | DONE (mostly) | the skin 'tent' between two hair locks seen from L35 -> hair, front faces of that view only: 1.49 mm2 (yaw 0 unchanged); a row of ~0.1 mm pale flecks stays at its lower edge (not islands, polygon did not reach them); head edge pass on the temple edges | `retouch.py` rt_r8j_temple.json, `j3_edges.py` |
| 3 | her LEFT brow outer end past the clay; both brows, both ends, top + bottom | DONE | brow = sculpted pad only: relief = clay - thin-plate base (brow + 0.7 mm), pad = relief > 0.25 x plateau (0.17 mm), closed 0.3 mm, conforming cut: her right pad 11.30 mm2 (old black 9.54), her left 9.11 (old 8.11); black outside the pad -> skin 2.51 mm2 (the outer-end hook of her left brow, the overshoot at her right outer end), skin on the pad -> black 5.75 mm2 (top and bottom edges onto the pad foot); csmooth 0.2 on both outlines. Clay | paint at -35/0/+35: `renders/r8j/clay_paint_zooms_0.jpg` | `t20_brows.py` MODE=relief CLOSE=0.3, `r5_bsmooth.py` |
| 4 | her LEFT eye outer corner lash leak | DONE | from L35 the band ended 0.48 mm short of the white's corner tip and a broken thin black line ran along the slit past it: the band continued at its own height to the tip, square end (skin->black 0.21 mm2); her RIGHT eye: black fleck past the outer corner -> skin 0.02 mm2, from R35 the white strip on the lower lid rim -> skin 0.02 mm2 (E8). Eye design (almond, iris, band) otherwise untouched; lash_shelf PASS 0.133 | `retouch.py` rt_r8j_eyes.json |
| 5 | her LEFT mouth corner teeth leak (+ her right corner, R35 lower lip edge) | DONE | crowns by clay pieces (concave creases > 10 deg): 117 crown pieces; all-skin last crowns at her left corner (pieces 1.397, 0.72, 0.116 mm2 + slivers, |u| > 4.8, touching a crown) -> white: skin->white 2.55 mm2; teeth edge pass sigma .3 drift .18 (0.66 mm2 changed side). Her right corner: the band white dragged onto the lip (bare_edge rows 0.43 + 0.38 mm2) -> skin by bare_edge --fix (1.27 mm2 repaired) + the white chip it left -> skin 0.21 mm2 | `j2_crowns.py` CORNER=4.8, `j3_edges.py` teeth, `bare_edge.py --fix`, `retouch.py` rt_r8j_mouthR.json |
| 6 | L35b her left temple lock, cheek/collar line, hand/mug lines; R35 ear lock + earring | DONE (edge pass) | ONE whole-head edge pass (r < 26 mm of the face origin, eyes / brows / mouth excluded): 8 colour pairs, 8363 triangles cut, 3.70 mm2 changed side; specks < 0.06 mm2 merged 0.38 mm2 (166 faces). Collar blue/skin edge smoother, pale line on the sleeve under the hair gone, earring a clean disc; the small skin chip under the band of hair above her left temple lock and the black/skin flecks behind her right ear lobe are still there (`circle_ba_04/08.jpg`) | `j3_edges.py` (beach edge_all), `j5_close.py` |

Gates, r8i -> r8j (same boxes, `--declared work/declared_r8h.json`; files `work/be_r8j_*.txt`, `be_r8i2_*.txt`):
| bare_edge box | r8i | r8j | what the r8j rows are |
|---|---|---|---|
| top | PASS | HOLD 2 / 2.78 mm2 | the smooth L35 hairline 0.17-0.21 mm below the strand foot (row 1) |
| her right temple | PASS | HOLD 1 / 0.46 | 2.1 x 0.22 mm strip at (-43.57,-38.71,127.42), same trace |
| her left temple | PASS | PASS | |
| ear (her left) | HOLD 5 / 2.61 | HOLD 4 / 1.84 | lock-foot strips (r8i) |
| face | HOLD 4 / 1.48 | HOLD 10 / 3.41 | new: top hairline strips, her left eye band end on its end wall 0.52 (the L35 continuation), the temple strip; old: inner-corner rows of r8i; one row at her right inner corner (0.25, -34.85,-37.99,121.2) sits on faces the proof shows unchanged |
| brow R / brow L | HOLD 2 / 0.65, HOLD 1 / 0.35 | same | both are the eye inner-corner rows inside the brow boxes; nothing on the brows |
| mouth | HOLD 1 / 0.13 | HOLD 1 / 0.15 | spill strip 1.38 x 0.11 mm under the crowns (r8i had it) |
| eye her left outer | HOLD 1 / 1.11 | same | the r8i lash-spill row (unchanged) |
| eye her right outer | PASS | PASS | |
lash_shelf PASS 0.133 (limit 0.15). Mesh: open 0, non-manifold 0, zero-area (< 1e-10 mm2) 0 (< 1e-8: 117).
Proof (`tools/h3_proof.py final_r8i final_r8j`, `work/proof_r8j.txt`): old vertices moved 0 (labels and cuts only). Face-feature box: changes only on the brows
(bins v 1-3) and her left eye outer corner (u 9, v 0, 0.21 mm2); eyes, irises, lids, nose unchanged. NOTE: the brief said "change nothing outside these
features"; the coordinator then asked for ONE whole-face edge pass, so every colour edge within 26 mm of the face moved by up to 0.18 mm (3.70 mm2 changed side,
incl. collar, sleeve/hand top, ear, locks).
Pictures (`renders/r8j/`, all looked at): face_front / L35 / R35 / L60 / R60 (lit 1400 px), circle_ba_00..09.jpg (r8i | r8j crops at the owner's cameras: 5 circles + L35b + R35),
clay_paint_zooms.jpg (+ _0/_1/_2: both brows, both mouth corners, both outer eye corners, clay | paint at -35/0/+35), checkpoint.jpg, working looks (lk_*, look_*, rt_*).

Still visible, stated plainly:
- a V notch ~0.08 mm wide x 0.1 mm deep on her right brow top (front x 505 y 770 of face_front.png; also R35 / L35 zooms): made by the relief pad cut; two retouch tries changed 0 mm2 (the notch is not skin faces under the polygon, probably a sliver/overlap from the cut); below print resolution;
- top hairline: one smooth hump at the parting (sculpted bundle) and the bare_edge strip above;
- her right temple: a row of ~0.1 mm pale flecks at the lower edge of the repainted tent;
- R35: the eye white under the lid hood of her right eye still shows a short strip past the visible lash (the hood hides the band there); a ~0.03 mm white line at her right mouth corner;
- her left temple lock: the small skin chip under the hair band above the lock (L35 top right) is unchanged; flecks behind her right ear lobe unchanged.
Tried and dropped (kept in work/): t20 FRAC 0.5 (pad too thin), CLEAN-only cut-back (no growth on the pad), the brows' own edge_cut pass (ragged outlines, `lk_bends.jpg`),
c_fix brow closing (spikes, `lk_b5.jpg`), h1 without brow keep-out (her right brow end broken), j2 SPILL 0.15 (turned the r8 band skin, ragged), teeth pass with crease pins
(sawtooth kept), first eye-corner polygon (black knob).
Circle log rows (docs/ is outside my folder; for the coordinator): the 5 L35 circles + L35b (lock, collar, temple chip, hand) + R35 (ear, eye corner, lower lip) -> fixes above.

# Round r8k (from final_r8j; 03:50-04:05 IST 2026-12-21; Opus only): the V notch on her right brow top
Chain `tools/run_r8k.sh` -> `work/final_r8k.npz` (2,285,342 faces; open 0 / non-manifold 0 / zero-area 0).
| Row | Item | Done? | Numbers | Tool |
|---|---|---|---|---|
| K1 | find the notch faces | DONE | picked in the id buffer (render.ortho at R35 / front / L35, skin pixels inside a 0.08 mm closing of the brow black): 5 skin faces; 3 are long slivers from the r8j pad cut (longest edge 0.75-0.80 mm, aspect 11-52, centroids 0.1-0.15 mm ABOVE the edge) with one vertex dipping 0.09 mm into the brow. Notch 0.09-0.10 mm wide, 0.088 mm deep | `tools/k1_notch.py` |
| K2 | close it | DONE | relabelling the slivers whole would have put black 0.2 mm onto the forehead, so a straight top edge was cut across the notch (between its shoulders, the edge unchanged elsewhere) and skin below it -> black: 0.0059 mm2 (4 faces); notch pixels in the id buffer 561 / 502 / 606 -> 34 / 35 / 38 (R35 / front / L35; the rest is the closing's corner, not skin in the notch) | `tools/k3_notch_cut.py` (pipeline.conforming_cut.split) |
| K3 | nothing else changed | PROVEN | h3_proof r8j -> r8k: old vertices moved 0; relabelled kept faces 0 everywhere; split 49 faces (0.20 mm2) only at u -6.28..-4.19, v 3.34..3.63 (her right brow top) | `tools/h3_proof.py` |
Pictures (looked at): `renders/r8k/notch_before_after.jpg` (front + R35, r8j | r8k, x3), `renders/r8k/face_front.png`, `face_R35.png`: the notch is gone, the top edge is one line.
Tried and dropped: `tools/k2_notch_edge.py` (edge_cut.cut_region round the notch): a round bite instead of the V (notch pixels 561 -> 851). Lesson: retouch polygons missed it
twice in r8j because the outline sat 0.2 mm to the side; picking faces in the id buffer found it at once.

# Round r8l (from final_r8k; 04:19-04:45 IST 2026-12-21; Opus only): eye white to the clay corners
Owner (no circles): "the brows wrong and eyes has skin patch and few side eyes white gone more then its clay". Coordinator (renders/r8k/chk_eyes.jpg):
her RIGHT eye outer corner = a skin wedge inside the clay opening between the end of the lash band and the white; her LEFT eye: check both corners.
Brows NOT touched (asked separately). Chain `tools/run_r8l.sh` -> `work/final_r8l.npz` (2,286,566 faces; open 0 / non-manifold 0 / zero-area < 1e-10 0).
Cause (traced): r8e `t16_fill` rebuilt the crossing Tripo corner (new faces skin), `t11_tail` put the designed band end on it, then r8f `bare_edge --fix`
(circle 5 "thin black line") turned the band's lower part on the fill to skin. Left: skin from the band down to the lower lid, face frame a -6.71 .. -6.26
(the white ended 0.45 mm short of the band end).
New tools: `l0_look.py` (eyeball-sphere residual + skin-on-ball), `l1_corners.py` (4 corners x260 px/mm, lid walls), `l2_depth.py` (recess = grey closing
- height), `l3_corner.py` (the fix), `l4_ba.py` (clay | before | after per shot, quick_render), `l5_gap.py` (gate: skin between band and white, corner reach).

| Row | Item | Done? | Numbers | Tool / evidence |
|---|---|---|---|---|
| 1 | trace each eye's clay opening, lid margins, corners at 0 / +-35 | DONE | face frame: band lower edge (= the r8f fold cut) a -6.71..-5.9 at b 0.06..0.17; lower-lid margin = first up-facing pixel below b -0.15 (134 clay columns) + the white's own lower edge past a -6.0, one robust quadratic, residual p50 / p90 0.016 / 0.040 mm; band tip (world) (-38.308, -39.432, 120.656). Her left eye and both inner corners: white already reaches the band ends in the face frame (her left outer: white to a 9.00, band 9.16, f3 corner 9.05) | `work/r8l/l0_k.jpg`, `l1_k.jpg`, `l2_k.jpg`, `b_corners.jpg` |
| 2 | her RIGHT outer corner: skin inside the opening -> white, conforming cut | DONE | skin -> white 0.525 mm2 (340 cuts along the face-frame outline + 275 along the world-x limit); skin between band and white (face frame) 0.0766 -> 0.0003 mm2; white short of the band end 0.45 -> 0.025 mm; opening covered 95.3 -> 99.98 %; white beside the iris, outer side 1.43 -> 1.72 mm | `tools/l3_corner.py` SLANT=1 DMIN=-9 XTIP=-38.308,120.656 XSLOPE=0.8; `work/r8l/gap_r8k.json`, `gap_r8l.json` |
| 3 | band end at the corner, square | NOT CHANGED (reason) | the band stays the r8f fold-cut band and tapers into the sculpted lid fin (FACE_LESSONS "lash end, women ... pointed at both corners"). Tried: m3 = 0.42 band to the corner with a square end -> a black flag on the lid wall (R0 / c0 / R35, `work/r8l/m3_ba.jpg`); m4 = smooth refit of the band's lower edge -> a black tooth at R35 (the r8f "thin black line", `m4_ba.jpg`). Band width elsewhere unchanged (lash p05 / mean 0.42 / 0.431 both eyes) | `work/r8l/m3_ba.jpg`, `m4_ba.jpg` |
| 4 | her LEFT eye, both corners | CHECKED, unchanged | white reaches the clay corner at 0 / +-35 (outer: band end and white tip together; inner: white to the hook); skin between band and white 0.0179 mm2 = 1-2 px slivers along 47 columns (a 4.46..9.0, ~0.004 mm wide: below print resolution, listed) | `renders/r8l/corners_*_before_after.jpg` rows herL_* |
| 5 | irises, gaze, band width, lower-lid curve (t17), brows, hairline, mouth unchanged | PROVEN | h3_proof r8k -> r8l: old vertices moved 0; changes only at u -6.72..-5.76, v -0.74..0.48 (her right outer corner): relabelled 0.497 mm2, split 0.298 mm2; mouth / ears / body 0, hairline 0. f5: iris d/W 0.401 / 0.394, hidden upper 11.3 / 8.7 %, opening H 0.645 / 0.83, black under the lower lid 0 / 0 - all identical to r8k | `work/proof_r8l.txt`, `work/r8l/f5_r8k.json`, `f5_r8l.json` |
| 6 | gates | see right | lash_shelf PASS 0.124 (r8k 0.133); bare_edge eyeR HOLD 3 / 0.90 mm2 (r8k 3 / 1.03: the 0.30 mm2 skin-wedge row GONE, new row 0.17 mm2 = skin on the fin's underside at (-38.12,-39.47,120.82), seen only from below; bare_edge --fix there made a black flag at R35 (n1, `be_spot2.jpg`), not kept); eyeRout HOLD 1 / 0.18 (same row; r8k PASS); eyeL PASS; eyeLout HOLD 1 / 1.11 (r8i lash-spill row, unchanged); face box HOLD 11 / 3.59 (r8k 10 / 3.41; +1 = the fin row); mesh open 0, non-manifold 0, zero-area (< 1e-10) 0 | `work/r8l/be_r8l_*.txt` |

Pictures (all looked at): `renders/r8l/eyes_clay_paint.jpg` (pics.py, both eye boxes, yaw 0 / +-35 / +-60), `face_front.png`, `face_L35.png`, `face_R35.png`
(lit, 1400 px), `corners_outer_before_after.jpg` + `corners_inner_before_after.jpg` (clay | r8k | r8l, every corner at 0 / +-35), `chk_before_after.jpg`
(the coordinator's chk boxes R0 / RL35 / RR35, clay | r8k | r8l). R0 / RL35: the white now runs under the band to its end; no skin wedge.

Still open, stated plainly:
- her RIGHT eye INNER corner: from the world front and +-35 a skin wedge sits below the thin white strip under the band end, on the r8i-ironed knob
  (bare_edge "skin on black clay" 0.50 mm2 at (-34.06,-37.86,121.75), unchanged since r8i). Not in this brief; the knob/caruncle boundary could not be
  traced in the clay at 667 px/mm (no crease), so it was not repainted. Picture: `corners_inner_before_after.jpg` rows herR_in*.
- from below (elev -25, retouch look) the new white ends ~0.1 mm past the shading change at the fill's lower corner (sub-nozzle).
- the fin underside row above (0.17 mm2, below view only).
Kept trials (work/r8l/): m1-m5, n1, c30, c45, d0.15, d0.3, ea, eb, ec, x1, x2 (= final).

# Round r8m (from final_r8l; 04:44-04:55 IST 2026-12-21; Opus only): her right eye INNER corner -> white
Coordinator decision: "make it WHITE ... white = the whole sculpted almond, corner to corner"; keep the knob's outer skin, the band, iris, brows; no white on
the lid wall. Chain `tools/run_r8m.sh` -> `work/final_r8m.npz` (2,286,918 faces; open 0 / non-manifold 0). New tools: `m0_look.py` (clay | paint | recess
in any WORLD camera, 0.1 mm grid), `m1_trace.py` (opening = recess fold in the front camera, clean corner point, own 450 px/mm conforming cut).
The wedge faces the nose: the face frame (l5_gap) saw no skin there; the owner's front camera does.

| Row | Item | Done? | Numbers | Tool / evidence |
|---|---|---|---|---|
| 1 | trace the opening at that corner on the clay, yaw 0 + L35, lower-lid margin to the corner point | DONE | front camera (yaw 0), recess = grey closing (0.5 mm) of the view height - height: the opening is the deep fold (recess > 0.15 mm) between the upper-lid underside and the lower-lid margin; the knob below is convex (recess ~0) = outer skin. Corner tip (u, v) = (0.203, -0.054) mm from (-34.15,-37.6,121.6), band tip (0.124, 0.079). L35 checked on the same look (`work/r8m/m0_in.jpg`) | `m0_look.py`, `m1_trace.py` |
| 2 | skin wedge inside -> white, conforming cut, clean point | DONE | skin -> white 0.106 mm2 (178 cuts), a strip along the white's old jagged diagonal from u -0.6 up to the corner tip, upper edge = straight line band tip -> corner tip; white beside the iris (her right, inner side) 0.97 -> 1.23 mm | `work/r8m/w2_dbg.jpg` (magenta = skin made white), `renders/r8m/corners_inner_before_after.jpg` |
| 3 | knob's outer skin, band, iris, brows, the rest unchanged | PROVEN | h3_proof r8l -> r8m: old vertices moved 0; changes only at u -2.86..-1.98, v -0.48..0.03 (her right inner corner): relabelled 0.065 mm2, split 0.146 mm2; mouth/body 0, hairline 0; f5: iris d/W, hidden %, lash p05 0.42 / mean 0.431, opening H, black under the lids identical | `work/proof_r8m.txt`, `work/r8m/f5_r8m.txt` |
| 4 | white not on the lid wall | CHECKED | from below (yaw 0 el -25, yaw -35 el -15) the new lower edge is one smooth line on the fold, no white on the lower-lid wall or the knob (`work/r8m/low_cmp.jpg`). bare_edge reads the strip's lower edge as "white on skin clay" 1.99 x 0.2 mm 0.41 mm2 at (-34.74,-37.83,121.31) - the same row existed in r8l (0.25 mm2 at (-34.85,-37.99,121.2), the old white's lower edge) | `work/r8m/be_r8m_*.txt` |
| 5 | gates | see right | lash_shelf PASS 0.124; bare_edge face HOLD 10 / 3.56 mm2 (r8l 11 / 3.59), eyeR HOLD 3 / 1.14 (r8l 3 / 0.90: the "white on black clay" corner row gone, the strip row above grown), browR HOLD 1 / 0.43 (r8l 2 / 0.65); skin between band and white (face frame) her right 0.0025 / her left 0.0179 mm2 | |

Pictures (looked at): `renders/r8m/corners_inner_before_after.jpg` (clay | r8l | r8m, both inner corners at 0 / +-35), `face_front.png`, `face_L35.png`,
`face_R35.png` (lit 1400 px), `chk_before_after.jpg` (R0 / RL35 / RR35): the white now runs to the inner corner point under the band tip; the knob below stays skin.
Still open: the "skin on black clay (spill)" row at the inner corner (0.56 mm2 at (-34.05,-37.85,121.74), the band hook / upper-lid underside, unchanged area).
