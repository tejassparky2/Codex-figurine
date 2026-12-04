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
