---
name: teeth-same-as-art
description: "Open smiles: teeth must look like the approved picture (single teeth, lower row, dark corners), not a plain white band; trace them in round 1"
metadata:
  type: feedback
---

For a face with an open mouth the owner wants the teeth "as same as art" (order 55, 2026-12-23): single rounded teeth in the picture's sizes, the lower row a step behind, dark corners when the picture shows them.

**Why:** Tripo teeth had pointed eye teeth, gaps and open corners; I passed them because the paint was clean. A plain even white band was then still not enough for him.

**How to apply:** compare the mouth with the approved picture in round 1; use `scripts/auto/teeth_fill.py --art teeth.json` (trace from a 10x crop). Lips stay skin colour. See [[clay-follows-paint]], [[check-sides-not-only-front]], [[print-resolution-is-the-bar]].

**2027-01-02, order 63: "Why you don't follow rules how many time I have said no black in mouth".** Never black inside a mouth, also when the approved picture is dark there: teeth white, everything else in the mouth skin. `scripts/qa/mouth_black.py MESH --pal .. --fix OUT` right after the teeth; `colour_pics.py` and `face_lines.py` refuse black mouths. The owner's rules stand above the approved picture: check a new picture against RULES 4 before copying it.
