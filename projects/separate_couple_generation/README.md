# Separate bride and groom generation

The user rejected the joined Meshy-head/body result and proposed generating the bride and groom separately in Tripo, then assembling them in the same pose. Earlier join experiments remain preserved; they are not an accepted final model.

User chose separate FULL-BODY figures, then requested multiple views. Eight selected 1024 x 1536 PNGs are packaged in `input/bride/` and `input/groom/`, each with `front.png`, `left.png`, `back.png`, and `right.png`. Anatomical left shows the nose pointing image-left; anatomical right shows it pointing image-right. After reviewing these images, the user instructed generation in logged-in Chrome, then enabled the upload permission. Two paid multiview tasks have now completed; do not regenerate them.

Reference artwork: `../traditional_couple_150mm/input/photo_2026-11-15_16-14-18.jpg` (full couple), the other supplied views in that folder, and `eye_closeup_reference.jpg` (required closed-eye expression). Preserve white in place of ivory and red in place of maroon. Intended assembled height remains 150 mm; six filament colors total and four U1 toolheads with planned manual swaps.

For full figures, derive one isolated image per person while keeping the original head angle, closed eyes, proportions, camera angle, relative scale, garment details, and extended arms/hand-contact locations. Remove the partner and reconstruct only the occluded portions needed for a complete single-person figure. Do not use a simple rectangular crop containing pieces of the other person as Tripo input. Review both images together against the original before approval.

For head-only generation, preserve the shared kissing pose in the references and include complete neck bases suitable for fitting. Separate generation does not guarantee matching coordinate frames, head contact, or proportions; assembly still needs local scaling, rotation, positioning, and contact correction.

After approved generation, retain task IDs and all source files, create the textured GLB and matching geometry from each task, inspect neutral geometry and textures independently, then align in Blender to the original pair's arrangement. Review forehead/lip contact, hand contact for full figures, neck seams for heads, and the assembled silhouette before Boolean joining. Independently verify the final geometry and actual slicer color import. Do not repeat the earlier assumption that six colors imply only two simple swaps.

Generated using the built-in image tool, with each view produced as a separate asset. All generated variants are retained in `images/`; selected variants and file hashes are recorded in `manifest.json`, and the actual prompt set is in `prompts.json`. `bride_four_view_review.jpg` and `groom_four_view_review.jpg` are review contact sheets, not Tripo input images.

Review notes: the generated views keep closed eyes and the six-color design, but they are inferred artwork rather than calibrated views of one existing mesh. The bride's forearm drape and groom's rear shawl were corrected after review. Fine folds, jasmine length/projection, facial shape, hand shape and exact reach still vary. Original pose and facial likeness are not guaranteed; inspect the actual 3D geometry before accepting or printing. The old isolated bride master is superseded by the selected four-view set. White fabric still has shaded warm tones in the artwork; printable filament assignment remains white.

Tripo's current multiview documentation supports keyed front/left/back/right input images: https://developers.tripo3d.ai/en/docs/generation-multiview-to-model/standard . Generation used Tripo Studio's actual Multi-view Images to 3D mode (cube icon), HD Model / H3.1 Best Quality / Geometry & Texture. Batch mode (stacked-images icon) was briefly selected and populated, then left WITHOUT generating. Each of the two actual multiview jobs cost 50 credits: 405 before, 305 after. Task IDs, inputs and downloads are in `tripo_jobs.json`.

## Generated models and local review, 2026-11-16

- `models/bride_textured.glb`: original 4K textured Tripo download, 1,961,881 triangles.
- `models/groom_textured.glb`: original 4K textured Tripo download, 1,982,781 triangles.
- Both matching 3MF conversions were requested, but Chrome blocked the resulting downloads with ERR_BLOCKED_BY_CLIENT. No bypass was attempted. The GLBs are safely copied into the project; duplicated browser downloads of the bride are the same original generation, not extra paid jobs.
- `bride_inspection.blend` and `groom_inspection.blend` each normalize their individual model to 150 mm for comparison only. These are not the relative scales in the assembly.
- `renders/*_actual_front.png`, `*_actual_face.png` and `*_clay_face.png` render actual downloaded geometry in Blender, not generated reference art.
- Both models have closed eyes. The bride's eyelids have raised shelves and differ from the required reference; the head ornament and extra front strands of jasmine also need review. No claim of exact facial likeness or pixel-for-pixel reconstruction is justified.
- `couple_assembly_draft.blend` is an editable initial arrangement at 150 mm overall, groom 150 mm and bride 135 mm. Each original mesh stays separate. Hands have a local smooth positional fit. The scene is saved with original textures; no Boolean union, facial sculpt correction, watertight repair or filament remapping has been performed.
- `renders/couple_assembly_draft.png` and `couple_assembly_faces_draft.png` show this actual initial arrangement. Forehead/lip contact still needs refinement: current contact is nearer the groom's nose than his lips. Do not label this a finished forehead-kiss pose.
- `download_checks.json` records hashes and raw mesh checks. Raw boundary counts include UV seams; `coordinate_weld_check.json` reports the more informative coordinate-weld diagnostic. Originals are unchanged. None of these files has been validated in the U1 slicer or prepared as a final multicolor printable 3MF.

`couple_assembly_pose_v2.blend` and `renders/couple_assembly_pose_v2.png` / `couple_assembly_faces_v2.png` are the newer arrangement. The groom's head bows another 8 degrees, and the bride's head is lowered 2.5 mm with a smooth neck transition. The result is normalized to exactly 150 mm total height after posing. Forehead/lip contact is closer to the reference but still requires inspection for intersections and final repair. Settings are in `assembly_pose_v2_notes.json`; v1 notes are preserved separately.

## Closed eyelid refinement and latest assembly

`models/bride_closed_lids_refined.glb` is a sibling copy with local depth smoothing of the two raised upper-eyelid folds. The original lash line and brow bands are largely outside the mask. Coordinate-equivalent UV seam vertices move together; topology, UVs, and source textures are retained. At the 150 mm individual comparison scale, maximum local displacement is 0.35 mm over 3,097 candidate welded vertices. This reduces the shelves without claiming an exact sculpted match. The neutral and textured render checks are `renders/bride_refined_lids_clay.png` and `bride_refined_lids_face.png`. Exact settings are in `closed_lid_refinement.json` and `refine_closed_lids.py`.

The latest assembled review scene is `couple_assembly_refined_v3.blend`, with the v2 head/hand pose and the refined bride. Its renders are `renders/couple_assembly_refined_v3.png` and `couple_assembly_faces_v3.png`. It remains an editable two-mesh draft, with original shaded textures; there is no final printable color assignment, watertight union, U1 slicing, or verified layer-swap plan yet. The six desired colors remain red, blue, gold, white, skin and dark hair. The shaded texture is not the final filament palette.

Current obstacle to the preferred printable-geometry workflow: the two Tripo 3MF export downloads were blocked in Chrome. The user can manually export 3MF from each completed task linked in `tripo_jobs.json`; no new model generation is needed. Raw GLBs and all local pose/sculpt work are preserved. Diagnostic welding still leaves small nonmanifold/boundary defects (bride 7 boundary / 3 nonmanifold, groom 6 / 4), so do not call the current raw meshes watertight.

Reproduce reviews with `Blender 5.3 --background --factory-startup --python inspect_generated_blender.py`; reproduce assemblies with `--python assemble_draft_blender.py` or `--python assemble_pose_v2_blender.py`. These are local operations and spend no Tripo credits. Prompts for all image inputs are retained in `prompts.json`.

## Join, colour and delivery — 2026-11-16 (evening)

Picked up from the v3 draft. **No new Tripo generation; no credits spent.**
Scripts in `join/`, outputs in `output/`.

**Deliverable:** `output/couple_separate_joined_150mm.3mf` (+ `.obj/.mtl`
fallback). 56.94 × 63.47 × 150.00 mm, 1,880,739 verts / 3,761,610 faces,
**one fused body**, 0 open edges. `verify_3mf.py` passed with a warning of 12
non-manifold edges (zero-volume pinch points re-collapsed by the 3MF's
coordinate rounding — EXP-084). **Not opened in a slicer.**

| filament | hex | where | area |
|---|---|---|---|
| white | `#F4F2ED` | sherwani, trousers, blouse, jasmine, plume | 17.2% |
| dark brown | `#3B281D` | hair, beard, brows, lash lines | 2.3% |
| red | `#B5212B` | turban, shawl, shoes, her lips and bindi | 29.9% |
| blue | `#1E3A9E` | saree | 19.0% |
| Apricot Skin | `#E8A87C` | faces, hands, arms | 7.0% |
| gold | `#D4A72C` | borders, dupatta, jewellery, collar, brooch | 24.6% |

Pipeline, each step idempotent:

1. `export_v3.py` — posed vertices + texture colour per vertex out of
   `couple_assembly_refined_v3.blend`, exactly as reviewed.
2. `weld.py`, `repair.py`, `orient.py` — weld by position, close pinholes,
   make every face agree on winding (EXP-082). Both figures 0/0, oriented.
3. **The kiss** (`landmarks.py`, `facecam.py`, `pick.py`, `kiss.py`) — v3 had
   his nose 1.84 mm into her forehead at the chain and his lips 0.8 mm short.
   Fixed by **bride ×0.980 about her footprint** (matches the art's measured
   height ratio, 0.894 vs 0.896), groom head 0.3 mm forward. His nose now sits
   above the matha-patti chain in her hair, lips on her forehead below it.
   Candidates compared in `join/cands.png`. (EXP-083)
4. `overlap.py` — intersection by region before fusing: hands and hem still
   overlap; head contact is one 12 mm³ patch.
5. `union.py` — manifold3d union carrying colour and figure tag as vertex
   properties; 74-face sliver between the hands dropped; pinch points opened.
   (EXP-084)
6. `measure.py`, `color.py` — per-figure tone lists, graph cut, face boxes
   (no white on her face, smoothing at a third, no speckle pass), directional
   skin-inside-hair heal. First pass lost her brows and bindi and gave her
   white eyelids; fixed. (EXP-081)
7. `deliver.py` — 3MF + OBJ and per-layer filament use.

**Printing:** six filaments are live together on 110 layers and no pair ever
avoids sharing a layer (EXP-085). A four-toolhead U1 cannot print this file
with M600 pauses. Needs a decision: a six-slot printer, hand-painting the
smallest slot (dark brown, 2.3%), or a redesigned colour split.

Renders: `output/views.png` (repo renderer, reads the 3MF), `output/side_*.png`
and `output/turnaround.png` (four sides, one locked lens), `output/hero.png`.
Face checks: `join/bride_face_check.png`, `join/lab_head_90.png`.
