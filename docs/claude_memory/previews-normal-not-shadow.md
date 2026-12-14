---
name: previews-normal-not-shadow
description: "Send LIT 3D previews (filament colours + light/shade, rv mode lit), never unlit flat-colour (looks 2D) and never AO shadow; send the normal flat-lit previews (render_outputs front/hero), not ambient-occlusion \"shadow\" renders; fix the model so it reads right in the normal render"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-11-20T09:07:32.313Z
---

The owner said (2026-11-20, man_black_polo): "don't send shadow one, normal one is better".

**Why:** the owner judges the model from the normal flat-lit preview. A shadow (AO) render that looks right while the normal one doesn't hides the problem. For example, an empty mouth slot looked open only with AO; in the normal render it showed skin-coloured shapes.

**How to apply:**
- Send the normal renders: `out/<name>-front.png` (the hero, see [[hero-render-recipe]]) and the face close-up.
- If a feature only reads with shadows (a cut opening, a crease), colour it so it reads in the normal render too, but NEVER black inside a mouth (owner rule); for a mouth opening ask which colour.
- AO renders are fine for my own checking, but don't send them.

Update 2026-12-14 (couple green saree): the owner said of unlit flat-colour renders (rv.py mode "flat"): "Na renders you sent are 2d".
- Customer/owner review renders = filament colours WITH plain light and shade (`rv.py` mode "lit"; `projects/couple_green_saree/color_v8/r_lit.py` makes hero + joined + faces + turnarounds).
- Unlit "flat" renders are for my own label checks only, never the review set.
