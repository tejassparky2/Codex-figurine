# Couple bust 3 — garland exchange (2026-11-17)
Same couple as couple_standing_v2. Input: `input/garland_exchange_screen.jpg`, a phone photo of a laptop screen showing SMP_4007.JPG.
- ChatGPT chat "Create Bust Figurine Image" (the second one). Faces from couple_standing_v2/input/customer_photo_standing.jpg; style from couple_standing_v2/views_bust4/front.png.
- Colours, shelf only: white, black (pheta, hair), Nuclear Red (sherwani; no maroon), gold, Apricot #DEA485, Pink (garlands), a little green.
- Bride hair = long jasmine veni down her back (user rule). The first views had a bun; they are kept in `views/old_bun/`.
- Skin in all views recoloured with couple_standing_v2/skin_to_filament.py.
- Tripo: see tasks.json.

## Views v2 (2026-11-17) — pose-consistent, `views/v2/`
Each view comes from a fresh ChatGPT chat with only `views/front.png` attached and a short prompt:
- right (groom near, faces left) -> `faces_left.png`: the user's own chat "Rotate to ride side and give me right side view of this"
- left (bride near, faces right) -> `faces_right.png`: "Rotate to left side and give me left side view of this. Bride side near camera, both faces looking right. Same pose"
  (the bare prompt returned faces looking LEFT, i.e. a second right view: rejected, kept as left_try1_chatgpt.png)
- back -> `back.png`: "Rotate to back side and give me back view of this. Same pose, don't add any hug"
  (the bare prompt added the groom's arm around her shoulders: rejected)
Skin shifted to #DEA485 with skin_to_filament.py. Sheet: `views/v2/four_views_v2.png`. Awaiting user check before Tripo.

## Views v3 (2026-11-17) — plain dress with borders, `views/v3/`
User: "simplify the dress details ... always plain dress with borders" and "3rd image wrong" (the v2 right view).
- front: ChatGPT edit of views/front.png: "Make the dress plain. Remove all the small designs on the sherwani and saree, keep only the gold borders. Don't change faces, hair, pose or anything else". Faces checked, unchanged.
- sides and back: fresh chat each from v3/front.png, the v2 prompts + "plain dress with borders only".
- The right view (and the v2 one) puts the bride BESIDE and in front of the groom, while the left view puts the groom in front of the bride. The two contradict each other. Proposed: send Tripo front + left + back only.

## Pixar (studio prompt) version, 2026-11-18 — `pixar/`
Customer agreed to Pixar style. Front made in ChatGPT with the Yours3D studio STEP 1 + STEP 2 (POSE-LOCK variant) plus customer notes:
plain clothes with gold borders, maroon -> Nuclear Red, black hair/beard, bride hair pulled back with a long white jasmine veni.
Then edits, each "DO NOT CHANGE ANYTHING ELSE": garlands pink -> red and green -> gold (5 colours: white, red, gold, black, skin).
Side and back views were made one chat per view from the front, with the near person and face direction named.
Sheet: `pixar/views/four_views.png`. Skin shifted to #DEA485 (skin_to_filament.py); `*_chatgpt.png` are the untouched originals.

### Print file (2026-11-18): `print_pixar/output/*_150mm.3mf`
150 mm, 5 filaments, watertight, 1 body, verify_3mf passed. Painted with projects/pixar_paint.py + pixar_face_pass.py (see EXP-090).
Renders: print_pixar/output/*_hero.png, *_turnaround_sheet.png, *_150mm_views.png. Art comparison: print_pixar/compare_final/.
All 5 colours share layers in the head/upper-body band, so this does not print in one piece on the U1 (4 toolheads). Not opened in a slicer.

## Maroon groom version (2026-11-18) — `pixar/maroon/`, `print_maroon/`
Customer: groom's outfit maroon. Filament: Numakers Imperial Red #6E0B05. Standing couple abandoned; garland only.
- Views: each approved ChatGPT view edited in its own chat: "Change every red part of the groom to maroon (deep dark red, like #6E0B05): his sherwani, his turban and his shoes. Keep his face exactly as it is ... Do not change the bride, the garlands, the gold borders, faces, hair, pose, background or anything else." Skin shifted to #DEA485. Approved by user -> `pixar/maroon/approved/`.
- Tripo H3.1 multi-view task 6e467a7b-e596-4933-bb9c-080d0d554ec7 (55 credits, 1040 -> 985), slots Front/Left=faces_left/Right=faces_right/Back. GLB: `pixar/maroon/models/pixar_garland_maroon_h31.glb` (1,974,931 faces). Shared Drive copy of the earlier pixar GLBs: flyclick02 "Figurines Tripo GLB".
- `print_maroon/`: 150 mm, 93.25 x 50.5 x 150, watertight, 1 body, genus 39. Texture strip `output/tripo_texture_strip.png` sent for approval; colouring not done yet.
- Print plan (6 colours on the 4-head U1): T1 white, T2 red, T3 Imperial Red, T4 gold; pause ~45 mm gold->skin, pause ~78 mm red->black. Gold above pause 1 and lips/bindi/tilak above pause 2 print white and are hand-painted. Plan picture: `maroon_plan/print_plan.png` (estimated on the red model).

### FINAL maroon print: OLD Tripo model recoloured (2026-11-18) — `print_maroon_old/`
User preferred the earlier (red-groom) Tripo model: "The old model was good if you can replace groom's red with maroon".
- Mesh: `print_pixar/bust_r.npz` (pixar_garland_h31.glb, 150 mm, 93.09 x 51.15 x 150, watertight, 1 body).
- Colour: `python ../../maroon_paint.py --groom-red-to-maroon` (Tripo texture classified per face, art rules; ~20 s).
  Groom's outfit -> Imperial Red = big red regions on the groom side (+x) that are SMOOTH (normal bumpiness < 0.025;
  measured cloth 0.005-0.016, garland flowers 0.033-0.039) and not ringed by skin/beard (lips), plus shoes (z < 10).
- Print: `BLACK_FLOOR=77.0 python ../../maroon_print_files.py` -> `output/garland_maroon_150mm_U1.3mf` (4 slots) and
  `output/garland_maroon_150mm_6colour.3mf`. Pause 1 41.8 mm (T4 gold -> Apricot), pause 2 77.8 mm (T2 Nuclear Red -> Black).
  Paint gold 36 cm2 (prints white), paint red 2 cm2 (lips, bindi, tilak, top garland flowers; print white). `output/print_plan.json`.
- Checks run: verify_3mf on both (passed), texture-vs-filament comparisons `output/cmp_*.png`, Blender hero/turnaround,
  print/paint map `output/garland_maroon_print_and_paint.png`. NOT yet opened in a slicer; pauses not yet inserted in G-code.
- The new maroon Tripo model (task 6e467a7b, `print_maroon/`) was coloured the same way but is not the chosen one.
- 2026-11-18 later: user chose OLD. Added: no black inside mouths (-> red), hair/beard/brow K-vs-S smoothing (HAIR_SMOOTH_ITER=60),
  headband strip fix, and `maroon_refine.py` (cuts triangles along colour boundaries; 1,935,100 -> 2,040,790 faces, watertight).
  Exports now from `bust_rf.npz`: `MESH=bust_rf.npz LABELS=labels_true_rf.npy BLACK_FLOOR=77.0 python ../../maroon_print_files.py`.
  Pause 1 41.8 mm, pause 2 77.8 mm. Delivery copies in `maroon_delivery/OLD_*`. Face check: `OLD_face_vs_art.png`.
- 2026-11-18 face pass (user: brows, groom eye skin patch, round iris, groom upper lip, no black in mouths, teeth, bride hair edges):
  `python ../../face_fix.py` after maroon_paint (eyes re-read from the texture inside each eye zone: brown/dark -> black,
  neutral grey/white -> white; mouths: black -> red/white, groom inner mouth by depth; moustache meets teeth; hair-edge
  rim -> black; specks). Then `REFINE_ITER=0 python ../../maroon_refine.py` (ITER 2 ate thin eye-white crescents).
  Output: 2,048,584 faces, watertight, pauses 41.8 / 77.8 mm, gold paint 37 cm2, red paint 2.9 cm2.
- 2026-11-18 re-texture: OLD model task 111f22af-7845-410e-85ed-c0a9b529f6a0 (Tripo Studio Texture tool), references =
  the 4 approved MAROON views (Front/Left=faces_left/Right=faces_right/Back), Remove Lighting ON, 4K, 20 credits (985 -> 965).
  Reason: research report (shadow baked into texture causes patches; delight removes it).
- 2026-11-18 FINAL: `print_maroon_delit/` = OLD model re-textured (maroon views, Remove Lighting, 4K). Pipeline:
  maroon_paint.py (HAIR_SMOOTH_ITER=60) -> face_fix.py (eyes from texture, mouths never black, groom mouth surround
  re-read from texture, raised brow rims black, round shine dots) -> maroon_refine.py (vertex colours ITER 0, cut
  positions REFINE_T_ITER 4) -> maroon_print_files.py -> paint_color 3MFs via mesh3mf.write_bambu_project.
  Deliver the *_painted.3mf (Bambu/Orca native paint_color; Orca likely ignores colorgroup per research report).
  2,024,892 faces, watertight, 93.09 x 51.15 x 150. Pauses 41.8 / 77.8 mm. Gold paint 53 cm2 (texture borders wider), red 2.9 cm2.
