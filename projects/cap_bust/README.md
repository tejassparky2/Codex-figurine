# Cap bust (man in a white cap and blue T-shirt)

- **Input:** `input/customer_render.jpg` (1024², realistic bust render, from the owner on 2026-11-25).
- **Status:** waiting on Chrome. The Claude in Chrome extension wasn't connected, so neither ChatGPT nor Tripo has been run. **No credits spent.**

## Owner decision (2026-11-25)
**Keep the logos.** The customer wants both Puma logos, on the cap and the chest. This overrides the plain-clothes rule for this job. ChatGPT edit v1 removed them and was discarded.

`art/front_clean_v2.png` (1254²): both logos kept, knit texture removed, temple hair solid. Its skin is slightly warmer and its shirt a little more saturated than the input. Comparisons are in `art/compare_v2*.jpg`. **Waiting on owner approval before Tripo.**

## Plan
1. **ChatGPT edit (in Chrome), before any Tripo spend.** Following the plain-dress and solid-hair rules:
   - remove both logos (cap front and chest);
   - make the shirt plain solid blue, without the knit texture;
   - keep the temple hair a solid grey mass.

   Prompt:

   > Edit this image. Remove both logos (the one on the front of the cap and the one on the chest) so the cap and the T-shirt are completely plain. Make the T-shirt a plain solid blue with no knit or mesh texture, keeping the round collar and the raglan seam lines. Keep the grey hair at the temples as one solid short mass with a clean edge, no stray strands. Change nothing else: same face, same smile, same eyes, same pose, same framing, same colours, white background.

   Check the face hasn't changed (side-by-side with the input) and save the result to `art/front_clean.png`.
2. **Approval gate:** the owner approves `art/front_clean.png`, which is then copied to `approved/`.
3. **Tripo Studio (Chrome, web account; the API key gives 403):**
   - upload `approved/`;
   - Ultra mesh, 4K texture, triangle topology, 2M polys, Remove Lighting on;
   - record the task id on disk immediately;
   - export GLB.
4. Weld the GLB, count open edges (often already printable, so skip convert_model), and render the face in flat grey to check for crumpled bands.
5. Send the labelled Tripo-texture strip (Front / Right / Back / Left). Filament colouring only after the owner approves the model.
- 2026-11-25: owner approved art/front_clean_v2.png (option 1) -> approved/cap_bust_front.png
- 2026-11-25 ~20:00: H3.5 task 8b4861f5 failed/vanished after ~75 min; credits refunded (1410 -> 1470). No model yet.
- 2026-11-25 ~20:30: owner asked for an H3.5 retry. Task 36315f76-8ccd-4de9-9694-b623146c7355, 60 cr (1470 -> 1410).
- H3.5 retry done (~20 min): 4,810,290 faces. Viewer screenshot models/h35_tripo_viewer.png. Both logos present; white speck under the nose in the texture.

## 2026-11-25: H3.5 model (task 36315f76)
- GLB `models/cap_bust_36315f76_textured.glb`: 141 MB, 4,810,290 faces, 4K texture.
- Welded: 0 open edges, 0 non-manifold edges, 1 body. Printable as is; no convert_model needed.
- At 120 mm tall: 111.5 x 64.4 x 120 mm.
- Sculpt (flat-grey check, `models/cap_bust_face_check.png`):
  - real eye shapes (iris sculpted), separate teeth, clean ears;
  - no crumpled bands;
  - fine wrinkle relief round the eyes, which will mostly print as texture.
- Texture: a white speck under the nose (fix in colouring). The shirt is a deeper blue than the art.
- Preview strip `models/cap_bust_tripo_strip.png` (Front / Right / Back / Left, Tripo texture) sent for approval. No filament colouring until the owner approves.

## 2026-11-25: coloured (owner: "Go on color it")
Pipeline: Codex-figurine `claude works/cap-bust/tools/` (not committed; customer files stay local).
1. `make_printable.py` 120 mm, 1.5 M faces (with a repair loop).
2. `sample_texture.py`.
3. `label.py`: graph cut into 4 materials with region limits.
4. `clean3d.py`: nostril specks and mouth black -> skin; hair edge smoothed.
5. `facecam.py`, `design.py`:
   - 2-D smoothing, sigma 0.2 mm;
   - brows refit from the texture band;
   - eyes: traced opening white, black iris r 1.49 / 1.39 clipped by the lids, 0.22 mm lash line;
   - teeth crescent; lips and mouth corners skin.
6. `contour_split`, then `decal_refine.py` x2.
7. `export.py`, `render_outputs.py`.

Palette (4 heads, no pauses, no hand-paint):
- T1 Apricot #E6BAA8 (skin)
- T2 Black #0E0E10 (hair, brows, irises, lashes, cap logo)
- T3 Pure White #F1ECE1 (cap, teeth, eye whites, chest logo)
- T4 Royal Blue #01387B (shirt)

Deviations from the art:
- grey temple hair printed black (no spare head; dry-brush grey if wanted);
- brown irises and brows printed black;
- the cap logo (navy) printed black;
- the shirt is Royal Blue (the art is a softer slate blue);
- lips skin (no pink head).

Delivered in `out/`:
- `Cap-bust-U1-120mm.3mf`: 51.8 MB, 3,536,674 faces;
- `print-notes.txt`;
- `Cap-bust-4-sides.png`, `-front.png`, `-front-face.png`, `_views.png`.

Checks:
- verify_3mf passed: watertight, 1 body, 111.46 x 64.37 x 120.00 mm, 4 paint codes (skin 51.3 % of faces, blue 22.1 %, white 15.7 %, black 11.0 %).
- render_3mf done.
- 28 colour islands, 1 under 0.1 mm2.
- Not sliced or printed. The approval gate was not run.

Print tilted back -34.5 deg about X; support the brim.

## 2026-11-25: CUSTOMER APPROVED
- Approved as delivered: `out/Cap-bust-U1-120mm.3mf`, black hair (the Simply Silver hair option was not taken).

### Retrospective
- **Rejected:** nothing. The first ChatGPT edit removed the logos and the owner stopped it ("They want logos").
  - Customer-requested logos override the plain-clothes rule; remove only fabric texture.
- **What worked:**
  - Tripo H3.5 Preview gave a far better bust sculpt than H3.1 usually does: shaped eyes and irises, separate teeth, crisp logos, 0 open edges.
  - The first H3.5 run silently failed after about 75 min (task vanished, credits refunded). The retry finished in about 20 min.
  - Face design at 80 px/mm plus decal_refine gave clean eyes, brows and teeth on the first pass.
- **New tool fixes:**
  - `make_printable.py` needs a repair loop after trimesh validate; it dropped a degenerate face and opened a hole.
  - Region boxes for the nose and mouth must be front-only (y < -5); without that they reached the back hair.
- **Checks run:** verify_3mf, render_3mf, decoded renders. Not sliced: the Snapmaker Orca CLI crashes on these 3MFs.

## Base, 2026-11-26 (owner: "give base for puma wording : 3650 days of wearing Puma")
- `base/out/Cap-bust-base-3650-days-U1.3mf` (copy in Downloads): two objects, print flat together. Updated same day: Puma cat logo (10.8 × 9.5 mm, white) after "Puma", traced from the bust's own chest logo by `base/logo_trace.py`; base widened to 180 mm, plaque 155.7 mm.
  - Base 165 × 86.2 × 18 mm, black, sloped front, 1 mm locating pocket from the bust's bottom outline (+0.8 mm clearance).
  - Plaque 140.7 × 17.5 × 1.5 mm, black, white Poppins SemiBold "3650 days of wearing Puma" (case as written), 9.5 mm ink height, raised 0.85 mm. No heart.
- T1 Black #0E0E10, T2 Pure White #F1ECE1. No pauses.
- Built with `base/build_base.py` (copied from the family base, with automatic width). Checks: watertight, 1 body each, paint-code round trip, verify_3mf passed. Renders: `base/out/Cap-bust-base-front.png`, `-plaque.png`, `-4-sides.png`. Not sliced.
- Note: `out/Cap-bust-U1-120mm.3mf` was re-saved from Snapmaker Orca on 2026-11-26 16:08 (the owner's project). The original export is kept as `out/Cap-bust-U1-120mm_as-exported.3mf`.
