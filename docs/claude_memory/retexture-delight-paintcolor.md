---
name: retexture-delight-paintcolor
description: Tripo Studio Texture tool "Remove Lighting" (20 credits) kills baked-shadow patches; ship paint_color 3MF for Orca/Snapmaker; MediaPipe misfits chibi faces
metadata:
  type: project
---
Learned 2026-11-18 on the garland maroon job (research report from another session + tests):
- Tripo Studio -> open the model's workspace -> left "Texture" tool: multi-view reference slots + "Remove Lighting" switch, 4K, 20 credits. Re-texturing the SAME geometry from edited art (e.g. recoloured outfit) works and gives flat colours (maroon L 16-20 vs red L 46-48) -> far fewer patches. Highlights vanish too, so add shine dots (face_fix.py).
- CONFIRMED 2026-11-21: Snapmaker Orca imports a colorgroup (p1=) 3MF all one colour (barista). NEVER ship colorgroup to the owner; convert with projects/barista/tools/to_paintcolor.py. Deliver mesh3mf.write_bambu_project paint_color 3MFs (*_painted.3mf) only.
- MediaPipe Face Landmarker (installed, model at tools/models/face_landmarker.task) detects these chibi heads but its eye/iris/brow outlines are too small/offset; lips OK. Use only as a cross-check.
**Why:** user kept seeing patches/leaks; root causes were baked shading + format. **How to apply:** for every new figurine, retexture with Remove Lighting before colouring (ask before spending credits) and ship paint_color files. See [[clean-edges-contour-split]], [[u1-gold-swap-handpaint]].
