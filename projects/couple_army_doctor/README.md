# Couple: army officer + doctor, semi-realistic full-body preview (2026-11-20)

- **Input:** `input/customer_photo.webp` (pose and outfits). Face references: `input/face_ref1-3.jpg`.
- **ChatGPT (Chrome)**, chat "Create 3D Figurine Render":
  - **v1** (`previews/semireal_v1.png`): semi-realistic resin-figurine render, full body, same pose; plain clothes (no dress print), name plate without text, solid hair, no skin dots, white background, no base.
  - **v2** (`previews/semireal_v2.png`): v1 refined with the 3 face photos (his darker skin, fuller face and jaw; her round face and smile), everything else kept.
  - Face check: `previews/faces_ref_v1_v2.png`.
- **Status:** preview only. Nothing sent to Tripo; no credits spent. Waiting for the owner/customer to approve.

## 2026-11-20 evening: customer approved v1
- The customer's approved image = `previews/semireal_v1.png` (pixel diff 1.2 vs v1, 13.6 vs v2). Saved as `approved/front_approved.jpg`.
- **Back view:** ChatGPT new chat "Generate Back View", made from the approved front → `approved/back_v1.png`. Front + back sheet: `approved/front_back_v1.png`.
  - Checked against the front: he is on the right from behind, his arm round her waist, her head on his shoulder, her long hair with lighter ends, the stethoscope round the back of her neck, the same shoes and colours.
- Couples get front + back only (side views lose the pose).
- **Next:** Tripo multi-view front + back (55 cr). Needs owner approval. Nothing spent yet.

## 2026-11-20: Tripo (owner approved 55 cr)
- Task `3d964c6f-d505-4325-beb3-f60cb72c66cb` (recorded in `tasks.json`).
  - Inputs and settings: multi-view Front + Back; HD Model H3.1, Ultra mesh, 4K texture, Remove Lighting, triangles, 2M polys.
  - Credits 585 → 530.
- **GLB:** `tripo/couple_3d964c6f_textured.glb` (62 MB), 1,955,414 faces, Y-up.
  - Welded: 0 open edges, 1 non-manifold edge, 1 body. Printable after a small fix; no convert_model needed.
- **Next:** send the Tripo-texture strip (front / his side / back / her side) for approval. Filament colouring only after the client approves the model.
- **Texture preview:** `tripo/couple_tripo_strip.png` (Front / Her side / Back / His side, Blender `render_bust.py`, texture only) and `tripo/couple_front_faces.png`. Sent for approval.
  - Note: Blender resolved the relative output path to `C:\tripo\renders`. The files were copied here; pass absolute paths to render_bust.py.

## 2026-11-20: colouring (owner: "Color it")
- **Pipeline:** Codex-figurine `claude works/couple-army-doctor` (branch claude/couple-army-doctor, tools only; this README has the chain). 150 mm.
- **Delivered in `out/`:**
  - `Couple-army-doctor-U1-150mm.3mf`: 4 heads, print this one.
  - `Couple-army-doctor-150mm-finish-guide.3mf`: 8 finish colours.
  - Renders: `Couple-army-doctor-front.png` (hero), `-front-face.png`, `Finish-all-sides.png`, `_views.png`.
  - `print-notes.txt`.
- **Heads at the start:** T1 Pure White, T2 Yellow #FFCC33, T3 Black, T4 Apricot.
- **Pauses:** 6.9 mm T1 white → green; 12.0 mm T3 black → white; 88.3 mm T2 yellow → black.
- **Hand-paint over printed white:** gold buttons/stars, red dress buttons, stethoscope chest piece, the dress top inside the coat above 88 mm (yellow).
- **Open:** the green spool. Only bright Grass Green #00B51B is on the shelf; the preview uses dark olive #2E4A2C.
- **Checks:** verify_3mf passed on both (watertight, 1 body, 79.79 × 40.21 × 150.00 mm); render_3mf done; pause clearances ≥0.25 mm asserted. Not sliced.

## 2026-11-25: H3.5 Preview regeneration (owner: "Regenerate this in tripo with new model")
- Task `71d140fb-feeb-474a-bb9b-4e71a1b59ffb` (in `tasks.json`).
  - Same inputs as the H3.1 run: front_approved.jpg + back_v1.png, multi-view.
  - H3.5 Preview, Ultra mesh, 4K, Remove Lighting, PBR, 5M polys.
  - 60 cr (1470 → 1410), ETA ~19 min.
- Output goes to `regen_h35/`, compared side by side against the H3.1 model in `tripo/`.

## 2026-11-25: round 2 recolour (owner: "Color the army doctor perfectly and send it"), H3.1 model
Faults in the Nov 20 colouring:
- jagged black/white blob eyes;
- spiky brows;
- a ragged teeth strip on her;
- sawtooth hairlines;
- skin wedges on his shirt beside the tie.

Pipeline: Codex-figurine `claude works/couple-army-doctor/` (tools/*_r2.py), on the same printable mesh and labels.
1. `smooth3d_r2.py`: hair/skin boundary smoothed all round both heads (vertex field, 8 one-ring passes).
2. `facecam2.py`: front ortho camera, 80 px/mm.
3. `design_r2.py`:
   - 2-D boundary smoothing (sigma 0.2 mm);
   - brows refitted as smooth shapes from the existing brows;
   - eyes drawn per the semi-realistic rule: traced sculpted opening white, iris r = 0.8 x opening height clipped by the lids, 0.22 mm upper lash line, no catchlight;
   - her teeth as one traced crescent (lips stay skin);
   - his shirt-front skin -> white.
4. `contour_split`, then `decal_refine.py` x2 (heads, collar, features at about 0.04 mm).
5. `export_r2.py`, `render_r2.py`, `sides4_r2.py`.

Delivered in `out_r2/`:
- `Couple-army-doctor-U1-150mm-r2.3mf` (print this) and `-150mm-finish-guide-r2.3mf`;
- `Couple-army-doctor-4-sides.png`, `-front.png`, `-front-face.png`;
- `faces-flat-before.png` / `faces-flat-after.png`;
- `print-notes.txt`.

Checks:
- verify_3mf passed on both files: watertight, 1 body, 79.79 x 40.21 x 150.00 mm, 1,410,588 faces.
  - U1: 4 codes (white 28.3%, yellow 33.0%, black 17.3%, apricot 21.4%).
  - Guide: 8 codes.
- render_3mf done.
- The three pause swaps are asserted clean (>= 0.25 mm each side).
- Not sliced or printed. The approval gate was not run.

Head plan and pauses: unchanged from round 1 (6.9 / 12.0 / 88.3 mm).

Still open: the green spool. Only bright Grass Green is on the shelf; the preview uses dark olive #2E4A2C.

Note: another agent ("neon works/couple-army-doctor" in Codex-figurine) produced its own version today, 18:25-19:35. It was not used or edited.
- **H3.5 GLB** downloaded: `regen_h35/couple_71d140fb_textured.glb` (143 MB).
  - 4,804,898 faces, 4K texture. Welded: 0 open edges, 1 non-manifold edge, 2 bodies (one loose piece).
  - Comparison sheets: `regen_h35/h31_vs_h35_faces.png` and `h31_vs_h35_full.png`.
  - **H3.5 is better at:** his likeness (fuller face, faded sides, hairline) and her open smile.
  - **H3.5 is worse at:**
    - softer, shallower eye sculpt;
    - her head is more upright than the art's lean;
    - fine wrinkly surface noise on her coat pocket, skirt and his trousers.
  - **H3.1:** narrower face for him, but cleaner, crisper surfaces. It is already coloured (round 2).

## 2026-11-26: owner "where is girl other hand??" — her hugging arm is missing
- **Photo and approved front:** her right arm goes behind his back; her hand shows at his far (right) waist. His right hand is in his trouser pocket. His left arm is hidden behind her.
- **ChatGPT `approved/back_v1.png` is wrong:** it shows HIS left arm round HER waist, and her right arm is gone.
- **Both Tripo runs used front + back** (H3.1 3d964c6f, H3.5 71d140fb), so both models copy the back view:
  - his arm is round her;
  - nothing crosses his back;
  - only her hand stays, stuck on his side at the front (see `out_r2/Couple-army-doctor-4-sides.png`, back view).
- **Fix:** a new back view with her arm across his back, then a new Tripo run (needs credit approval). The colouring tools in `claude works/couple-army-doctor/tools/` can be re-used.

### 2026-11-26: re-run with a fixed back view
- `art_v2/back_v2.png` (task 57076db8 and its free retry) put HIS arm round HER, so from her side she showed two hands at the waist. Owner rejected it.
- 4-view attempt: ChatGPT side views changed her face and re-posed the couple (owner: "chatgpt change women face and pose"), so they were not used.
- **`art_v2/back_v3.png`:**
  - only her right arm crosses his back, with her hand at his right waist;
  - his left arm hangs down behind her, with the hand off her;
  - his right hand is in his pocket, her left hand in her coat pocket.
- **Tripo H3.5 4219fa6f** (front + back_v3, 60 credits): `regen_v3/couple_4219fa6f_textured.glb` (148 MB).
  - 4,980,720 faces; 0 open edges, 0 non-manifold, 1 body after welding; 77.4 × 37.7 × 150 mm.
  - Arms checked in Tripo's viewer and in `regen_v3/couple_4219fa6f_tripo_strip.png`: one hand on her side, her arm across his back.
  - Face check: `regen_v3/couple_4219fa6f_face_check.png`.
- Waiting for the owner's OK before colouring.

## 2026-11-26: v3 coloured (owner: "Yes" to colouring 4219fa6f)
- **Pipeline:** Codex-figurine `claude works/couple-army-doctor/v3/` (tools copied from round 2; every box and point re-fitted to the new mesh).
  1. `make_printable.py inputs-raw/couple.glb 150 1000000`: 1.0 M faces, watertight, 1 body, 77.42 × 37.68 × 150 mm.
  2. `sample_texture.py`.
  3. `label.py 4`, `faces.py 0.6` (new face ellipses), `finish.py` (new tie window; yellow specks on her face → skin).
  4. `smooth3d_r2.py` (new feature boxes).
  5. `facecam2.py` (window x −18..14, z 108..149).
  6. `design_v3.py`:
     - brows from the texture's dark band, hers capped at 0.48 mm;
     - her right brow drawn, because it is missing from the texture;
     - eyes from traced corners and lids: iris 0.8 × opening height, 0.22 mm lash line;
     - her teeth as one crescent;
     - no black in either mouth or under either nose.
  7. `contour_split`, then `decal_refine` twice (heads, then features).
  8. `fix_black_v3.py`: black shading islands below the hair become neighbour colours. These were gaps between her fingers on his back and the dark gap between his sleeve and her coat. The stethoscope and her hair ends stay black.
  9. `export_v3.py`, `render_v3.py`, `sides4_v3.py`.
- **Delivered in `out_v3/`** (U1 copy in Downloads):
  - `Couple-army-doctor-U1-150mm-v3.3mf`: print this.
  - `-150mm-finish-guide-v3.3mf`.
  - Renders: `-4-sides.png`, `-front.png`, `-front-face.png`, `_views.png`.
  - `print-notes.txt`.
- **Heads at the start:** T1 Pure White, T2 Yellow, T3 Black, T4 Apricot.
- **Pauses** (all clear by at least 0.25 mm, asserted):
  - 7.4 mm: T1 white → green;
  - 12.0 mm: T3 black → white;
  - 85.2 mm: T2 yellow → black.
- **Hand-paint over printed white:**
  - gold buttons, stars and bracelet: 88.6 mm²;
  - red dress buttons: 14.4 mm²;
  - silver stethoscope piece and earring: 16.6 mm²;
  - yellow dress top above 84.95 mm: 216.3 mm².
- **Checks:** verify_3mf passed on both files (watertight, 1 body, 1,460,514 faces). U1: white 25.7%, yellow 35.3%, black 19.3%, apricot 19.7%. render_3mf done.
- **Not done:** not sliced. The green spool is still open (preview uses #2E4A2C).

### 2026-11-26: owner "She has 2 pocket hands" (v3 / 4219fa6f)
- **Cause:** in `art_v2/back_v3.png` ChatGPT drew her left hand going into a pocket on the BACK of the coat. Tripo kept both that arm and the front-pocket arm from the front image, so she has two left forearms (`renders/her_hands.png` in the v3 work folder).
- **Fix:** `art_v2/back_v4.png` (ChatGPT edit of v3; the front was attached for reference only). Her left arm shows only the upper arm and a bent elbow, the hand is hidden going into the front pocket, and the coat back is plain. Everything else is unchanged.
- **Waiting for:** the owner's OK to spend 60 credits on the H3.5 re-run with front + back_v4. The v3 colouring tools can be re-fitted to the new mesh.
- **Owner, "Back photo not matching front photo palm":** in the front, only her four fingertips show, curled round his right side between his body and his arm, just above the lower pocket. v4 had her whole hand flat on his back, with the thumb showing and the bracelet on that wrist.
- **Fix, `art_v2/back_v5.png`** (ChatGPT edit of v4):
  - her hand reaches his right side, with the back of the hand on his side and the fingers curling round to the front, out of sight;
  - no thumb on his back;
  - no bracelet on that wrist.
  - Her left arm stays as in v4 (elbow only). Comparison: `art_v2/front_back_v5_palm.png`.
- **Waiting for:** the owner's OK on v5 and on 60 credits for H3.5 with front + back_v5.
- **Tripo H3.5 9760d61b** (front + back_v5, 60 credits, balance 1290 → 1230): `regen_v5/couple_9760d61b_textured.glb` (147 MB).
  - 4,943,642 faces; 0 open edges, 0 non-manifold, 1 body; 78.3 × 37.8 × 150 mm.
  - **Hands checked from six angles** (`regen_v5/hands_check.png`, strip `regen_v5/couple_9760d61b_tripo_strip.png`):
    - one left arm, with the hand in the front pocket;
    - her right hand wraps his right side;
    - his left hand hangs behind her; his right hand is in his pocket.
  - Not coloured yet.

## 2026-11-26: v5 coloured (Tripo 9760d61b, back_v5)
- **Owner:** "man gold button star as yellow so it share yellow with women dress and no silver use white for seto". Gold → yellow and silver → white are applied in `export_v5.py`.
  - A shared head is not possible above 86 mm in one piece: skin, black, green and white already fill the 4 heads there.
  - So yellow above the 86.3 mm pause (his buttons above it, his stars, her dress top inside the coat) prints white and is painted yellow. One paint colour instead of gold plus yellow.
- **Pipeline:** Codex-figurine `claude works/couple-army-doctor/v5/`; same chain as v3, with `design_v5.py` re-traced.
- **Delivered in `out_v5/`** (U1 copy in Downloads):
  - `Couple-army-doctor-U1-150mm-v5.3mf`: print this.
  - `-150mm-finish-guide-v5.3mf` (6 colours).
  - Renders: `-4-sides.png`, `-front.png`, `-front-face.png`, `_views.png`.
  - `print-notes.txt`.
- **Heads at the start:** T1 Pure White, T2 Yellow, T3 Black, T4 Apricot.
- **Pauses** (all clear by at least 0.25 mm, asserted):
  - 7.3 mm: T1 white → green;
  - 12.0 mm: T3 black → white;
  - 86.3 mm: T2 yellow → black.
- **Paint over printed white:**
  - red dress buttons: 18.6 mm²;
  - yellow above 86.05 mm: 328.7 mm².
- **Checks:** verify_3mf passed on both files (watertight, 1 body, 78.35 × 37.76 × 150 mm, 1,448,716 faces). U1: white 28.3%, yellow 35.2%, black 18.5%, apricot 18.1%. render_3mf done. One left arm only (pocket hand).
- **Not done:** not sliced; the green spool is still open.
- **Owner, same day:** "change her red button to yellow or white; for star we can paint". The red buttons are now white: they print from the white head (on from 12 mm), so they need no paint. The finish guide is now 5 colours.
  - The only paint left is yellow above 86.05 mm: his top buttons, the shoulder stars and her dress top inside the coat, 328.7 mm².
  - verify_3mf passed on both re-exports. The files in `out_v5/` and Downloads are replaced.

### 2026-11-26: matched to the owner's reference picture ("this previous one coloring was good")
- **Changes, in `small_parts_v5.py` + `design_v5.py`, `export_v5.py`** (Codex-figurine `claude works/couple-army-doctor/v5/`):
  - her dress buttons red again;
  - stethoscope ear tubes (the whole V), chest piece and both earrings silver; the beads and tubes were traced by hand and painted with decal_refine;
  - her bracelet yellow (it was voted skin);
  - both faces' irises centred, so they look straight ahead like the reference.
- **U1 print file unchanged in heads and pauses** (T1 White, T2 Yellow, T3 Black, T4 Apricot; pauses 7.3 / 12.0 / 86.3 mm).
  - Red and silver print white: no head is free at those heights. They are painted, or left white.
  - **Paint list:** red buttons 18.6 mm²; silver 50.3 mm²; yellow above 86.05 mm 328.7 mm².
- **Checks:** verify_3mf passed on both files (watertight, 1 body, 1,470,224 faces). Comparison: `reference_vs_v5.png`. Not sliced.
- **Owner, "No still bad":** the Tripo 9760d61b model and a brief went to Codex-figurine `neon works/g_couples/` for Gemini to colour.
  - Files: `g_couples.glb`, the front and back art, the owner's reference picture, the texture turnaround, `README.md` with the colour list and rules.
  - Local copy only; nothing committed or pushed (the repo is public).
  - The reference the owner liked matches the style of `neon works/couple-army-doctor-v4/out/`.

### 2026-11-27: print Gemini's g_couples; red buttons + silver -> white (owner)
- Owner: "Red dress button make it white button; in place of silver stethoscope use white, earrings also white."
- The U1 file `neon works/g_couples/out/g_couples-U1-150mm-neon.3mf` is unchanged: red and silver already print Pure White on T3. Only the paint list changes.
- `out_neon/g_couples-150mm-finish-guide-white-buttons.3mf`: finish guide with red (6,459 faces) and silver (13,902 faces) set to white; verify_3mf passed.
- Print card `Couple-army-doctor-PRINT-CARD.txt`: upright, support blocker on the faces; T1 Black, T2 Yellow, T3 White, T4 Apricot; pauses 7.89 (T4 -> green), 30.00 (T1 -> skin), 85.56 (T2 -> black). Only yellow above 84.6 mm is painted.

### 2026-11-27: v6 = Gemini's colouring + leak fixes (owner: "fix all color leaks, use your, Gemini and Codex methods")
- `fix_neon/fix_couple.py` on Gemini's finish labels, then `fix_neon/export_fixed.py`:
  - red buttons + silver stethoscope/earrings -> white (owner);
  - shoulder boards: emblems found by RELIEF (high-pass > 0.13 mm, compact blobs inside the board rim; 5 + 3 emblems), exact cut; yellow/skin/black specks on the boards -> green;
  - name tag redrawn: 7.2 x 3.3 mm plate, even 0.55 mm white border (exact rectangles on its fitted plane);
  - hairlines (both): black/skin edge re-cut on a 0.40 mm smoothed field; brows, lashes, eyes protected;
  - her V-neckline (yellow/skin), coat lapel (white/skin), his collar front + back (white/skin): 0.30 mm smoothed exact cuts;
  - leggings hem: one straight cut at z 7.20 mm;
  - speck pass < 0.35 mm2 with a protected mask (boards, name tag, faces): 4,694 faces merged.
- U1 `Couple-army-doctor-U1-150mm-v6.3mf` (copy in Downloads): T1 Black, T2 Yellow, T3 White (never swapped), T4 Apricot; pauses **7.77** (T4 -> green; centred in 7.20..8.34), 30.00 (T1 -> skin), 85.56 (T2 -> black). Every gap >= 0.5 mm, asserted. Hand-paint yellow above 85.06 mm: 297 mm2.
- verify_3mf passed (78.35 x 37.76 x 150 mm, watertight, 1 body, 1,545,084 faces). Audits: `fix_neon/audit_before.png`, `audit_after.png`. Not sliced.

### 2026-11-27: v7 colour refinement of the v6 pose

- Preserved the v6 mesh surface and palette. Refined both sets of brows,
  eyelash lines, irises and sclera using a depth-tested front projection and
  conforming cuts. Closed small holes in the eye masks before smoothing the
  contours. Corrected skin-coloured wedges beside the tie and connected the
  bracelet's yellow beads.
- Working files and reproducible commands live in `out_v7/`. Run _paint.py
  and _finish.py from the repository root, then _weld.py for the sub-micron
  vertex contacts, _export.py from out_v7, and finally _package.py from the root
  after rendering. The finish and U1 files share their geometry.
- The v6 U1 slot plan still applies. Verified height windows are
  7.20 to 8.34 mm, 10.26 to 53.54 mm, and 85.06 to 86.56 mm. Use the upright
  v7 print card for swaps and yellow hand finishing. No G-code or physical
  print was produced.
- Final v7 export: 78.35 x 37.76 x 150.00 mm, 1,574,626 triangles.
  Both exported files passed verify_3mf and rendered successfully. Each is
  one watertight body with zero open or non-manifold edges.
- her_face.py (owner: "women eye and mouth teeth don't seem right"): her eyes redrawn per the semi-realistic rule in each eye's own tilted plane - white opening, round iris r 0.61 mm (0.8 x height, capped at 0.2 x width for her small 3 mm eyes), 0.12 mm lash line, no catchlight; teeth band specks -> white, teeth edge smoothed. fixed.npz -> fixed2.npz; export_fixed.py reads fixed2.npz.
- Owner: "women eyes and teeth still look not right, try other method". Replaced her_face.py (geometric) with a 2-D design on a front camera (Codex method): `her_facecam.py` (Tripo texture from Gemini's g_textured.npz + our face IDs, 80 px/mm), `her_design.py` (eyes TRACED by hand on 0.2 mm grids: lid curves, iris r 0.48 mm both eyes, 0.12 mm lash; teeth = light low-chroma texture pixels in the mouth, smoothed, 1.81 mm2), `apply_design.py` (signed-distance fields sampled at the vertices + exact cuts; visibility by per-vertex depth; old lash cleared 0.6 mm round the eyes). Codex decal_refine was tried and rejected: it merged 101k sub-faces on her deep-set features. Design vs result in the design camera: 99% of pixels match.

## Base (2026-11-27, owner: "Happy 10th year Anniversary")
base/ = copy of projects/hiker/base tools. measure.py on fix_neon/Couple-army-doctor-U1-150mm-v6.3mf -> fit.json;
build_base.py LINES ['Happy 10th year', 'Anniversary'] -> base/out/Couple-army-doctor-base-10th-Anniversary-U1.3mf
(also Downloads): base 95 x 59.8 x 18 mm black wedge, 1 mm foot pocket on top; plaque 70.7 x 17.5 mm printed flat,
white letters raised 0.85 mm. T1 Black, T2 Pure White, no pauses, no supports. verify_3mf passed. Not sliced.
Base round 2 (owner: "th little, above right"): 'th' superscript, Poppins Bold at 0.64 (strokes ~0.7 mm, printable).
Base round 3 (owner: "very small, not too big or too small"): BASE_W 125, BASE_H 22, SETBACK 14.5, TOP_MARGIN 9 ->
base 125 x 70.2 x 22 mm, plaque 98.7 x 22.2 mm, letters ~37% bigger. verify_3mf passed.

## v7 (2026-11-28, owner: "women left eye not colored correctly, many color leaks, go pixel by pixel, every shape gets its color, smooth edges")
fix_neon/: her_design2.py (her LEFT eye = screen right retraced as a clean almond, iris x 5.30 r 0.48, white both sides,
tapered lash; teeth = ONE band traced on the texture grid, nothing else in the mouth) -> apply_design2.py (deeper
visibility 0.6 mm in the mouth) -> fixed2b.npz
-> polish.py (islands < 2 mm2 merged with keep rules; every edge smoothed sigma 0.16, normal-aware, exact cuts) fixed3
-> polish2.py (coarse edges sigma 0.35, small parts + faces protected) fixed4 -> crease_refine.py (graph cut snaps edges
onto sculpted folds: stethoscope tube, collar, neckline, cuffs) fixed5
-> final_cut.py: CLEAN rebuild on fixed2b's mesh: v7 field sampled from fixed5 with VERTEX-AREA weights, ONE exact cut
with corner snapping (no micro edges), trouser hem straight cut at 8.32 (pause 1), islands -> fixed8.npz
-> export_fixed.py SRC=fixed8.npz VER=v7. verify_3mf: both files watertight, 1 body, no non-manifold. Pauses unchanged
(7.77 / 30.00 / 85.56): green starts 8.31, black ends 10.08, skin starts 54.21, yellow ends 85.06.
Lessons: chained exact cuts leave ~400k edges < 5 microns (slicer welds -> 48k non-manifold); Gaussian label smoothing
must weight vertices by area (dense cut points made lumpy brows). Sheets: Couple-v7-before-after.png, audit_v7_final.png.
v7 update (owner: "why left and right pupil sizes differ" + circled the unpainted outer half of her RIGHT eye): her right
eye (screen left) had been traced on the texture, which shows it smaller than the sculpt; retraced on the SCULPT
(eL_sculpt_grid.png): outer corner (-0.35, 121.15), inner (1.65, 121.75), 2.0 mm wide, iris x 0.53 (same gaze as the
left eye), r 0.48 both. Whole chain re-run (apply_design2 -> polish -> polish2 -> crease_refine -> final_cut -> export).
verify_3mf passed, pauses unchanged. Sheet: fix_neon/Couple-v7-eyes.png. Rule: trace eye openings on the sculpt, not the texture.
v7 eye rule fix (owner: "iris size and shape different, you don't know our realistic eye rules?"): both irises r 0.56
(rule r ~ 0.8 x opening height, capped so white shows both sides), SAME both eyes, clipped by both lids; her right eye's
lids opened within the sculpted crease so both openings are ~equal height (0.77 / 0.85 mm); iris x 0.62 / 5.30.
apply_design2 visibility tolerance 0.45 mm (deep eye corners were skipped at 0.12); eye parts inside both openings are
exempt from speck merging. Whole chain re-run; verify_3mf passed; pauses unchanged.
v7 teeth fix (owner: "fix teeth leak and edges"): teeth traced on the SCULPT (fix_neon/mouth_sculpt_grid.png): bottom edge on
the lower-lip crease z = 116.82 + 0.364 (x - 3.0), x 3.0..6.1 (left tip no longer past the mouth corner); stray old-teeth
white at the right corner removed (in the mouth box only the teeth band is kept by the speck rules; teeth keep > 0.5 mm2).
Teeth 0.86 mm2. Chain re-run, verify_3mf passed, pauses unchanged. Sheet: fix_neon/Couple-v7-teeth.png.
v7 brows + hairlines (owner: "eyebrows for both and jagged edges not smooth"): fix_neon/brows_hair.py on fixed8 -> fixed9:
front camera per face, brow outlines smoothed in 2-D (Gaussian 0.10 mm), forehead hairline (0.25 mm), his eye edges
(multi-label 0.06 mm), cut back exactly with corner-snapped cuts; her eye/teeth design and both eyes' interiors protected.
Export SRC=fixed9.npz. verify_3mf passed, pauses unchanged. Sheet: fix_neon/Couple-v7-brows.png.
v7 iris match (owner: "pupil size and shape still different"): same circle r 0.56 was clipped by openings of 0.85 vs
0.77 mm -> different visible shapes. Her left eye's upper lid lowered so BOTH openings are 0.77 mm at the iris: identical
clip. Full chain re-run incl. brows_hair; verify_3mf passed; pauses unchanged. Sheet: fix_neon/Couple-v7-eyes.png.
v7 mouth + lipstick + collar (owner: "teeth top looks worst", "add lipstick", circled skin strip on his collar):
fix_neon/mouth_collar.py (fixed9 -> fixed10): lips traced on the texture -> label 5 LIPSTICK (prints skin T1, finish guide
#B84A5C, hand-paint 11.4 mm2); teeth top = texture teeth/lip line, bottom = sculpted lower-lip crease (1.21 mm2).
collar2.py: the raised side band of his shirt collar (x ~ -4.2..-3.5, z 121.6..125.95, front-visible) skin -> white.
export_fixed.py: label 5 -> T1; finish palette has a 6th colour. verify_3mf passed both; pauses unchanged.
Renders now anti-aliased (render at 3x, LANCZOS down) - the earlier "jagged" hero was renderer aliasing.
v7 to the owner's reference (Codex-figurine/neon works/g_couples/owner_reference_colouring.jpg, "make hair, lipstick, teeth
like this"): fix_neon/hair_tex.py (fixed10 -> fixed11): his skin-fade + sideburns black from the Tripo TEXTURE (luminance,
0.5 at lum 110, smoothed sigma 0.30 mm, normal-aware, exact cut), face front untouched, ear-canal specks merged; lips
thinner lower lip, colour soft coral #D9807C (hand-paint ~10 mm2); teeth bottom 0.08 mm below the lip crease (1.46 mm2).
verify_3mf passed; pauses unchanged. Renders: Couple-v7-hero-front.png, Couple-v7-faces.png.
v7 final: lipstick removed (owner: 'just remove lipstick'); lips skin again (g_couples rule 'lips stay skin'). fixed12.npz, export SRC=fixed12.npz.
v7 face-frame eyes + leaks (owner: "why her eye and pupil sizes are still different", "still colour leaks"):
her head is turned ~34 deg toward him and rolled ~14 deg, so eyes designed in the world front view differ on her face.
fix_neon/faceframe.py (frame: eye axis, face normal) + eyes_ff.py (fixed12 -> fixed13): sockets traced on the sculpt in
the face frame (both ~2.7 mm), IDENTICAL mirrored almond 2.72 x 0.61 mm, iris r 0.50 centred (looking straight), tapered
lash. leaks14.py (-> fixed14): skin tail below his pocket hand -> green with a rounded hand bottom; earlobe specks.
Export SRC=fixed14.npz; verify passed; pauses unchanged. Renders: Couple-v7-hero-front.png, Couple-v7-faces.png.
TILT 39 (owner sliced tilted, G-code Downloads/Army officer and doctor_PLA.gcode): fitted -39 deg about X (gcode_ranges.py +
fit). At 39 deg five colours share 7.2-12.8 and 67.8-106.7 mm. Plan: T4 green from start, pause A 30.00 (layer 188) T1 black
-> skin, pause B 67.37 (layer 421) T2 yellow -> black; ankles print yellow; yellow above 66.87 tilted prints white (~479 mm2
hand-paint). fix_neon/export_tilt39.py -> Couple-army-doctor-U1-150mm-v7-TILT39.3mf (pre-rotated). Card: PRINT-CARD-TILT39.txt.

Base flat top (2026-11-30, owner: "make base without socket so it glue on plain surface"). The printed couple's
soles are curved (only 306 mm2 touch the floor vs 546 mm2 within 1.5 mm), so it printed on supports and would not seat
in the 1 mm pocket. `FLAT_TOP=1 OUT=out_flat python build_base.py` -> base/out_flat/Couple-army-doctor-base-10th-Anniversary-flat-top-U1.3mf
(also Downloads): same base 125 x 70.25 x 22 mm and plaque 98.7 x 22.25 mm, top left plain. verify_3mf passed, both watertight.
