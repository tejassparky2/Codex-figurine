---
name: figurine-faces-need-scale
description: A 150 mm two-figure couple gives ~20 mm heads, which cannot carry a face in 6 filaments - no colour tuning fixes it
metadata:
  type: project
---

At 150 mm for a two-figure couple each head is about 20 mm and an eye is about
1 mm. Six flat filament colours cannot draw a face at that size - the closed eye
reduces to a dot regardless of how well the colour is routed.

Tejas rejected two separate joined models on face quality before this was named
as a scale limit rather than a colour fault. Several colour-tuning passes were
spent on what was really a resolution problem.

**Why:** filament count and head size, not mesh quality or palette routing, set
the ceiling on how well a face reads.

**How to apply:** when a face has to read, print the bust on its own at
100-150 mm rather than the couple at 150 mm. If the couple at 150 mm is the
product, say up front that faces will be suggestion-level, and consider porting
the hand-painted eyelid/lash/lip vector shapes in
`projects/meshy_body_join/final_color_specs.json`. See also
[[tripo-crumpled-cheek-bands]].
