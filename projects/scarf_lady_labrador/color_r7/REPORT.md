# Scarf lady, round r7 (2026-12-20, Opus): her teeth corner and eyes. Leaks / hairline NOT done.

Owner on r6c: "Worst why skin patch on theth eyes not matching our semi realstic style and many leaks and uncolored patch".
Input `color_r6/work/final_r6c.npz` -> output `color_r7/work/final_r7.npz`: 2,219,510 faces, keys and dtypes as final_r5, 0 open / 0 non-manifold edges, 0 zero-area faces (min area 2.3e-9 mm2).
Rebuild: `bash color_r7/tools/run_r7.sh` (about 1 min, then the gates). Time: about 58 min against 60.
Not touched: dog, body, brows, black parting, hair. Labels changed only in the mouth-corner box and the two eye boxes.

## Rows
| # | Row | State | Numbers / evidence | Script |
|---|---|---|---|---|
| 1 | Teeth: skin patch on the sculpted teeth at her left mouth corner (r5e rt7/rt8 turned it skin) | DONE | 2.66 mm2 skin -> white: crowns plus their undersides down to the lower lip, one crescent to the corner. `renders/r7/mouth.jpg` mR35 / mR60: white to the corner, no skin patch. Left: a few skin triangles about 0.05 mm on the top edge of the last tooth (below print size) and a square white tip at mR60. | `tools/rt_r7_teeth.json` -> `scripts/auto/retouch.py apply` |
| 2 | Eyes: why the irises looked sideways | FOUND, fixed in part | Seen in the face frame (`look/rt_eyesF.jpg`): the r6c lash band was not a band. In her right eye a black wedge covered the outer third of the eyeball; in her left eye, the inner part. That left white on only one side of each iris. The irises themselves were already in the middle of the almond. | - |
| 3 | Eyes: white fills the almond, irises equal and centred (gaze = head), r = 0.8 x opening | DONE on paint, PARTLY in the pictures | Almond = r5e's clay trace (rt6), smoothed by `e0.Eye`. Opening height at the mid column: her right 1.046 mm, her left 0.876 mm. One radius for both: 0.8 x mean = 0.769 mm, centred on each almond and clipped by both lids. Black inside the almond -> white: 3.68 + 2.14 mm2. Her right eye now reads right (white on both sides; front, L35). Her left eye's sculpted almond is very thin at the inner end (about 0.25 mm), so from the front its iris still sits towards the inner corner. No catchlight. | `tools/r7_eyes.py` -> `tools/rt_r7_eyes.json` -> retouch |
| 4 | Lash = one solid band 0.40-0.45 mm | DONE | 0.42 mm band on the upper margin, corner to corner, ends tapered over 0.3 mm (1.62 + 1.86 mm2). Old band black above it -> skin (0.16 + 4.75 mm2). Specks in a 0.25 mm strip under the lower margin -> skin (0.85 + 0.16 mm2). | `r7_eyes.py` |
| 5 | Her right eye, outer third: sculpted teeth saw-tooth at L35 / L60 | NOT FIXED | Stub sides -> white with deep 1.5 mm reached only 0.29 mm2. At L35 / L60 (`renders/r7/eyes_close.jpg`) a black saw-tooth still shows along the lower edge. These are the solid comb-tooth stubs r6 could not collapse. Paint alone will not clear them: the clay has to be smoothed, or every stub face recoloured by a 3-D test rather than a view. | `tools/r7_stubs.py` -> `rt_r7_stubs.json` |
| 6 | Her left eye, outer tip (skin bead, black frill past the corner) | NOT FIXED | Still a jagged black frill / dashes running from the outer corner to the temple at front, R35, R60. The corner-clear box was taken out for this corner: its first try turned 3.0 mm2 of temple hair skin (caught in `look/rt_eyesF2.jpg`; not in final_r7). | - |
| 7 | Her left hairline (one spline on the outer strand edge, j5 rule / h1_hairline.py) | NOT DONE | time | - |
| 8 | Skin flecks along the hairline near the parting; skin chip at her left temple | NOT DONE | still visible in `renders/r7/hairline.jpg` (hf, hR35) | - |
| 9 | bare_edge --fix / retouch of bare-edge findings | NOT RUN | The 2 top findings are the eyes (row "gates") | - |
| 10 | leak_sheet on her head | RUN | `look/leak_r7/her_0.jpg, her_1.jpg` written, NOT looked at (time) | `scripts/qa/leak_sheet.py --head her=-33,-38,124,11` |

## Gates, her head (r6c -> r7)
| Gate | r6c | r7 |
|---|---|---|
| bare_edge (zone of be.sh) | HOLD 26 / 18.78 mm2 / 50.7 mm | HOLD 25 / 18.01 mm2 / 46.9 mm. Top 2: "skin on black clay" 2.10 mm2 at [-36.1,-39.36,121.91] (her right upper lid) and 1.43 mm2 at [-27.2,-36.18,124.64] (her left upper lid). This is the old lash black cleared to skin above the 0.42 band, where the clay texture is dark: done on purpose for the thin band. |
| clay_check (head box), exit 2 | uncoloured 1.576, spill 3.565, off-crease 8.55 mm2 | WORSE: uncoloured 2.127, spill 4.237, off-crease 10.75 mm2. Not traced to faces; most likely the band moved off the dark comb texture (row above) |
| eye_rules --style semi_real (frames `work/eye_frames_r7.json` = e0.FR; `color_r5/work/eye_frames.json` found no iris in either eye) | FAIL 13 rows | FAIL 14 rows. Both almond traces UNSURE (lid support 0.64 / 0.75 < 0.85). It measures W 1.83 / 3.59 mm against the clay trace's ~4.85 / 3.75 mm, so W, d/W, white sides, lash cover, lash width and L/R rows are measured on a wrong outline. Rows that PASS: catchlight 0, white above the iris 0, lash holes. |
| open / non-manifold / zero-area | 0 / 0 / 0 | 0 / 0 / 0 |

Open question for the coordinator: eye_rules finds a sculpted iris DISC (dish, r 0.652 mm) in both eyes. On her right eye the disc centre is (-0.35, -0.13) from the eye point; on her left eye it is (2.11, 0.35), which is probably wrong because of the bad trace. RULES 4.10 says a sculpted disc wins over "gaze = head direction". I followed the brief (gaze = head, centred). If the disc is real, the irises should sit on it.

## Pictures (all looked at): `renders/r7/`
`checkpoint.jpg`, `face_close.jpg` (front / L35 / R35 / L60 / R60, no clay), `eyes_close.jpg` (clay | paint, 0 / +-35 / +-60), `mouth.jpg` (clay | paint, 0 / +-35 / +-60), `hairline.jpg` (front, +-35).
Still wrong in them:
- Her left eye: black frill past the outer corner towards the temple (front, R35, R60). Its iris still reads towards the inner corner, because the white is a sliver on that side.
- Her right eye: black saw-tooth of the outer tooth stubs at L35 / L60; a small white / black frill at the outer corner from the front.
- Hairline: left side not redone. Skin flecks near the parting and the chip at her left temple are still there.
- Teeth: about 0.05 mm skin triangles on the top of the last tooth (below print size).

# r7b (2026-12-20 20:23-20:52 IST): final_r7 -> `work/final_r7b.npz`, rebuild `tools/run_r7b.sh`
Mesh: 2,226,102 faces, 0 open / 0 non-manifold / 0 zero-area, keys and dtypes as final_r7. Faces outside her head box: labels identical to final_r7 (dog, body, scarf untouched). Brows and the black parting not edited. Irises not moved (centred, as asked; label areas within 2 mm of her left eye identical to r7).

| # | Row (coordinator order) | State | Numbers / evidence | Script |
|---|---|---|---|---|
| 1 | Her LEFT eye: black streak 2-3 mm from the outer corner onto the temple | DONE | Clay looked at first (`look/b*`): smooth temple skin, no ridge, so paint only, no clay_smooth. 0.91 + 0.01 mm2 black -> skin. Temple hair not touched. | `rt_r7b_corners.json` |
| 1b | Her left eye: lash band end = clean taper | PARTLY | The band now ends on the sculpted lash tail. A tiny hook (~0.1 mm) and a white wedge under the tail (0.15 mm wide, the outer canthus) still show at R35 / R60. Tried white -> black under the tail (0.21 mm2, `rt_r7b_lcorner.json`): no visible change, NOT kept. | - |
| 2 | Her RIGHT eye outer corner: small frill + white flecks at the front | DONE in part | Frill under the band end -> skin 0.15 mm2; white flecks between the stubs -> black 0.03 + 0.07 mm2 (front / L35) and 0.23 mm2 seen from below (R35 elev -30); black specks on the lower lid -> skin 0.04 mm2. From the front the corner is now one black taper (`look/b37q.jpg`); a grey-white fleck of ~0.1 mm and a small black/white frill at R35 / R60 remain. | `rt_r7b_corners.json`, `rt_r7b_rcorner.json`, `rt_r7b_rcorner2.json` |
| 3 | Her right lash outer-third stubs (L35 / L60): r6 membrane | TRIED, FAILED | Explicit set: e0.thin_all (VT 1.2, THK 0.9) and not e0.eyeball, eye-frame box from 0.6 mm outside the outer corner to x -0.95, between 0.7 mm under the lower margin and 0.05 over the upper margin: 1731 faces, 1.36 -> 1.20 mm2. Laplace membrane: 710 vertices moved, median 0.019 / max 0.259 mm, eyeball vertices moved 0, 0 zero-area. The saw-tooth outline stayed (the stub tips are tied to the eyeball). | `r7b_stubmem.py` |
| 3b | Fallback: stubs painted black | DONE | The same 1109-face patch -> black, 0.88 mm2 (0.74 from white, 0.14 from skin). No white between the teeth any more at L35 / L60. Still wrong: the band's lower edge is scalloped (black bumps against the skin lower lid, ~0.1-0.15 mm) at L35 / L60 (`renders/r7b/eyes_close.jpg` eL35, eL60). | `r7b_stubblack.py` |
| 4 | LEFT hairline spline on the outer strand edge (h1 rule) | DONE | Side view (R60-like, view -18.68,-31.66,128.5 yaw -44 elev 5): ONE spline on the lower edge of the temple strands, hair band skin -> black 0.66 mm2, face band black -> skin 0.52 mm2; the jagged notch is gone (`look/b14.jpg`). TRIED, FAILED first: the same rule from the FRONT view (`h2_lefttemple.py`): the line was really the cheek silhouette, 7.91 mm2 skin -> black = a black blob on her left cheek at R35-R90 (`look/b11.jpg`); discarded. | `h3_temple.py` |
| 4b | Skin chip at her left temple | DONE | Skin on the lowest sculpted strand of the temple lock -> black 3.53 mm2; checked at R35 / R60 / R90 / R120: no black on cheek or temple skin (`look/b16q.jpg`). | `rt_r7b_tuft.json` |
| 4c | Skin flecks near the parting / hairline | DONE | New shared helper `islands.py`: one-colour islands < 0.6 mm2 inside a box -> the colour around them. Top of her right forehead 11 islands 0.44 mm2; her left temple 8 islands 0.83 mm2. | `islands.py` |
| 4d | Her right temple (not asked, seen in the pictures): ragged chips left by r6c | DONE | Temple top: one short spline, 0.12 mm2. Temple side (hR35): skin chips in the curtain lock -> black 1.91 mm2, black teeth past the sculpted strand edge -> skin 1.96 mm2 (0.5 mm band) (`look/b34.jpg`). | `h4_rtemple_top.py`, `h5_rtemple_side.py` |
| 5 | bare_edge on her head | PARTLY | `--fix` on the hair rows (4, 5, 6, 9, 11, 14, 18) made the hairline more ragged from the front (`look/b21.jpg`): not kept. Kept: the teeth-corner row only (skin on white clay, 0.48 mm2). | `scripts/qa/bare_edge.py --fix-only 15` |
| 5b | Upper-lid "skin on dark clay" rows (old lash shelf): clay follows paint | HER LEFT DONE, HER RIGHT FAILED | 3D line through the finding faces (`lid_line.py`), `clay_smooth.smooth_along` r 0.3 / feather 0.25 / wave 1.0, eyeball vertices (e0.eyeball faces) frozen. Her left lid: 1447 vertices, max 0.165 mm, the 1.43 mm2 row is gone. Her right lid: max move 0.52 mm and it pulled a skin flap across the outer band (`look/b25b.jpg` vs `b25a.jpg`): discarded. The 2.10 mm2 row on her right lid stays: report it. Also tried bare_edge --fix on both lid rows: it repaints 3.85 mm2 back to black = the thick old band again, not kept. | `r7b_lidsmooth.py`, `lid_line.py` |
| 6 | look/leak_r7 and the new leak sheet | LOOKED | `look/leak_r7b/her_0.jpg, her_1.jpg`. Still showing: her right eye outer corner flecks from below (yaw -35 elev -30, reduced by row 2), a thin skin streak where the hair curtain meets her right cheek (yaw -35, elev 0 and -30), small chips at the hairline top-left (yaw 0 elev -30). No leaks on cheeks, nose, lips or brows. | `scripts/qa/leak_sheet.py` |

## Gates, her head (r7 -> r7b)
| Gate | r7 | r7b |
|---|---|---|
| bare_edge (be.sh zone) | HOLD 25 / 18.01 mm2 / 46.9 mm | HOLD 23 / 15.21 mm2 / 41.0 mm. Top: "skin on black clay" 2.10 mm2 her right upper lid (row 5b), "black on skin clay" 1.27 mm2 at her left eye, "white on black clay" 1.25 mm2 her right eye, hairline rows 0.9-1.2 mm2 (fix made it worse, row 5). |
| clay_check (head box) | uncoloured 2.127 (5), spill 4.237 (19), off-crease 10.75 mm2 (7) | uncoloured 0.692 (3; 0.65 of it is two old spots at z ~100, x -14.7, at the scarf edge, not edited), spill 3.401 (13), off-crease 9.325 mm2 (6) |
| eye_rules --style semi_real (work/eye_frames_r7.json) | FAIL 14 rows | FAIL 12 rows. Her right eye: lash cover 1.0 PASS (was 0.917), lash mean 0.28 mm. Her left eye rows are NOT comparable with r7: its paint is unchanged (label areas within 2 mm identical), but the clay trace changed after the lid smoothing (W 3.58 -> 2.48 mm), so iris d 0.53 / d/W 0.21 are trace numbers. Both traces still UNSURE. |
| open / non-manifold / zero-area | 0 / 0 / 0 | 0 / 0 / 0 |

## Pictures (all looked at): `renders/r7b/`
`face_close.jpg` (front / L35 / R35 / L60 / R60, no clay), `eyes_close.jpg` (clay | paint, 0 / +-35 / +-60), `mouth.jpg` (0 / +-35 / +-60), `hairline.jpg` (front, +-35).
Still wrong in them (plainly):
- Her left eye: the iris still reads towards the nose from the front: the almond is ~0.25 mm high at the inner end, so the white shows only on the outer side. Irises were kept centred, as asked.
- Her left eye outer corner: small black hook and a thin white wedge at the tail tip at R35 / R60 (~0.1-0.15 mm, below the 0.4 mm nozzle).
- Her right eye: band lower edge scalloped at L35 / L60 (black stub bumps); a ~0.1 mm grey-white fleck at the outer corner from the front and a small frill at R35 / R60.
- Hairline: small chips at her right forehead corner (front) and a thin skin streak where the curtain meets her right cheek (R35, from below).
- Mouth: teeth are one white crescent on both sides; no skin patch. Done.
