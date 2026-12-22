# Anime elf eye colours

I traced the upper liner, lid ridge, outer wings, spikes and lower lash bumps on the grey clay from several angles. I made those raised surfaces black and filled the exposed eyeball white out to the lashes on both outer sides. The iris contours follow the existing round discs. Both catchlights matched A10 pixel for pixel in the front check. The new colour boundaries were cut into the triangles with `pipeline/conforming_cut.py`.

## Measured on the final mesh

Left and right are as seen in `face_front.png`. These are sums of triangle area inside the traced regions, in mm².

| Eye | Skin inside the ring | Skin or white inside the lash | Black inside the ring outside the iris or lash |
|---|---:|---:|---:|
| Viewer-left | 0 | 0 | 0 |
| Viewer-right | 0 | 0 | 0 |

The saved mesh has 2,907,328 triangles, zero open or non-manifold edges and zero zero-area triangles. The original vertex positions and A10 input hash matched. The front render uses the original 1100 × 900 camera. The two owner-circled spots passed separate checks on the saved mesh. I also inspected clay, lit and flat views at front and oblique angles. Verification details are in [mesh checks](diagnostics/checks.json) and [front-render checks](diagnostics/render_checks.json).

