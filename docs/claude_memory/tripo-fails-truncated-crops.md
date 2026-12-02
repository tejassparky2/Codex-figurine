---
name: tripo-fails-truncated-crops
description: Tripo cannot reconstruct a figure the artwork itself cuts off; flat relief art should be built from the art instead
metadata:
  node_type: memory
  type: project
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-10-18T03:13:25.054Z
---

Tripo image-to-3D fails when the crop's subject is **truncated by the artwork**
(e.g. a figure whose body disappears behind lettering). It invents the missing
half and returns an unreadable lump. Confirmed 18 Oct 2026 on the MANYA
keychain — ~35 credits wasted. Cheap pre-check: the returned bounding-box
aspect should roughly match the crop's aspect; MANYA's crop was 980x545 (wide)
but came back tallest in Y.

For flat moulded-rubber style art (name keychains, badges), skip Tripo entirely
and build a **relief directly from the reference image**: silhouette + per-region
distance-transform caps. Free, support-free, crisper lettering, exact match to
the art. See EXP-069 in `docs/auto_coloring.md` and
`projects/manya keychain/relief/`.

**Why:** image-to-3D is the only expensive step, and this whole class of job
doesn't need it.

**How to apply:** before any Tripo spend, check whether the subject's
silhouette closes in the crop, and whether the object is really 2.5D. Relates
to [[figurines-live-api-status]].
