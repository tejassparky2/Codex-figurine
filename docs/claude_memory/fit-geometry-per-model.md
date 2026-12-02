---
name: fit-geometry-per-model
description: "On a regenerated or new mesh, re-fit held objects and re-measure head pose; copied tolerances leaked whisky onto fingers. Tiny round features need decal_refine"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 7166c202-1431-4dab-a0f5-0d545907a58d
  modified: 2026-11-25T12:50:04.036Z
---

Never copy geometric constants (glass radius, liquid line, eye windows) from one model to the next, even for a regenerated version of the same figure. Fit them again on the new mesh.

**Why:** man-with-drink v2's glass was 7.56 mm in radius against v1's 6.69 mm. v1's radius limits painted whisky orange onto the fingers (41 mm²). That became owner round 6.

**How to apply:**
- **Held objects** (glass, cup): fit them by geometry (RANSAC circle on the wall). Inside the radius is the object; just outside, only outward-facing faces within 0.25 mm count. Up-facing faces below the object's underside are fingers. Tool: Codex-figurine `claude works/man-with-drink-v2/tools/glass_axis.py` + `detail.py`.
- **Regenerated model:** measure its head pose against the photo first (`head_pose.py`: pupils on a straight-front texture render).
- **Hairline strands** painted skin by the texture: lock them by surface roughness (`hairline.py`, >6° normal deviation within 1.8 mm of the hair).
- **Irises, teeth and other features ≤ ~15 triangles across:** per-triangle paint turns their arcs into straight lines. Run `wedding-u1-skill/coloring/decal_refine.py` on tight windows after contour_split (it subdivides to 0.09 mm and stays watertight).
- **Expression complaints ("smile not matching"):** compare the Tripo texture with the art before regenerating. Usually the sculpt matches and only the paint lost the outline.

Related: [[printed-eye-construction]], [[codex-figurine-cloud-session]].
