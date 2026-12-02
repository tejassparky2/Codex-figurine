# Couple bust — 120 mm, 6 filaments

**Deliverable:** `output/couple_bust_120mm.3mf` (+ `.obj/.mtl`).
- 116.68 x 97.59 x 120.00 mm, watertight, 1 body.
- `verify_3mf.py` passed. `render_3mf.py` → `output/couple_bust_120mm_views.png`.
- Customer images: `../../couple_customer_final/3_bust_hero.png` and `4_bust_4_sides.png`.

**Source:** `../regen/v4_h30/bust.glb`.
- Tripo task `b7e309a3…`: H3.0 multi-view built from the 4 ChatGPT bust views in `../regen/bust_cg/`.
- H3.0 was chosen over H3.1 (`v4_h31`) because H3.1's lids are sharper almond shapes that could read as half-open.

| filament | hex | area % |
|---|---|---|
| Pure White | #F4F2ED | 19.52 |
| Dark brown | #3B281D | 7.32 |
| Red | #B5212B | 37.25 |
| Royal blue | #1E3A9E | 6.12 |
| Apricot Skin | #E8A87C | 10.49 |
| Yellow/gold | #D4A72C | 19.29 |

## Commands
1. `prep_glb.py ../regen/v4_h30/bust.glb bust_h30_raw.npz` welds the GLB. The bust is then scaled to 120 mm; this gives 4 open and 2 non-manifold edges.
2. `repair.py` then `orient.py` → `bust_r.npz` (watertight, 1 body, 5 faces flipped).
3. `measure.py` → `tones.json`, and `color.py` (pass 1) → `labels_pass1.npy`.
4. `color2.py` is the final pass, run after the user asked to fix the colours. It does five things:
   - Uses stronger smoothing (3.2), cut to x0.3 inside two face zones located from the brow and lash strokes. The strokes are split by height: bride z<75, groom z>=75.
   - Removes speckle up to 3 mm² outside the faces and 0.8 mm² inside them.
   - Sends dark islands not bordered by skin and under 100 mm² to their neighbour colour. These were the crease shadow between saree and chest, and the dark spots at the base cut. Hair and beard regions are all 300 mm² or larger.
   - Turns skin islands bordered by hair and gold into gold. This fixes the headband, which had printed peach.
4b. `project_photos.py` projects the 4 ChatGPT views onto the mesh → `bust_photo.npz`.
   - Each view is fitted to the mesh silhouette; mirrored fits are banned because they confuse front with back. IoU: front 0.977, back 0.981, sides 0.93.
   - Samples landing on the white background are rejected, and so are grazing views.
   - Quantising the WHOLE projection (`color3.py`) was rejected: the art's painted highlights became white patches on both foreheads.
4c. `face_strokes.py` redraws only the brows and lash lines from the art. User request 2026-11-17: the eyes should match the photo.
   - Per view and per face, the art's dark-stroke map is slid onto Tripo's own stroke map (NCC search ±3 mm) before sampling. Shifts were 0.5–1.9 mm, NCC 0.62–0.81.
   - Tripo's own strokes are erased first.
   - Lips keep the clean pass; the art's cheek flush would otherwise paint red onto the groom's face.
   - Dark specks under 0.8 mm² (nostril shadow) are dropped.
5. Export with `write_colorgroup_3mf`, then run `verify_3mf.py`, `render_3mf.py`, `barista/sheet.py` and `barista/hero.py`.

## Not done
- Not opened in a slicer. It is 6 colours, so the 4-head U1 needs a split.
