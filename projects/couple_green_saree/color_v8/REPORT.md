# couple_green_saree color_v8: stage 1 report (worker, 2026-12-14 ~05:00; written down by the coordinator)

Mesh: `models/couple_v8_mv_bec3e380.glb` (Tripo run 2), 200 mm. Chain: `color_v8/run_v8.sh`. The stages run in this
order:
1. ring removal
2. nath
3. label
4. whole
5. face (face_trace, with `ft_overrides.json` setting the bride's iris_k to 0.46)
6. design
7. clean
8. ear
9. pearl
10. gbrow (the groom's left brow, mirrored)
11. backleg (x1)
12. parts

The final whole is `work/final.npz` (2,106,030 faces). The parts are `parts/groom.npz` and `parts/bride.npz`.

## Done
- **One piece is impossible:** 13 turns x 8 tilts, every one infeasible. The model is split him | her (approved
  2026-12-07); the seam is 422 mm.
- **Nath (n1-n4):**
  - Tripo's donut is removed: 13.7 mm2, faired patch, 0 bad edges.
  - The nath is designed: a paisley crescent with beads, a hook and a pearl.
    - Size: h 3.01 mm, w 1.58 mm.
    - Lip gap 0.45 mm. Fused along 100 % of its length, no free span.
    - Proud sections are 0.08-0.25 mm2 (relief, NOT the 1.9 mm2 that S3 asks for).
    - The pearl is GOLD: white would add a stop at every tilted plan.
- **Groom's left brow:** face_trace had skipped it. It is mirrored from his right brow (g1 r2). Sawtooth is back to
  the value before g1 (12 spots / 0.147 mm2).
- **Bride's back:** a 389 mm2 skin strip between the saree layers is repainted (x1).
- **Regression freeze:** label changes outside each stage's corridor are 0 for every stage (g1: 0.0017 mm2).
  Frozen regions (eyes, lashes, her brows, lips, nath) changed 0.

## Plan (option A = groom turn -75 / tilt -45, bride turn -30 / tilt -25)
- **Groom: 1 stop.** Window 127.4-131.9 mm, T2 green -> black. Heads: T1 gold, T2 green -> black, T3 white, T4 skin.
- **Bride: no plan at option A.** Her best plans need 2 stops:
  - turn +15 / tilt -15: 151.2-155.8 mm T3 green -> black, then 171.1-171.2 mm T1 gold -> white;
  - or upright: 154.5-161.8 mm and 171.9-172.7 mm.
  - **The owner chooses.**

## Checks
- **Art IoU** (flat front vs art palette mask):
  - Groom: brows 0.61 / 0.62, eye black 0.54 / 0.56, hairline 0.735.
  - Bride: brows 0.31 / 0.32, eye black 0.54 / 0.56, hairline 0.754.
  - The bride's iris k was set to 0.46 on these numbers.
- **Eye checks (c8):**
  - The two eyes are symmetric: white L/R ratio 1.00 / 1.03, gaze difference about 0.
  - No forbidden contacts in the face.
  - Hidden zones: 4 ear islands on the groom (0.29 mm2 in total); 10 skin islands on his kurta where it touches her.
- **hair_edge_score:** OK on both.
  - Groom hairline wig 0.266. Bride hairline 0.159, brows 0.107, lash 0.024.
- **view_sawtooth: FAIL on both.**
  - Groom: 12 spots / 0.147 mm2, on the top bar of the frame and the brow, where Tripo's clay has teeth.
  - Bride: 25 spots / 0.280 mm2, at the bindi polygon, the eye wing tips and the brow tips.
- **autocheck (report only):**
  - Groom: 19 findings >= 0.5 mm2. Eye islands, mala / stole / hem border strands.
  - Bride: 38 findings >= 0.5 mm2. Eye-corner and lash-wing strands, the sindoor parting, necklace and blouse borders,
    low saree.
- **clay_check: HOLD on both.**
  - Groom: spill 16.8 mm2, offcrease 62.6 mm2. His ear rim is a false positive; the spill on the top of the temple arm
    is real.
  - Bride: spill 27.9 mm2, offcrease 47.6 mm2.

## OPEN rows (must clear before READY)
1. Bride plan: the owner chooses (2 stops, turn +15 / tilt -15 or upright).
2. autocheck leaks: groom 19, bride 38.
3. clay_check HOLD: the spill on top of the groom's arm and the offcrease are real.
4. view_sawtooth on both faces.
5. The bride's brow tails stop short of the clay pads (FX3).
6. 10 skin islands on the groom's kurta (hidden contact zones).
7. Small skin flecks on the groom's sleeve and the inner saree folds; the groom's green kurta hem is wavy.
8. Parts are over 1 M faces (1.15 M / 1.43 M).
9. Borders and hems are not re-traced as designed curves (C7).
10. autocheck and clay_check on the groom ran on the g1 r1 part: re-run them.

## Coordinator's view of the renders (05:10)
- **Bride:**
  - The front is good: brows, eyes, bindi, nath, earrings.
  - In the side views, white "wings" stick out at the outer eye corners.
  - The brow tails are short.
- **Groom:**
  - In the front view his brows are not visible above the frame. The art shows thick brows just above the top bar.
  - Small specks near the frame hinges.
  - Eye-white shards at yaw 60-90.
