---
name: verify-before-declaring-done
description: Show Tejas a large flat-shaded face close-up before calling a figurine finished - programmatic checks miss what he looks at
metadata:
  type: feedback
---

Twice on the wedding couple (15 Nov 2026) a model was reported as finished on
the strength of `verify_3mf.py` passing plus a small multi-angle render, and
Tejas immediately found a defect in it - first a 2 mm shelf at the shoulder
seam, then lines on the bride's cheek. Both were visible, but not at the render
size used to sign off.

**Why:** the programmatic gates check topology, palette and encoding. They say
nothing about whether the thing looks right, and a 620 px full-body render
cannot show a 2 mm feature on a 20 mm head.

**How to apply:** before saying a figurine is done, render the faces at high
zoom in flat grey (`--shade 1.0`) for form and with `--shade 0` for filament
assignment, and show those. Say plainly what has not been checked - above all
that the file has not been opened in a slicer.

**2026-11-28, family #00025: printed twice and still wrong (paid reprints).** The bracelet and collar fixes never
reached the printed file, and the dad's left arm was navy where you can only see it from BEHIND. Owner: "verify each
and every part before export, each and every side and dimensions". Since then, before every delivery:
- decode the EXPORTED 3MF (not the working mesh) and render 8 sides + top + bottom with W x D x H printed on the sheet;
- make close-ups of every part, including the hidden ones: under the chins, behind heads, between bodies, the back;
- clip away occluders (heads, hair) to see hidden areas;
- check every item from the customer's and owner's complaint list one by one, against the art.
Tool: Codex-figurine `claude works/family-00025/tools/audit_views.py`. "Round neck" means a smooth U edge, not just
the collar removed: no V, no crease, no fold.
