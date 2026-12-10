# Anime / sculpted-eye figurine: the A-Z method (from anime_elf_staff, 2026-12-10)

Owner, 2026-12-10, at A15: "Not perfect but workable please save how we made a-z all lessons so we can do quickly in
next models". This job took A1 -> A15 (about 25 owner rounds in one day). This page holds what finally worked, in
order, so the next anime / chibi model with SCULPTED lashes can be done in 1-2 rounds.
Job folder: `projects/anime_elf_staff/` (tools in `work/tools/`, briefs/reports `A*_BRIEF.md`, `A*_REPORT.md`).

## 0. The five rules that would have saved 12 rounds
1. **Look at the grey clay FIRST** (PROVEN T0). If Tripo sculpted the lashes (spikes, wings, lower bumps, lid ridge),
   colour ONLY by the clay. A1-A5 designed lashes from the art and then from the texture: 5 rounds refused
   ("jagged", "follow the clay").
2. **Eye = 3 objects, decided by geometry, in round 1** (A9-A10 owner rule):
   - EYEBALL = surface on the fitted eyeball sphere -> WHITE, except the iris disc (black) and the catchlight (white).
   - LASH OBJECT = clay off the sphere and raised, connected to the lash line -> ALL BLACK: spikes, wings, the pockets
     between spikes down to the eyeball, upper AND lower lashes, inner AND outer corners.
   - Everything outside the lash outline -> SKIN.
   No skin inside the lash outline, no skin inside the eye, no black inside the eye except iris + lash.
3. **Compare with the art for the white**: in this art the white goes out to the lash ring on the OUTER side of both
   eyes (A11). Read the art for where the white ends before cutting.
4. **A new round never undoes what the owner accepted** (A11 turned accepted black wings back to skin; A12 restored only
   the upper half; A13 finally restored it all). Keep the last accepted mesh as a FIXTURE and check
   "accepted-black now skin = 0 mm2 (all faces, hidden too)" before sending.
5. **Hard time box + checks before sending**: 10 min per spot round; at the box, deliver what exists. Never skip the
   checks (A14 skipped them and the owner found the hairline in A15).

## 1. Order of work (target: 2 rounds)
| Step | What | Tool to start from (copy, change numbers only) |
|---|---|---|
| 1 | Intake, 150 mm, fragile audit at -45, pause plan; ask the owner about merges/splits | `a1_probe.py`, `a1_pause.py`, `a1_merge_scan.py` |
| 2 | Thin props (staff): separate part, round rod 4.0 mm + round sockets 4.3 mm, hidden collar stop + key, fit coupon. D-flats and sleeves were refused (visible, "look like mugs") | `a2c_build.py`, `a2c_coupon.py` |
| 2a | **Props: KEEP Tripo's sculpt, replace only the shaft** (owner 2026-12-11 on the blind-test wand: "This wand looks perfect to art see how them made perfect want in one shot"). The test pipeline (`Documents/claude 3d model color/artcolor/staff.py`, 622 lines) did it in ONE run: (1) pole axis = PCA of the red faces + line through least-squares circle centres of clean 2 mm sections; (2) the wandering Tripo shaft is REPLACED by an ideal cylinder of constant radius, ornaments (moon, ball, gold neck rings, ribbons) keep their ORIGINAL surface; (3) staff faces = flood fill through red/gold material from the pole, gold only beyond the pole span (coat trims never taken), opening drops paint bleed, enclosed islands filled; (4) staff/body split by a voxel distance field (Voronoi bisector where ribbon touches hair, small gap both sides); (5) manifold3d: body = solid - staff - cylinder(r + 0.20 clearance), staff = ornaments + cylinder, split A/B by a plane inside the lowest fist (pin/socket), colour labels carried by face provenance. Our A17-A17x (24 rounds) REDESIGNED the ornaments in Blender and looked CAD. Its own report still flagged thin walls (0.00 mm at z 113-115, ribbons) and gold slivers at the ribbon tops: run the fragile check on it | `claude 3d model color/artcolor/staff.py` |
| 2b | Multi-colour props (A17i, wand): join red and gold parts with ONE plain union and colour faces by source part. Never cut a pocket into one colour (red - gold) and union it back: the pocket walls coincide with the other surface and leave 0.001-0.3 mm slivers at every colour joint (ray check showed 50-200 thin faces, all gone with the plain union) | `a17i_build.py`, `a17i_thin.py` |
| 2c | Prop sizes given in "x D" (shaft diameters): read D from the model, never assume it. The elf staff's visible shaft is SHAFT_R 2.25 (D = 4.5 mm), not the 4.0 mm rod in the fists; A17n-A17p converted with 4.0, so every neck part came out 11 % small until A17q measured it | `a17q_prof.json` |
| 2d | Match a turned prop to the ref by MEASURING, not eyeballing: render ours at the ref's camera and px per D (auto re-scale until D within 3 %), one gold/red join rule on both images, centre line fitted on the cylinder rows only, width = full run (2 x right half where a ribbon/knot spoils the left edge), features found from the profile; table ref / ours / %. Ref rows mixed with other parts stay unreliable: say so | `a17q_measure.py` |
| 3 | Strength add-ons: hair tips >= 3.5 mm2 (shells, tips 0.5 mm blunter), cape/skirt thickened inside | `a2d_build.py` |
| 4 | Grey-clay sheet of face, buttons, buckles, trims at yaw 0/+-35 next to the art; mark each SCULPTED or SMOOTH | `chest_q.py` (CLAY / NOW panels), `rv.py` |
| 5 | Face frame + height map 80 px/mm (relief = h - grey_opening 0.7 mm) | `a6_probe.py`, `a6_eyes.py` |
| 6 | Eyeball sphere fit per eye (iterated, tol 0.3 -> 0.08 mm; seed the 2nd eye from the mirrored 1st; sclera points only). Opening = within 0.2 mm of the sphere (0.6 mm where the fit is poor, e.g. eye_R outer/inner-lower) | `a9_clay.py` (family `color_r14/eyemap.fit_sphere`) |
| 7 | Lash object = off-sphere raised clay connected to the lash line, closed 0.3 mm; ring interior = fill-holes(lash + sclera + iris) closed 0.8 mm | `a11_eyes.py` |
| 8 | Paint: eyeball white out to the lash ring, iris disc + one catchlight on the art's side, lash object all black (A10 outline incl. lower lashes + both corners) | `a12_merge.py` (`LOWB=99` = whole outline), `a13_restore3d.py --fix` (hidden walls), `a14_fix2.py` (spike + corner pocket) |
| 8b | OUTER CORNER liner (owner: "connected same and smooth see art"): one solid black shape from the upper wing round the corner into the lower lashes, bumps sticking out. Designed band in a frame turned to the corner normal (~yaw +-35): inner edge = sphere silhouette, width 1.0 mm at the apex, cosine taper to 0.3 mm at 70 deg down, 0 at the wing; fill enclosed pockets. Do it on the eye with the better sphere fit, then MIRROR it in 2D to the other eye (fit by iris centre + apex). Failed: band on the sphere edge only (no visible change), front-view closing 1.1 mm (merged the upper spikes) | `a16c_liner.py`, `a16d_mirror.py` |
| 9 | Black/white line at a corner pocket = one smoothed cut on the sphere silhouette (no hairline) | `a15_corner.py` |
| 10 | Brows: family `brow_trace.trace` (membrane base, plateau core + hole fill); every plateau face incl. walls white | `a9_clay.py` (brow part), `a7_brows.py` |
| 11 | Trims / borders / buttons / buckles by shape (PROVEN C6/C7): shoulder edge = 0.7 mm gold along the raised clay edge, joined at both ends | `a11_shoulder.py`, `a7_buckle.py`, `a5_cuff.py`, `a5_button.py` |
| 12 | Islands: enclosed skin/white islands in the lash -> black | `a10_islands.py` |
| 13 | Checks (below), then ONE face render + ONE body render + art-vs-model, send | `a12_check.py`, `a13_render.py`, `a11_render.py` |
| 14 | After the OK only: compact_paint, colour_cleanup, export, gate, fragile gate; ASK before READY; check_ready | PROVEN "Print files" |

## 2. Checks before every send (all must be 0.000 mm2 per eye, front view + 3D)
1. skin inside the ring (eyeball + lash);
2. skin or white inside the lash object;
3. black inside the ring that is neither iris nor lash (an accepted lash-clay pocket is listed by name, e.g. A15 eye_L
   0.693 mm2);
4. skin inside the last ACCEPTED lash outline (fixture), incl. hidden faces;
5. spike-tip scan: every spike tip black (A13 missed one on eye_R);
6. render clay | before | after at 80 px/mm of every spot the owner circled.
Checks count only faces the front view sees within 0.8 mm of the surface; step 4 also runs on all faces (3D).

## 3. What failed (do not repeat)
| Tried | Result |
|---|---|
| Lashes designed from the art (liner width, strokes) | A1-A4: "jagged", sat beside the clay |
| Lashes from the Tripo texture | double lash + specks (A3) |
| Relief mask alone (no sphere) | ragged with holes (A3c) |
| Sphere rule applied before the lash object | eye white turned skin (A9 circles) |
| "Lid clay outside the ring -> skin" | undid accepted black wings (A11 -> A12) |
| Front-view morphological closing of the corner | merged the upper spikes, pockets stayed (A16b) |
| Restoring only the UPPER lash outline | lower lashes + corners stayed skin (A12 -> A13) |
| Telling the worker a white triangle is black without checking the sphere | it was eyeball; owner circled it (A10) |
| PartField for features | big regions only; skip (TOOL_WATCH) |
| ~80 new a*_ scripts, one per round | slow; next job: ONE chain script with numbers at the top (PROVEN T7) |

## 4. Coordinator rules learnt
- Speak to the owner with a picture: a CLAY | NOW pair with a red line beats words ("what is chest question?").
- Save every owner circle image as `work/renders/owner_circles_<round>.jpg` and quote the owner's words in
  `docs/OWNER_REQUESTS.md`.
- Brief = the spot, the rule, the tool to copy, the checks, the outputs, a hard time box. Say which eye by the viewer's
  side AND by the worker's name (eye_L / eye_R).
- Read the worker's render yourself before sending; state what was NOT checked.
- Print-ready only after the owner's OK and after asking (T5).
