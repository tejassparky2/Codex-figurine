# Face-only model comparison

The user supplied a Meshy 3MF and a Tripo GLB to improve the wedding-couple faces. Original files were copied into `input/` and preserved unchanged. File hashes and measurements are in `comparison_inventory.json`.

## Recommendation

**Use Meshy as the facial geometry candidate.** This is a visual judgment from neutral-material Blender renders, not a quantitative claim of exact reference matching. Meshy's eyelids are thinner and read as closed more naturally; beard/hair strands and jewelry are modeled in relief. The Tripo bust also contains considerably more facial detail than the earlier full-body model, but its closed-eye lashes/lids form broader projecting ledges.

See `renders/face_geometry_comparison.png`; also inspect `meshy_clay_faces_other.png` and `tripo_clay_faces_other.png` for the opposite side. `tripo_textured_faces.png` demonstrates the difference between image-texture detail and physical relief.

| Property | Meshy 3MF | Tripo GLB |
|---|---|---|
| Vertices, as stored | 864,699 | 429,390 |
| Triangles | 1,729,636 | 818,262 |
| Welded connected bodies | 1 | 1 |
| Open edges | 0 | 0 |
| Non-manifold edges | 6 | 0 |
| Watertight under the repository check | No | Yes |
| Embedded image textures | None | JPEG base-color texture |
| Painted/color regions | None; white filament entry only | Image texture through UVs |

The Meshy filename says `texture`, but the ZIP contains no texture image files, no material color groups, and no per-face paint assignments. Its six non-manifold edges need review before printing; source edge lengths range from about 0.047 to 1.395 mm. A closed boundary count alone does not establish watertightness. The 3MF contains Bambu X1 Carbon project settings, which are not a U1 printer setup; only geometry was read here.

## Fitting to the existing figurine

Both inputs are head-and-shoulder busts with generated shoulders and flat bottoms, not replacement face masks or pre-fitted heads. The Meshy bust is currently 177.05 × 149.34 × 150 mm; that 150 mm is the bust's height, not the intended full-body height. It must be resized and registered to the existing 150 mm full-body model. Differing head/shoulder proportions and their connected forehead contact mean that neck seams, joins and alignment require design; no drop-in fit or glue-ready split has been created.

The next useful input is **Meshy's original textured GLB**, preferably the highest-detail version already available. That provides its own color boundaries while keeping the chosen geometry. The supplied Tripo texture could be a reference or transfer source, but the two meshes are not coordinate-aligned and cannot safely share paint directly.

## Inspection artifacts and reproduction

`meshy_inspection.blend` and `tripo_inspection.blend` normalize their respective busts to 100 mm Z height for visual inspection. These files are not print deliverables and do not replace original scale. `render_normalization.json` records the scale factors and dimensions. Render cameras and lighting are common, but poses and proportions differ; the comparison is not pixel-registered.

```powershell
& .\.venv\Scripts\python.exe projects\face_model_comparison\inspect_models.py
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --background --factory-startup --python projects\face_model_comparison\render_comparison.py
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --background --factory-startup --python projects\face_model_comparison\render_faces.py
```

No regeneration, paid API use, file upload, geometry repair, recoloring, printer command or head/body joining was performed during this comparison.
