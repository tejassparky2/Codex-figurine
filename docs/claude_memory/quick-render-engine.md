---
name: quick-render-engine
description: Review and customer pictures = scripts/quick_render.py (our GPU studio renderer, 1-2 s a picture), not Blender and not Forma
metadata:
  type: feedback
---
Owner 2026-12-18 asked to stop waiting for Blender ("use forma for everything currently blender does", then "should we use forma or make our own fast quick engine"; on seeing ours: "2-3 minutes to 1 seconds we should have do it before").

**Why:** measured on the 5.5 M-face couple bust: Blender about 1-3.5 min a picture, ours 1.6 s. Forma 0.4.6: 21 s for a 1.2 M-face crop, max 200 000 faces per file, draws dark lines at the joins.
**How to apply:** `scripts/quick_render.py OUT mesh.npz --pal JOB.yaml [--shot name:yaw:box] [--clay]`; after changing it run `scripts/selftest_quick_render.py` (pixels against an independent ray tracer). For MY OWN checks while fixing use `--fast` / `shot(fast=True)` (no shadow lights, 0.06-0.1 s at 900 px; owner 2026-12-18: "for your work fixing things I think you don't need lights ... lights is needed only to show render for customer and for me to spot leaks"). Differences from Blender: no bounced light, gold reflections simpler. Forma stays for designing simple CAD parts. [[lit-previews]] [[customer-renders-white-no-files]]
