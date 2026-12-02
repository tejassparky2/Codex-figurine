---
name: tripo-crumpled-cheek-bands
description: Tripo busts can return crumpled surface bands on the cheeks that smoothing cannot repair - regenerate instead
metadata:
  type: project
---

On the wedding-couple bust (15 Nov 2026) Tripo returned a crumpled, creased
band running from temple to jaw on **both** faces, with a sharp seam edge
against clean skin. The source art was verified clean at that spot, so it is a
reconstruction error, not something inherited from the image.

It is not low-poly: the band's triangles are ~0.078 mm edge against ~0.147 mm
on clean skin, i.e. *denser* than its surroundings. It is dense but folded.

**Taubin smoothing (lambda 0.6 / mu -0.63, 120 pairs, decaying halo, skin only)
cut measured roughness 0.127 -> 0.077 and the band was still plainly visible.**
A plain Laplacian with a binary mask is worse still - it collapses the patch
into a hard-edged plateau. Do not spend time repairing this class of defect.

**Why:** there is no information to recover; the surface is folded, not noisy.

**How to apply:** render the faces in flat grey at high zoom as soon as a bust
arrives, before building anything on it. If a crumpled band is present,
regenerate rather than repair. See `projects/tripo_body_join/fix_cheek.py` for
what was tried. Relates to [[glb-often-printable-skip-convert]] and
[[figurine-faces-need-scale]].
