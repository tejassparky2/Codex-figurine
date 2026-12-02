---
name: hero-render-recipe
description: "Hero render" ALWAYS means the STRAIGHT FRONT view (owner rule); Blender mm scenes need camera clip_end raised or a seam appears behind the feet
metadata:
  type: feedback
---

**Owner rule (2026-11-19, repeated, so they had said it before): "hero render means front".**
When the owner asks for the hero render, send the straight-front view of the full figure, camera square to the
face, no yaw. Never send a three-quarter or rotated view as the "hero". Angled views are extras, and only when asked.
I got this wrong on man_black_polo by sending a 24° rotated lit render.

Customer-facing figurine renders: `projects/barista/hero.py` (one still) and
`sheet.py` (four-side turnaround). The hero still must use a front camera (yaw 0), ~190 mm lens, four area
lights, world gradient backdrop, shadow-catcher floor (default; `HERO_FLOOR=real`
with `HERO_TILT_DEG=9` gives a tabletop look instead). In Codex-figurine jobs, the straight-front file is
`out/<name>-front.png` from render_outputs.py. Its `-hero.png` is rotated, so don't send that as the hero.

**Set `cd.clip_end` large (200000).** These scenes are built 1 unit = 1 mm with
the camera ~900 mm out, and Blender's default clip_end is 1000 units — so
everything more than ~100 mm behind the figure is clipped.

**Why:** that clip produced a hard horizontal seam just behind the feet, and it
was misdiagnosed three times (2026-11-16): as a floor plane's far edge, as a
cyclorama too tight to hide (the cove at 700 mm behind was simply never
rendered), and as a shadow catcher's uniform veil (tried compositing a
transparent-film render; that added halos and kept the band). One line —
`clip_end` — fixed all of them.

**How to apply:** any Blender scene authored in mm with a camera more than ~1 m
from geometry that matters needs clip_end raised. When a background shows a
straight seam, check the camera clip planes before redesigning the set. Never
judge filament colour from these renders — use the flat orthographic
`render_lab.py`. See [[always-four-side-turnaround]].
