# Reference detail refinement — 150 mm

Recommended slicer review file: **traditional_couple_150mm_painted.3mf**. The standard `traditional_couple_150mm_refined.3mf` is retained as the geometry/color master; Snapmaker Orca imported that standard colorgroup file as a single turquoise object. The painted version was subsequently opened in Snapmaker Orca and its six colored regions were visibly confirmed.

## Improvements

- Preserved the previously refined closed eyes and lashes.
- Replaced jagged eyebrow islands with tapered curved strokes.
- Smoothed hair/beard and clothing color boundaries, with local conforming subdivision.
- Restored gold earrings, necklace and forehead jewelry from the aligned original texture within anatomical bounds.
- Traced the bride's lip profile in red, excluding reddish nose/face shadows.
- Tuned preview colors toward the reference while retaining the user's white-for-ivory and red-for-maroon choices.

Six filament entries in file order:

| Entry | Region | Preview hex |
|---|---|---|
| 1 | Red clothes, turban, shoes, bride lips | #C82020 |
| 2 | Royal-blue saree | #123C9C |
| 3 | Gold borders, drape, jewelry | #D8A13B |
| 4 | White clothes, flowers and plume | #FFFFFF |
| 5 | Skin | #E9AC70 |
| 6 | Dark hair, beard, brows and lashes | #211913 |

These entries are not a verified assignment to physical U1 toolheads. Filament appearances depend on the user's actual spools; preview hex values are not color measurements of those spools.

## Checks and remaining limits

Dimensions: **69.96 × 48.21 × 150.00 mm**. One connected body, 590,272 vertices and 1,180,615 triangles. Independent `trimesh.load(process=False)` passes for the standard master; for the painted project it returns zero faces because this loader does not follow its component references, so that independent check is inconclusive. The painted project's geometry and colors were instead confirmed in the actual Snapmaker Orca viewport. Both files pass the internal repository verification tool. Offline pipeline tests pass 25/25. The actual standard and painted outputs were rendered with `render_3mf.py`. Multi-angle Blender Cycles closeups and full views were visually inspected.

The inherited topology warnings remain **one open edge and seven non-manifold edges**. No volumetric sculpt reconstruction, pose change, or reference-perfect facial reproduction was performed. Original files remain intact. New mesh points lie on existing triangles; subdivision enables finer color boundaries but cannot restore missing anatomical/decorative geometry.

**Snapmaker Orca review confirmed color import, not printing readiness.** Loading the minimal painted project did not supply a usable U1 printer/process profile and displayed an out-of-bed/build-volume error. Before slicing, select the actual Snapmaker U1 printer and appropriate process/material presets, arrange the model fully on the plate, and inspect repair and layer paths. Do not print this project unchanged.

Earlier surface audits found five simultaneous colors on some layers. Four U1 heads therefore need an explicitly planned manual-swap workflow or a revised color/part arrangement. No swap schedule, printer connection, G-code generation, or print command was performed.

## Reproduce from the repository root

```powershell
& .\.venv\Scripts\python.exe projects\traditional_couple_150mm\refine_details.py
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --background --factory-startup --python projects\traditional_couple_150mm\blender_final_refined.py
& .\.venv\Scripts\python.exe scripts\colorgroup_to_painted.py projects\traditional_couple_150mm\models\final_refined\traditional_couple_150mm_refined.3mf -o projects\traditional_couple_150mm\models\final_refined\traditional_couple_150mm_painted.3mf --name 'Traditional couple 150mm six colors'
& .\.venv\Scripts\python.exe scripts\verify_3mf.py projects\traditional_couple_150mm\models\final_refined\traditional_couple_150mm_painted.3mf
& .\.venv\Scripts\python.exe scripts\render_3mf.py projects\traditional_couple_150mm\models\final_refined\traditional_couple_150mm_painted.3mf -o projects\traditional_couple_150mm\models\final_refined\painted_verified_views.png
```

`refinement_audit.json` contains the source hash and edit counts. The `.blend` scene preserves editable materials and actual exported geometry. OBJ/MTL is provided as a fallback. All processing was local; no model regeneration or paid API call occurred.
