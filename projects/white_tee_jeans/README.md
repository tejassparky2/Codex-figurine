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
