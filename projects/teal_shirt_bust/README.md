# teal_shirt_bust: semi-realistic bust, man in a teal shirt, arms crossed (due 2026-12-08)

- Input: `input/owner_render.jpg` (1024², owner 2026-12-03 night: "make a 3d model for this it need to be delivered witin 8th").
- Precedent: `projects/cap_bust` (realistic bust render -> cleaned art -> Tripo Studio H3.5 -> approved on the first colour pass).
- JOB.yaml: bust, semi_real, 120 mm. Palette: Apricot skin, Black (hair, beard, brows, irises), Pure White (eyes, teeth),
  shirt = Royal Blue until the owner confirms (no teal spool), Yellow gold (watch case, bracelet, ring).
  Plan: 5 colours; gold sits low (arms), white high (face) -> one head swap gold -> white, to be checked at the tilt.

## Art (fal `edit_render.py`, gpt-image-2 edit, -q medium, cents)
Every edit branches off the pristine `input/owner_render.jpg`.
- `art/front_clean_v1.png`, `v2`: stubble -> one solid black beard (full jaw), solid side hair, stud removed, plain shirt.
  Reads much heavier than his light stubble.
- `art/front_clean_v3.png`: solid moustache + chin beard only, jaw stubble removed, same other fixes.
- `art/beard_options.jpg`: A = v1, B = v3, C = original. Sent to the owner with the Tripo spend question.

## Status
No credits spent. Waiting on: beard option, shirt spool, Tripo spend (H3.5 ~60 cr, as cap_bust).

## 2026-12-03: owner "Why fal use chatgpt in chrome" + "Just reduce the side of beard"
- Art fixes go through ChatGPT in Chrome (rule 2026-11-30); the fal edits above were a mistake (cents, discarded).
- ChatGPT (owner's account, chat "Edit Image Details"), one edit off the pristine input: solid trimmed black beard,
  full moustache + chin, SIDES thin (slim band along the jaw to the sideburns), solid side hair, stud removed, plain teal
  shirt -> `art/front_chatgpt_v1.png` (1254²). Compare: `art/compare_chatgpt_v1.jpg`. Shirt came out a brighter teal.
- Waiting: owner approval of this file + Tripo spend (H3.5 ~60 cr) + shirt spool.
- 2026-12-03 ~21:35 owner: "Yes go i have grass green on light blue" -> art APPROVED (`approved/teal_shirt_bust_front.png`
  = art/front_chatgpt_v1.png) and the Tripo HD spend (~60 cr). Shirt spool: Grass Green or Light Blue (owner has both;
  pick in colouring against the teal, owner to confirm).
- 2026-12-03 ~21:40 Tripo Studio HD Model (Ultra mesh, 4K, Remove Lighting, PBR, 5M), task bb7caf77-28d5-4038-8547-69d2027fe2b9,
  70 credits (980 -> 910; the button showed 70, owner had been quoted ~60). models/tasks.json.

## 2026-12-03 ~21:50: model (task bb7caf77)
- GLB `models/teal_shirt_bust_bb7caf77_textured.glb`: 146 MB, 4,917,168 faces, 4K texture (sha256 in glb.sha256).
- Intake (`fig.py measure`): 92.81 x 63.57 x 120.0 mm; 0 open edges, 0 non-manifold; 4 bodies = main + the 3 placket
  buttons (~2.6 mm separate shells at x~0, z 25-52). Base 97 % flat on the floor. Texture 14 % shadow-dark.
- Face: eyes 12.3 mm apart, openings L 7.97 x 1.82, R 8.75 x 1.98 mm. Teeth sculpted and visible; intake's mouth finder
  said "closed" (it locked on the moustache): ignore.
- Sent `models/model_check.jpg` + `models/tripo_viewer.png`. Next: owner OK on the model, shirt spool, then colouring
  (figurine-colorize; cap_bust chain as the precedent).
- 2026-12-03 ~22:00 owner: "Free retry" -> Studio Free Retry on task bb7caf77 (0 cr, balance stays 910; Studio keeps the same
  task id). `models/teal_shirt_bust_bb7caf77_retry1_textured.glb`, 4,836,048 faces, 93.58 x 62.04 x 120 mm, 0 open edges,
  1 body (buttons joined), base 97 %. Eyes open L 7.12 x 2.92, R 6.6 x 2.65 mm (first: 1.82 / 1.98); teeth opening
  13.4 x 2.4 mm found. Intake `intake_retry1/`, lock `JOB.lock.retry1.yaml` (JOB.lock.yaml still = first model).
  Compare `models/compare_first_retry.jpg` sent; owner picks.

## 2026-12-03/04: owner "Model 2 shirt army green" -> colouring (retry GLB, Army Green shirt)
Working dir `color/` (cap_bust tool chain, adapted). Commands, in order:
1. `tools/make_printable.py ../models/teal_shirt_bust_bb7caf77_retry1_textured.glb 120 1500000` -> printable.npz
   (1,499,844 faces, watertight, 1 body, 93.58 x 62.03 x 120 mm); `tools/sample_texture.py` -> face_rgb.npy; `tools/facecam.py`.
2. `tools/label_bust.py`: graph cut, 5 labels (0 skin, 1 black, 2 white, 3 green, 4 gold) with region limits; gold only
   at x > -1.2, z < 25 (x > -3 left a gold strip along the cuff hem, gate r2).
3. `bash tools/chain.sh`:
   - `clean_bust.py`: collar shadow behind the neck (y > 5.5, z 66-84) -> skin (y > 2 ate the sculpted beard behind the
     jaw; |x| < 13.5 left slivers); nostril specks; black/skin share-field smoothing (8 passes, 150 in the sideburn/jaw
     band: stubble speckle); green/skin collar smoothing; islands < 2 mm2.
   - `design_bust.py` (front camera 80 px/mm): 0.2 mm one-hot smoothing; eyes traced on the CLAY (`renders/eyeR.png`,
     `eyeL.png`: openings 6.84 x 1.53 and 6.27 x 1.42 mm; intake's eye corners were 2 mm too high, they hit the brows);
     iris r 1.18 = 0.8 x mean opening, same gaze (0.58 from the -x corner, as the sculpted domes), 0.22 mm lash, no
     catchlight; teeth crescent pinned at (-4.2, 80.85) and (5.3, 81.3), 9.25 mm2; mouth black -> skin, moustache
     rounded. The vote onto faces only takes front-facing faces (else beard pixels reached the neck silhouette).
   - contour_split `--t-iter 10`; decal_refine (eyes, teeth windows, 2 levels, `--clean-everywhere --min-mm2 0.15`);
     `protect_bust.py` adds the designed windows as npz `protect` for the gate's autocheck.
4. `fig.py export JOB.yaml models/print color/final/teal_shirt_bust.npz --tilt -45`: tilted -45 deg, ONE pause
   (~67.7 mm, window 53.1-82.3 mm): T4 Yellow -> Pure White. T1 Army Green, T2 Black, T3 Apricot. Hand paint 0 mm2.
5. `fig.py gate ... --slice`: r1 FAIL (no circles/objects files; 29 autocheck leaks), r2 FAIL (13: lash/teeth now
   protected; left: edge-on views of the 2.4 mm jaw band, beard back edge, hand edge = foreshortening; gold strip on
   the cuff hem = REAL, fixed in labels).
Deviations from the art: shirt Army Green (art teal, owner's choice); brown irises printed black (rule 4.10); watch
dial navy -> black; ear stud removed in the art edit; lips skin.
- Gate r4: PASS (0 leaks; 9 strand findings inside `declared.json` regions, each measured on the mesh: jaw band 3.5-4.5 mm
  wide seen edge-on from the front, beard back edge 4 mm from behind, goatee bar 1.2 mm, strap end at the base).
- Then the collar top behind the neck (ragged green/skin zigzag in the turnaround) was fixed:
  the texture had the collar stand dark; the boundary now follows the sculpted concave neck/collar crease
  (z 80.0 at the centre back, 75.6-75.9 at +-50 deg). `tools/collar_cut.py` cuts the triangles exactly on it with
  `pipeline.contact.split_by_field` (a per-face label staircased along the sliver triangles). Gate r5 on that file.
- Gate r5 on the final file: GATE PASS (spec, circles, objects, readback, autocheck 0 leaks + 9 declared, print_gate
  --slice at -45 deg). verify_3mf PASS: watertight, 1 body, 93.58 x 62.03 x 120.00 mm, 1,862,538 faces, paint codes
  Army Green 39.5 %, Black 30.0 %, Apricot 24.5 %, Yellow/White slot 6.0 % of faces.
- READY file: `models/print_ready/TealBust-U1-tilt45-READY.3mf` (tilt_project.py with the owner's own Grandpa project
  as the settings template, -45 deg, pause 67.72 mm on head 4: Yellow -> Pure White). verify_3mf PASS. Not opened in
  the Snapmaker Orca GUI; the gate sliced the export with OrcaSlicer CLI. Fragile gate not run (no glasses or free thin parts).
- Previews of the exported file: `renders/r1/` (hero_front, turnaround, face_person1, eyes). Sent to the owner.

## 2026-12-04: owner "It's good can you fix the eyes" -> eyes round 2
- Compared with the art (`color/renders/art_eyes.png`): r1 irises printed as flat-topped black blocks (r 1.18 = 0.8 x a
  1.5 mm opening, clipped top and bottom), the 0.22 mm lash was broken with a white sliver above the eye white, and
  the eyes read narrower than the art.
- `design_bust.py` round 2 (r1 kept as `design_bust_r1.py`): lower lid edge -0.2 mm at the middle (opening 1.72 / 1.62 mm);
  iris r 0.97 = 0.58 x opening, resting on the lower lid, top under the upper lid, same gaze; solid lash 0.4 mm on the
  upper lid margin (45 % at the inner corner, tapering to a point), a 0.55 mm flick past the outer corner. No catchlight.
- Deviation from RULES 4.10 (iris radius 0.8 x opening), for this sculpt only: the opening is 1.5 mm, so 0.8 x makes a
  block; owner asked for the eyes to be fixed. Render `color/renders/eyes_r2.png`.

## 2026-12-03/04: owner "Is head direction is different from eyes direction i want them to be same" -> eyes round 3
- Head direction measured on the mesh: mirror plane of the face (front faces, z 76-104), midline x 0.375 at y 0,
  turned 1.75 deg toward +x (symmetry error 0.27 mm). The head is almost straight.
- r2 put both irises at GAZE 0.58 from the -x corner (copied from the art's sideways look): 0.18 mm (R) / 0.14 mm (L)
  further toward +x than the head.
- r3 (`color/tools/design_bust.py`, r2 kept as `design_bust_r2.py`): irises mirror-symmetric about the head plane at
  the mean opening centre in the head frame, at the front of the eyeball: R x -5.22, L x 6.65 (fractions 0.554 /
  0.557). Iris size, lash and white unchanged.
- Run: `bash color/tools/run_r3.sh` (chain -> export -45 deg -> gate --slice -> verify -> READY -> previews renders/r3).
  r2 outputs moved to `models/old_r2/`.

## 2026-12-04: owner "We using this for skin because his photo is dark skin" (spool photo) -> skin Tan
- JOB.yaml palette skin: Apricot -> Tan (#976E52, pipeline/rules.py SHELF). Labels unchanged; re-export only:
  `bash color/tools/run_r4_skin.sh` (export -45 deg -> gate --slice -> verify -> READY -> previews renders/r4).
  r3 outputs moved to `models/old_r3/`.
- "Can you lower his beard": asked which change (cheek line lower / shorter under the chin / both / longer); open.

## 2026-12-04: owner "for bust smaller beard" -> r5, then "Na revet bust it was good before" -> back to r4
- r5: `color/tools/beard_trim.py` (geodesic erosion of the beard from skin boundaries: cheek 2.5 mm at |theta| 40-78 deg,
  neck 4 mm below z 76) in chain.sh after clean_bust. Black 4262 -> 4074 mm2. Gate r9 FAIL (3 leaks: left goatee bar
  strand 0.63 mm2, base island 0.55 mm2) and a real defect: the "neck" sources included the two chin skin pockets beside
  the tuft (they dip below z 76), so 4 mm of beard round them turned skin (lobes with sculpted beard texture).
  A fix (neck = the skin component connected to the low neck) was half-built when the owner reverted.
- Revert: chain.sh line commented out, `color/clean.npy` = `clean_before_trim.npy`, r4 export + READY restored from
  `models/old_r4/` (gate r8 PASS, 0 leaks, 9 declared), r5 kept in `models/old_r5/`. Only change vs r4: the skin's
  display colour in Orca `filament_colour` (and the sidecars placement/plan/print-notes) #976E52 -> #C9AE8F Matte Beige.
  verify_3mf PASS on both. Previews `renders/r6/`. Paint and geometry identical to r4 (gate r8 stands).

## 2026-12-04: owner "We don't do 120mm our options are 130 150 180 and this one is 13cm 130" -> 130 mm
- `fig.py export` does not scale. Round 4 final npz scaled x130/120 -> `color/final/teal_shirt_bust_130.npz`;
  declared.json regions scaled with it (120 copy `declared_120.json`); JOB.yaml height_mm 130. `bash color/tools/run_130.sh`.
- 101.38 x 67.20 x 130.00 mm, tilted -45 deg, ONE pause at 73.37 mm (layer 367; window 57.52-89.22): T4 Yellow -> Pure White.
  T1 Army Green, T2 Black, T3 Matte Beige #C9AE8F.
- Gate r10 FAIL: one island 0.58 mm2 at the figure-left mouth corner = the lip-corner skin seen between the moustache end
  and the goatee bar (0.50 mm2 at 120 mm, just under the 0.5 limit; areas grow x1.17 at 130). In 3D it joins the lip skin
  (28 mm2), lips stay skin (RULES 4.3): declared in declared.json. Gate r11 PASS (0 leaks, 10 declared, sliced -45 deg).
- verify_3mf PASS on the export and on `models/print_ready/TealBust-130mm-U1-tilt45-READY.3mf` (watertight, 1 body).
  Previews renders/r7_130. Not opened in the Snapmaker Orca GUI. 120 mm files in models/old_r6_120/.

## 2026-12-05: benchmark inputs restored (disk clean-up had deleted them)
- GLB = a fresh Studio re-export of task bb7caf77 retry1 (no credits): 143,392,368 B, sha1 9f2bd606ad49d27b
  (sha256 e941e3735e567ead...); the original download was dbc7fde0625be7e7 (JOB.lock.yaml, left as it was).
  Geometry is the same: intake (re-run WITHOUT --job into intake_restore/) 4,836,048 faces, 93.58 x 62.04 x 120.0 mm,
  0 open, 0 non-manifold, 1 body, soles 3055.2/3135.4 mm2 = the lock; printable.npz 1,499,844 faces / 749,912 verts
  equal to the original within float32 rounding (7.6e-6 mm) and every one of the 1,868,758 dr.npz face rows and its
  parent array identical. Face measurements differ slightly (interocular 12.72 vs 12.75 mm, mouth opening) = intake
  code drift (the white tee shows the same on identical bytes).
- `bash color/tools/restore_inputs.sh` (steps intake, printable, label, chain, s130; ~10 min) rebuilt color/printable.npz,
  face_rgb.npy, r2/face_id.npy, materials.npy, clean.npy (clean_bust log identical to chain_revert.log: nape 145.74,
  collar 77.7, skin 3816.1, black 4262.0 mm2), dr.npz (1,868,758 faces = original), dr2.npz, final/teal_shirt_bust.npz
  (1,870,540 = original) and final/teal_shirt_bust_130.npz (x130/120). beard_trim stays off (owner revert).
- Fidelity: dr.npz vs Codex's archived scaled copy of the original (figurines-codex/projects/replay_round2_baseline/
  teal_shirt_bust/bust.input.npz): 100.0000 % label agreement by area, 16 faces / 0.002 mm2 differ at the right eye
  (pre.npy 5313 vs 5314 changed). final_130 vs the paint decoded from models/print_ready/TealBust-130mm-U1-tilt45-READY.3mf:
  per-head area identical (Army Green 72.266, Black 14.276, Matte Beige 12.708, T4 0.749 %), 100.000 % index-wise and
  nearest-face agreement; T4 gold below / white above the 73.37 mm pause consistent on 100 % of 262.54 mm2.
  New sha256: dr.npz 63cf3e2853f83e52... (original 450792d9608bfeca...), final_130 32bf08d6ac242647... (original
  not recorded).
- circles.json / objects.json hold 0 fixtures / 0 objects: nothing to check. Benchmarks: SESSION_LOG.
