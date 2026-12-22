# Scarf lady + Labrador, round r6 (2026-12-20, Fable): her upper lashes only. Hairline and bare strips NOT done.

Result: `color_r6/work/final_r6.npz` (keys and dtypes as final_r5h; 2,202,992 faces; 0 open / 0 non-manifold edges; zero-area faces 0 -> 0).
Rebuild: `bash color_r6/tools/run_r6.sh` (about 1 min + gates). Time: about 75 min against a 60 min box; most of it went into the lash port.
The dog, biscuit, body, brows, parting, teeth and mouth corner are not touched (labels changed only inside the two eye boxes).

## Rows
| # | Row | State | Numbers | Script |
|---|---|---|---|---|
| 1 | Lash comb -> membrane (bust r3m m1) | done, PARTLY effective | her right eye: 8,233 faces 18.89 -> 12.88 mm2, 3,768 vertices moved, median 0.15 max 0.76 mm; her left: 5,674 faces 17.38 -> 10.09 mm2, 2,653 vertices, median 0.30 max 1.21 mm. Eyeball vertices moved 0. Faces turned away from the front 1,014 -> 622 and 961 -> 270. Zero-area 0. | `tools/e0.py` (frame + patch), `tools/e1_membrane.py` |
| 2 | One black band instead of painted teeth | done, NOT r3m's geodesic band | band 0.61 mm median (max 0.80) and 0.70 (max 0.95); 2.79 + 3.11 mm2 skin/white -> black inside it; old lash black / white specks off the eyeball -> skin 3.10 + 1.83 mm2; 1,712 triangles cut, 0 bad edges | `tools/e2_band.py` -> `tools/rt_r6_lash.json` -> `scripts/auto/retouch.py apply` |
| 3 | Hairline / temples (bust r3j j4_wall + j5_hair) | NOT done | - | time. `renders/r6/hairline.jpg` shows the r5h state: ragged edge on her right side of the forehead (front view, left of the picture) |
| 4 | bare_edge --fix on her head | NOT run | - | time |
| 5 | Eye whites, irises (no catchlight) | kept | eyeball faces relabelled 0 | - |

## Why the port is not 1:1 (what failed)
- The bust bride's comb = blades thinner than 0.40 mm. Hers = solid beads up to ~0.9 mm whose tips sit ON the eyeball. With r3m's numbers the patch missed the tooth bodies. Patch thickness raised to 0.9 mm (`THK`) + tooth undersides; this flattens the upper part of the comb, but the solid tooth stubs at the lower edge stay (they cannot be told from the eyeball by thickness or by label).
- TRIED, FAILED: eyeball = sphere fit (r 1.5 / 2.4 mm, holes in the eyeball); eyeball = quadric base fitted to the lower white (the patch ate the eyeball, lumps in the clay). Both removed.
- r3m's m2 geodesic band seeds on the eyeball / lid edge; here that edge is the saw-tooth itself, so the band came out broken (kept as `tools/e2_band_geodesic_NOT_USED.py`). Replaced by a band between the smooth bead line of rt6 and the smoothed lower envelope of the bevel, cut with retouch.
- A step to clear the loose dashes past her left eye's outer corner removed 0.00 mm2 (wrong box); deleted.

## Gates (her head), r5h -> r6
| Gate | final_r5h | final_r6 |
|---|---|---|
| bare_edge her head (zone of be.sh) | HOLD 35 / 23.85 mm2 / 79.8 mm | HOLD 28 / 19.76 mm2 / 60.8 mm |
| clay_check her head box | exit 2: uncoloured 8 / 2.863, spill 20 / 5.135, off-crease 4 / 6.45 mm2 | exit 2: uncoloured 6 / 2.285, spill 18 / 4.826, off-crease 4 / 6.475 mm2 |
| face_gate (semi_real) | no verdict: "face 0: rejected (eyes not level)", prints PASS 0 of 0 | same: it does NOT judge this tilted head, wall rows included |
| leak_sheet her head | - | written `look/leak_r6/her_0.jpg, her_1.jpg`, NOT looked at |
| open / non-manifold edges | 0 / 0 | 0 / 0 |
| self-crossing at the lids | - | NOT measured |
New top bare_edge row in r6: "skin on black clay" 2.89 mm2 at [-35.47,-39.26,121.94] (her right upper lid: old lash black above the band cleared to skin where the clay texture is dark). Lists: `work/be_r6_her.txt`, `work/be_r5h_her.txt`.

## Pictures (looked at: checkpoint, eyes_close, face_close, hairline)
`renders/r6/checkpoint_lashes.jpg`, `eyes_close.jpg` (clay | paint, 0 / +-35 / +-60), `face_close.jpg` (front / L35 / R35 / L60 / R60; no above view), `hairline.jpg` (r5h state).
Still wrong in them:
- The lower edge of both lash bands is a fine saw-tooth (tooth stubs, about 0.15-0.2 mm), with small white specks between the teeth at +-35. Better than r5h (no skin specks in the band, one solid line from the front), NOT the clean line of the bust.
- Her right eye: a small black hook at the inner corner (L35).
- Her left eye: loose black dashes past the outer corner towards the temple (front, R35, R60). Already in r5h (bare_edge row at [-23.5,-33.8,125.8] in both), not removed.
- Hairline and temples as r5h.

# Round r6b (2026-12-20, from final_r5h again): `work/final_r6b.npz`, pictures `renders/r6b/`. Lashes redone; hairline still NOT done.
2,203,760 faces, 0 open / 0 non-manifold edges, zero-area 0, keys and dtypes as final_r5h. Rebuild: `bash color_r6/tools/run_r6b.sh`. Time: about 55 min against 50.

| # | Row | State | Numbers | Script |
|---|---|---|---|---|
| 1 | Comb -> bevel, now as an OVERHANG | done | new patch test: thin along the face-FRONT direction (< 1.2 mm, `VT=1.2`); a rim face's own normal runs lengthwise through the lip and read "thick" in r6. Her right eye 8,225 faces 19.45 -> 10.59 mm2, 3,856 vertices, max 1.19 mm; her left 5,783 faces 17.56 -> 9.54 mm2, 2,718 vertices, max 1.28 mm. Eyeball vertices moved 0. Faces turned away from the front 951 -> 153 and 961 -> 145 | `e0.py` (thin_all + patch), `e1_membrane.py` |
| 2 | One band on the bevel | done | 0.51 / 0.69 mm median; old black / white off the eyeball -> skin 3.39 + 2.48 mm2; cut 0 bad edges | `e2_band.py` -> `rt_r6b_band.json` -> retouch |
| 3 | Loose dashes past her left eye's outer corner | done | 1.19 mm2 black -> skin on smooth temple clay; + 0.78 mm2 spikes under the band's outer end | `rt_r6b_dash.json`, `rt_r6b_corner.json` (retouch) |
| 4 | Hook at her right eye's inner corner | gone in the pictures (L35, R35) | - | follows from row 1 |
| 5 | "Clay follows paint" on the stubs (paint smooth line, stubs white, clay_smooth) | TRIED, DISCARDED | paint-only: white saw-tooth in front of the black band from below (`look/b5_eyes.jpg`). clay_smooth r 0.4 / feather 0.3 / wave 1.2: 7,223 vertices, max 0.79 mm, white (eyeball) vertices moved up to 0.60 mm, shards (`look/b4_eyes.jpg`) -> stopped as briefed | `f1_edge.py`, `f3_stub.py`, `f2_dash.py` (kept, not in the run) |
| 6 | Hairline / temples (j5 spline per side) | NOT done | - | time. Trace grids: `look/c3_eyes.jpg` (views hairR -39,-41,131 yaw 5 elev 10; hairL -27,-36,133 yaw -35 elev 10) |
| 7 | bare_edge --fix | NOT run | - | - |

Gates her head, r5h -> r6 -> r6b: bare_edge HOLD 35 / 23.85 -> 28 / 19.76 -> 22 / 15.23 mm2 (length 79.8 -> 60.8 -> 46.0 mm). face_gate: no verdict (face rejected, "eyes not level"). clay_check exit 2: uncoloured 2.863 -> 2.285 -> 1.113, spill 5.135 -> 4.826 -> 3.446, off-crease 6.45 -> 6.475 -> 7.475 mm2. leak_sheet r6b: not run. Self-crossing at the lids: not measured.
Top bare_edge row r6b: skin on black clay 3.01 mm2 at [-35.51,-39.04,121.99] = her right upper lid above the band (old lash black cleared where the clay texture is dark).

Looked at `renders/r6b/eyes_close.jpg`, `face_close.jpg`; `hairline.jpg` only made. Still wrong:
- Her right eye, OUTER third: 4-5 sculpted teeth are still there (clay and black saw-tooth at L35 / L60). The patch does not reach them (outside the rt6 lash polygon by the outer corner).
- Her left eye, outer end: a small frilled tip, one loose dot, a skin fleck in the tip at R60.
- The iris now runs into the lash band (clipped by the lid); the eyes read more open than r5h because the comb no longer overhangs.
- Hairline and temples as r5h.

## r6c (2026-12-20): lash outer end, her left tip, her right hairline

Output `color_r6/work/final_r6c.npz` (2,207,594 faces, keys/dtypes as r5h, open / non-manifold 0 / 0, zero-area 0). Rebuild: `color_r6/tools/run_r6c.sh` (from final_r5h; steps were run one by one, the script was not re-run end to end).
Pictures: `renders/r6c/eyes_close.jpg, face_close.jpg, hairline.jpg` (all three looked at).

| Row | State | Evidence | Script |
|---|---|---|---|
| Her right eye: patch 1 mm past the outer corner | NOT FIXED | patch 8,225 -> 9,254 faces, 19.45 -> 11.41 mm2 after; band now x -2.55..2.38. The 4-5 teeth are still there in clay and in black at L35 and L60 | e0.py `OUTER_L=1.0`, e1_membrane.py, e2_band.py |
| Her left eye outer tip (frill, dot, fleck) | PARTLY | frill 0.90 + 1.22 mm2 -> skin, fleck 0.01 mm2 -> black; at R35 / R60 the tip still has a skin-coloured bead and a rough end | rt_r6c_tip.json |
| Iris touching the band | kept | as r6b | - |
| Hairline, her right side: one spline | DONE, 2 small faults | 4.54 mm2 skin -> black, 0.82 mm2 black -> skin; the steps down the temple are gone; two small ragged chips left near the top of the temple | h1_hairline.py, rt_r6c_hair.json |
| Hairline, her left side: one spline | NOT DONE | no spline drawn; edge is as r5h (smooth in the grid, one small step) | - |
| rt5 parting | kept | not touched | - |
| bare_edge --fix | NOT RUN | - | - |
| leak_sheet, self-crossing at the lids | NOT RUN / not measured | - | - |

Gates, her head (r5h -> r6b -> r6c). r6c is WORSE than r6b on every one:
- bare_edge: HOLD 35 / 23.85 mm2 / 79.8 mm -> 22 / 15.23 / 46.0 -> 26 / 18.78 / 50.7. New at her right hairline: black on skin clay 1.33 mm2 at [-39.37,-43.24,132.85]; the old one there grew 1.10 -> 1.36 mm2. The rest of the rise was not traced.
- clay_check (exit 2): uncoloured 2.863 -> 1.113 -> 1.576 mm2; spill 5.135 -> 3.446 -> 3.565; off-crease 6.45 -> 7.475 -> 8.55.
- face_gate: no verdict (face rejected "eyes not level", 0 of 0).
