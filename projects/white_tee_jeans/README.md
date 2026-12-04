# white_tee_jeans: Pixar figure, white T-shirt + jeans (2026-12-04)

Owner sent Pixar art with "Make 3 mode of this" (read as: make a 3D model). Input: `input/front_owner.jpg` (local only).
JOB.yaml: figure, pixar, 120 mm; palette Apricot skin, Black (hair, beard, brows, watch), Pure White (T-shirt, shoes,
teeth, eye whites), Royal Blue jeans (owner to confirm vs Light Blue). 4 colours = 4 heads, no swaps expected.

## Art checklist (docs/ART_CHECKLIST.md) on the owner's art
- Fingers: both hands in pockets (thumbs/fingers at the pocket edge); no free hand to count. OK as a pocket pose.
- No bindi / mole. Hair a solid mass (textured top). Whole figure in frame. Pixar chibi: yes.
- FAIL: ripped jeans with white threads (RULES 3.2 plain clothes). Beard edge fuzzy (RULES 3.3).

## Art edit (ChatGPT in Chrome, owner's account, chat "Edit image clothing beard"), one edit off the pristine input
- Prompt: jeans plain solid blue, no rips/holes/threads, same cuffs; beard + moustache one solid black shape with a
  smooth outline; everything else exactly the same.
- Result `art/front_chatgpt_v1.png` (1265x1244), compare `art/compare_chatgpt_v1.jpg`: jeans plain; beard solid.
  Change to flag: a small skin gap now separates the lower lip from a small chin tuft (was one full beard).
- Waiting: owner approval of this file + the Tripo spend (HD ~70 cr as on the bust). Nothing spent.

## 2026-12-04: owner "Let that patch be in pant" -> keep the jean rips
- New ChatGPT edit off the pristine input (chat "Edit Image Details"): rips kept in the same places and size, drawn as
  clean bold patches (light patch + 3-4 thick white threads, no frayed fibres); beard solid black.
  `art/front_chatgpt_v2.png` (1254²), compare `art/compare_chatgpt_v2.jpg`.
- Print plan for the patches: Pure White on the Royal Blue jeans (no cream spool): white bars with blue between them.
- ChatGPT again opened a skin crescent under the lower lip above a chin tuft, though the prompt asked to keep it
  filled. Flagged to the owner. v1 (plain jeans) kept in art/.

## 2026-12-04: owner "Ok 3d model" -> art v2 APPROVED + Tripo spend
- `approved/white_tee_jeans_front.png` = art/front_chatgpt_v2.png.
- Tripo Studio HD Model (Ultra mesh, 4K, Remove Lighting, PBR, 5M), task 43542960-91af-475d-9a08-3e3b6bbb2658,
  70 credits (910 -> 840). models/tasks.json (local; copy here).

## 2026-12-04: model (task 43542960)
- GLB `models/white_tee_jeans_43542960_textured.glb`: 145 MB, 4,874,702 faces, 4K texture (sha256 in models/glb.sha256).
- Intake (`fig.py measure`): 43.51 x 46.61 x 120.0 mm; 0 open edges, 1 non-manifold edge, 1 body; soles 88 % on the
  floor; texture 48 % shadow-dark (hair/beard), 10 % blown out.
- `mesh_fix.py intake/mesh.npz intake/mesh_fixed.npz`: 0 open, 0 non-manifold, 2 bodies = main + an 8-face 0.05 mm
  speck at the back of the hair (drop at specks).
- Face: eyes 14.3 mm apart; intake's "openings" 2.8 x 2.6 mm are the IRIS domes, not the eye whites (Pixar eyes are
  far bigger): trace the openings on the clay before designing. Teeth sculpted (opening 10.5 x 1.5 mm).
- Sculpt matches the art: patches are raised bars on the jeans, pockets with hands, watch, sneakers, beard textured
  with the skin gap under the lip and chin tuft, full moustache. Texture puts a skin patch on the shirt back at the
  waist (bleed): colour from geometry.
- Sent intake/front-clay.png + intake/sides-texture.png. Next: owner OK -> colouring (figurine-colorize).

## 2026-12-04: owner "Kk color" -> colouring round 1
Working dir `color/` (teal_shirt_bust tool chain, adapted). Labels 0 skin Apricot #E6BAA8, 1 Black #0E0E10,
2 Pure White #FFFFFF, 3 Royal Blue #01387B. 4 colours = 4 heads, no swap.
1. `tools/make_printable.py` -> printable.npz (1,499,996 faces, 43.51 x 46.61 x 120 mm, watertight, 1 body);
   `tools/sample_texture.py` -> face_rgb.npy; `tools/facecam.py` (whole figure 8 px/mm, face window x -22..22,
   z 66..112 at 80 px/mm -> r2/face_id.npy); `tools/texcam.py out.png X0 X1 Z0 Z1 PPM STEP [--back]` = any texture window.
2. `tools/label_fig.py`: crease-aware alpha-expansion graph cut (bust energy), prototypes = fixed hexes + texture
   medians; region limits: black only z > 64 or the watch strap box (x 7-14, z 41-47; a first box from x 10 left the
   strap half blue/white), skin z > 35, white z < 69 or the eye/mouth windows, blue z 4-45. The jeans rips print WHITE
   (owner "Let that patch be in pant"). Result: skin 2342, black 6457, white 2769, blue 1695 mm2.
3. `bash tools/chain.sh`: `design_fig.py` (front camera, Pixar eyes RULES 4.9 + teeth) -> contour_split --t-iter 10 ->
   decal_refine (eye + teeth windows, 2 levels, clean-everywhere 0.15 mm2) -> `protect_fig.py` -> final/white_tee_jeans.npz.
   - Eyes: opening = the texture eye region (white + iris + lash), one component per eye: R x -11.3..-3.5, z 85.6..90.7;
     L x 3.3..11.5, z 85.2..90.4. Black upper lash 0.45 mm measured across the lid (vertical band x sec(slope)),
     tapering to the inner corner and dropped where < 0.25 mm (a hairline down the steep inner edge does not print);
     outer flick kept. Iris r 0.52 x opening (2.41 / 2.46 mm), centred between the lids so it touches both; gaze
     symmetric about the head midline (x -0.05) with the art's mean inward offset 0.43 mm: iris x -6.68 / 6.58.
     Catchlight r 0.3 x iris, upper right (+x) on both eyes. Tried first: a lash by edge distance (EDT from the upper
     edge) -> black blobs at the outer lower corners; a plain vertical band -> a hairline along the steep inner edge.
   - Teeth: one crescent fitted (deg 4, corners pinned) to the texture teeth: x -5.98..4.72, 13.95 mm2, 1.65 mm high.
4. `bash tools/run_r1.sh`: export -45 deg -> gate --slice -> verify -> READY (owner's Grandpa project as settings) -> previews r1.
Deviations from the art: brown irises printed black (rule 4.9); dark-brown hair/beard print black; the jeans' rip
threads print white; skin Apricot.
- Round 1 result: gate r1 GATE PASS (spec, circles, objects, readback, autocheck 160 findings / 0 leaks >= 0.5 mm2 with
  no declared regions, print_gate --slice at -45 deg). verify_3mf PASS on the export and on the READY file (trimesh
  loads the READY file; the bare export gets the usual no-second-opinion warning): watertight, 1 body,
  43.51 x 46.61 x 120.00 mm, 2,047,208 faces; Black 51.8 %, White 21.1 %, Apricot 20.4 %, Royal Blue 6.7 % of faces.
  Tilt -45 deg, 0 pauses, hand paint 0 mm2. READY `models/print_ready/WhiteTeeJeans-U1-tilt45-READY.3mf` (owner's
  Grandpa project settings). Not opened in the Snapmaker Orca GUI. Fragile gate not run (no glasses or free thin parts:
  hands are in the pockets). Previews `renders/r1/`. Sent to the owner 2026-12-04.
- 2026-12-04 owner "Ok": round 1 approved for printing.

## 2026-12-04: owner circles round 1 "Few edges not colored it will be visible skin from upside downside" -> round 2
Circled: the inner tips of both brows and the moustache's end at the figure's left mouth corner. Cause: the brows and
moustache are RAISED PADS; the texture paint ends short of the pad at the brow tips, and the front-camera design only
repaints front-facing faces, so pad walls and the moustache underside kept skin.
- `design_fig.py`: brow pad rule on the front camera: height above a grey opening (disk r 2 mm) of the depth map
  > 0.30 mm, connected to the brow, plus its steep rim (slope > 1.5), union smoothed -> black (R 1.11, L 0.86 mm2).
  Threshold from `renders/pad_tips.png`: pads 0.35-0.5 mm, the skin between the brows ~0.25 mm (0.12 painted ragged
  black onto it).
- `grow_features.py` (after design, on pre.npy; also writes the grown faces into r2/face_cls.npy so decal_refine keeps
  them): brows: wall faces only (normal y > -0.6), never across a concave crease > 30 deg, 10 rings; inner-tip zones
  (|x| 1-4.2): 3 rings across any edge onto down-facing skin (sculpted strand ends under the tips); moustache: only
  the UNDERSIDE (normal z < -0.15) in the corner zones |x| 3-7.5, tapering in (no step).
  Failed first: relief-from-smoothing grow (spread onto the brow-ridge skin); moustache grow over the whole width
  (covered the upper-lip skin strip with ragged black); corner zone with a hard x edge (a visible step).
- Owner circles saved as fixtures in circles.json (r2-brow-R-tip, r2-brow-L-tip, r2-moustache-corner-L, not:skin
  r 0.3 mm): 3/3 PASS on the export and the READY file (skin 0.010 / 0.003 / 0.000 mm2).
- Gate r2: GATE PASS (circles 3/3, autocheck 159 findings / 0 leaks, sliced at -45 deg). verify_3mf PASS on both
  files: watertight, 1 body, 43.51 x 46.61 x 120 mm; Black 52.2 %, White 21.1 %, Apricot 20.0 %, Royal Blue 6.7 %.
  0 pauses. Previews renders/r2/, above/below views color/renders/c_above.png, c_below.png (working file dr.npz).
  r1 files in models/old_r1/, the first r2 try in models/old_r2a/.

## 2026-12-04: 130 mm (owner: "130 mm"; sizes are 130 / 150 / 180 only)
- `color/final/white_tee_jeans_130.npz` = round 2 labels x130/120; circles.json fixtures scaled (120 copy
  circles_120.json); JOB.yaml height 130 (120 copy JOB_120.yaml). `bash color/tools/run_130.sh`.
- Gate r3 FAIL first: one island 0.56 mm2 at (-9.87, 1.31, 47.28) = the figure-right inner forearm seen from the back
  through the arm/tee gap (0.48 mm2 at 120 mm, areas x1.17 at 130). Real arm skin: declared in declared.json. Gate
  PASS after (circles 3/3, autocheck 166 findings / 0 leaks / 1 declared, sliced -45 deg). verify PASS both files.
- 47.14 x 50.50 x 130.00 mm, 109.4 mm on the plate at -45 deg, 0 pauses. T1 Pure White #FFFFFF, T2 Royal Blue
  #01387B, T3 Apricot #E6BAA8, T4 Black #0E0E10. Faces: black 52.2 %, white 21.1 %, apricot 20.0 %, blue 6.7 %.
- READY `models/print_ready/WhiteTeeJeans-130mm-U1-tilt45-READY.3mf`: support enforcer on the soles (owner rule,
  287 mm2) and 0.20 mm layers below 65 mm, 0.16 mm above (front of the face starts at 66.6 mm tilted). Sliced by the
  Snapmaker Orca CLI: 318 layers at 0.20 below 64, 271 at 0.16 above 66; 6 h 18 min (all 0.16: 7 h 25; all 0.20:
  5 h 53). With the enforcer the slice has +27 to +67 % support in the first 15 mm (+0.9 g, +5 min).
- Previews renders/r3_130. Not opened in the Orca GUI. 120 mm files in models/old_r2_120/.

## 2026-12-05: benchmark inputs restored (disk clean-up had deleted them)
- GLB = the owner's ORIGINAL download (sha1 b92f423b20132594 = JOB.lock.yaml). `bash color/tools/restore_inputs.sh`
  (steps intake, printable, label, r1, r2, s130; ~11 min wall on a shared PC) rebuilt: color/printable.npz
  (1,499,996 faces / 749,756 verts), face_rgb.npy, r2/face_id.npy, materials.npy (graph-cut log identical: skin 2342.2,
  black 6456.5, white 2768.5, blue 1695.2 mm2), color/r1keep/white_tee_jeans.npz (round 1 = design_fig.py from commit
  32ac097, no grow: 2,047,158 faces, original 2,047,208), color/final/white_tee_jeans.npz (round 2: 2,047,718 faces,
  original 2,047,768) and color/final/white_tee_jeans_130.npz (x130/120).
- Intake re-run WITHOUT --job into intake_restore/ (JOB.lock.yaml and intake/measure.json untouched): same sha1,
  faces, size, open edges 0, non-manifold 1, soles 204.9/233.9 mm2; the face detector now gives interocular 14.29 mm
  (14.32 on 12-04) on the same bytes = intake code drift, not data.
- Fidelity: printable vertices = the original within float32 rounding (7.6e-6 mm, vs Codex's archived scaled copy
  figurines-codex/projects/replay_round2_baseline/white_tee_jeans/figure.input.npz). r1keep vs that copy: label
  agreement 100.0000 % by area, 10 faces / 0.002 mm2 differ at the right eye's inner corner. final_130 vs the paint
  decoded from models/print_ready/WhiteTeeJeans-130mm-U1-tilt45-READY.3mf: per-head area identical to 0.001 %
  (White 20.900, Royal Blue 12.774, Apricot 17.460, Black 48.867 %), 100.000 % nearest-face agreement, 10 faces
  < 0.01 mm2 differ. NOT byte-identical: the design vote differs by 1-2 faces (pre.npy 3783 vs 3785 changed in r1,
  4571 vs 4572 in r2; face_cls 49210 vs 49211 px), so decal_refine makes 50 fewer sub-faces; most likely the GPU
  raster of r2/face_id.npy (not proven). New sha256: r1keep 4d885376fbb7645e..., final_130 b57402e30e459b4a...
- Checks: circles.json on final_130 3/3 PASS (skin 0.009 / 0.001 / 0.000 mm2); circles_120.json on final 3/3
  (0.010 / 0.003 / 0.000 = the round 2 numbers above); r1keep 0/3 (as Codex's baseline). Benchmarks: SESSION_LOG.
