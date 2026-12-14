---
name: previews-in-slicer-colours
description: "Every model preview sent to the user must be in the real filament colours, as the slicer shows them — never Tripo's texture colours"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-11-17T15:05:08.918Z
---

**2026-12-01 OWNER RULE (overrides the 2026-11-17 update below): "Don't give tripo texture as review for customer".** Customer review renders are ALWAYS in filament colours, with the designed eyes (Pixar recipe in [[printed-eye-construction]] for Pixar jobs) already applied. Tripo-texture renders are internal checks only.

**UPDATE 2026-11-17 (SUPERSEDED 2026-12-01):** the user said "Just give renders like this we do coloring after there approval". For a NEW Tripo model, send Tripo-texture Blender renders (render_bust.py) as ONE labelled strip: "Bust - Front", "Bust - Bride side", "Bust - Back", "Bust - Groom side". Do NOT run filament colouring until the client approves the model. The filament-colour previews below are for after approval.

Every preview of a 3D model that goes to the user must show the printed filament colours, the way the slicer will show them. That means the 3MF after colour routing to shelf spools, rendered with render_3mf.py and the Blender sheet.py/hero.py using labels.npy + the palette. Never send Tripo's own texture renders (render_bust.py without labels) as the preview.

**Why:** on 2026-11-17 the user said "I want you always to give in same filament colors as slicer" after receiving Tripo-texture 4-side renders of a new couple job. The customer approves what the print will actually look like. Texture renders show shading, gradients and colours that cannot print.

This applies to ChatGPT art previews too. ChatGPT paints skin warm tan; the user flagged it on 2026-11-17 ("Skin filament color not matching"). Fix it locally with `projects/couple_standing_v2/skin_to_filament.py`, which shifts only skin pixels to Apricot and keeps the shading. Its default is #DEA485, measured from real prints. #E2C4A6 was rejected as "too bright". Asking ChatGPT to recolour redraws the faces.

**How to apply:** after downloading a Tripo GLB, go straight through weld → 120 mm → repair/orient → filament colouring → verify_3mf / render_3mf → sheet.py + hero.py, and send those. Clay renders are fine as an extra shape check. Use spools from [[filament-stock]] only (no maroon). Keep the four-side rule from [[always-four-side-turnaround]] and check close-ups per [[verify-before-declaring-done]].

**Art too (owner 2026-12-14 "Only show in colors we have"):** before an art is approved, show it repainted in the shelf spool hexes (pipeline/rules.py SHELF): edit_render.py with the exact hexes, then snap each pixel to the nearest spool (projects/saint_serpent_throne/renders/simplified_v3_shelf.png). It shows clashes the AI art hides (Orange #F9A800 vs Silk Gold borders: low contrast).
