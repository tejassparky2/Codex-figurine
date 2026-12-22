# Anime elf eye contours · smooth revision

I smoothed and recut the colour boundaries on the original clay surface. The approved art guided the white lower edges and the contact between the upper liner and the iris. I kept the sculpted spikes and lower lash bumps, including their visible sidewalls. The original vertex positions match A10. The front render uses smoother eye lighting, and the comparison shows the actual flat colour labels before and after.

## Checks on the saved mesh

| Area | Viewer-left | Viewer-right |
|---|---:|---:|
| Skin inside the lash ring | 0 mm² | 0 mm² |
| Skin or white inside the lashes | 0 mm² | 0 mm² |
| Black inside the ring outside the iris or lashes | 0 mm² | 0 mm² |

Measured edge waviness fell 24% on average across the four sampled front arcs. The check used the same camera and flat material IDs, with the pointed tips assessed separately in the side renders. Both catchlights matched A10 pixel for pixel. The mesh has 2,981,622 triangles and zero open, non-manifold or zero-area triangles.

Two diagnostic overlays in the earlier folder were regenerated with identical bytes. The previous mesh and preview files were preserved.

[Mesh checks](diagnostics/checks.json) · [Front measurements](diagnostics/render_checks.json) · [Left side views](diagnostics/eye_L_views.png) · [Right side views](diagnostics/eye_R_views.png)

