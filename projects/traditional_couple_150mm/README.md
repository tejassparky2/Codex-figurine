# Traditional couple — 150 mm, six-color review model

User specifications: 150 mm height; replace ivory with white and maroon with red. Snapmaker U1 with four toolheads; manual pauses/swaps are acceptable. Original source GLB SHA256: `4A299789E84C865D18DF7F87B30C2C7CAA5864F94FE07AD935D867B12821B733`. It matches `../wedding couple/models/wedding_couple_textured.glb` exactly. Original source files and previous painted models were preserved.

Output dimensions: 69.96 × 48.21 × 150.00 mm. Six palette entries, in file order:

1. Red `#C82020` — turban, shawl, shoes.
2. Royal blue `#10326F` — saree.
3. Gold `#C2924A` — borders, drape, jewelry.
4. White `#FFFFFF` — sherwani, trousers, blouse fabric, flowers, plume.
5. Skin `#C08A5A`.
6. Dark hair `#2B170E`.

Hex values are visualization approximations; actual appearance depends on the loaded filament. No filament brand/color measurements were supplied.

The model reuses the prior six-color face assignments and geometry, uniformly scales it, and makes local corrections: red islands on the groom's beard become dark hair; source-texture chroma restores white blouse fabric while retaining gold cuff/trim. Geometry is unchanged apart from uniform scale and translation. This does not reconstruct any sculptural details absent from the supplied model.

## Files and validation

`models/traditional_couple_150mm_6color.3mf`: material-color review/export model, not printer-specific G-code or a verified U1 slicing project.

`models/traditional_couple_150mm.blend`: editable Blender scene built from the same output geometry and per-face materials. Blender Cycles previews are `models/blender_*.png`. Their camera names describe orbit positions, not semantic front/back.

`models/traditional_couple_150mm_views.png`: actual exported 3MF rendered from five directions. OBJ/MTL fallback is also included.

Verification: independent trimesh load with `process=False`; build placement, dimensions, six color entries and per-face distribution checked with `scripts/verify_3mf.py`. One body; **not fully watertight: one open edge and seven non-manifold edges inherited from the prior model**. No promise is made that a slicer repairs these correctly; inspect repair and slice preview before printing. Pipeline offline checks passed 25/25 after installing missing environment dependencies. Output has not been opened or sliced in Snapmaker Orca.

## Four toolheads and six colors

`audit.json` records surface color heights sampled every 0.2 mm. Five colors overlap on 321 sampled layers, with conflicting layers between 36.3 and 124.7 mm. This is a surface-triangle audit, not actual sliced toolpaths. It demonstrates that a simple two-pause, two-swap plan is not established. Preserving all six colors can require repeated manual swaps within overlapping layers, a revised color arrangement, or separately printed components. No automated pause commands or printer instructions have been generated.

## Reproduction (PowerShell, repository root)

```powershell
& .\.venv\Scripts\python.exe 'projects\wedding couple\work\prepare_150mm.py'
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --background --factory-startup --python 'projects\wedding couple\work\blender_150mm.py'
& .\.venv\Scripts\python.exe scripts\render_3mf.py 'projects\traditional_couple_150mm\models\traditional_couple_150mm_6color.3mf' -o 'projects\traditional_couple_150mm\models\traditional_couple_150mm_views.png'
& .\.venv\Scripts\python.exe scripts\verify_3mf.py 'projects\traditional_couple_150mm\models\traditional_couple_150mm_6color.3mf'
```

All work was local. No Tripo generation, paid API operation, or model upload was performed.

## Closed-eye refinement

User requested keeping the eyes closed and matching the reference lids/lashes more closely. `models/traditional_couple_150mm_closed_eyes.3mf` is the new version; the previous model remains untouched. Jagged dark blobs were cleared to skin and replaced with narrow curved closed-lid lines, with two short lashes on the bride's visible eye. Groom's two visible eyes were refined. The bride's mostly occluded far eye was preserved.

`refine_closed_eyes.py` records the three anatomical coordinate frames and widths (0.29 mm groom, 0.34 mm bride; lash details approximately 0.22 mm). Local two-level triangle subdivision improves painted boundaries without moving the sculpted surface. No eye whites, irises, new palette colors, or anatomical reconstruction were introduced. The source eyelid sculpt still differs from the photo; this is a closer painted interpretation, not an exact recreation. Small lashes can be lost at a 0.4 mm nozzle; inspect sliced paths before printing.

Output: 396,886 vertices, 793,843 triangles, 69.96 × 48.21 × 150 mm, six colors. Independent 3MF validation passes. Inherited one-open-edge/seven-non-manifold-edge warnings remain unchanged. Pipeline checks: 25/25 pass. Actual 3MF five-view render is `models/closed_eyes_views.png`; Blender closeups are `models/eyes_*_after.png`; editable scene is `models/traditional_couple_150mm_closed_eyes.blend`. No Snapmaker Orca inspection or slicing was performed.

Reproduce with the project `.venv/Scripts/python.exe refine_closed_eyes.py` (path from repo root: `projects/traditional_couple_150mm/refine_closed_eyes.py`), then Blender `--background --python projects/traditional_couple_150mm/blender_closed_eyes.py`, then the existing render/verify tools against the new 3MF.
