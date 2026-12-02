---
name: renders-no-props
description: "Presentation renders show only what will be printed: plain light studio backdrop, no wood desk or other props"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-11-28T15:34:48.736Z
---

On 2026-11-28 I started a Blender render of the Dr. Khyati Dixit name plate on a wooden desk. The owner stopped it: "Please no wood we don't have it".

**Why:** a prop in a render reads as part of the product. The owner and the customer can mistake it for something we will make or supply, such as a wooden plate.

**How to apply:**
- In product renders, show only the printed parts, in their real PLA colours.
- Use a plain light grey studio sweep with soft lights.
- In Blender, at mm-scale (×0.001 m), keep area lights at about 3–10 W and the world strength at about 0.12. At 100 W+ the render blows out to white.
- Script: `projects/couple_army_doctor/nameplate/render_blender.py`. See also [[hero-render-recipe]].
