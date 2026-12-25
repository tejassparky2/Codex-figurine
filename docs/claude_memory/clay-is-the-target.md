---
name: clay-is-the-target
description: "Sculpted eyes/brows/lashes/hair are coloured by the CLAY, never by an art outline; score against the clay; apply the job's earlier owner decisions first"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 5fae27c3-ba11-4497-b57c-ccb48bc875c2
  modified: 2026-12-14T06:06:33.229Z
---

On 2026-12-14 the owner looked at the couple green saree round 3 and said "on what based is this colored? Eye eyebrows lashes hair edges all left out". He then asked "what you did tonight when i said so many times to use all?"

What went wrong overnight:
- Brows were an art outline (hybD), and lashes a designed planar band.
- I picked them because they scored best on IoU against the ART.
- The sculpted brow tails, lid relief and hair boundary were left unpainted.
- This ignored the owner's own decision for that job on 2026-12-12 ("trace the geometry and color as we do" = whole sculpted brow), and PROVEN_METHODS rows T0, C2b and C5.
- Instead I spent the night on new tools and experiments.

**Why:** the owner judges a printed sculpt. Paint that leaves sculpted relief unpainted reads as "left out", however close the outline is to the art.

**How to apply:**
- Before any face work, look at the grey clay (T0).
- Every SCULPTED feature (brow ridge, lid/lash relief, hair strands, hair boundary) is coloured by its relief and creases. Measure it against the clay: raised-but-unpainted mm² and paint off the relief. Art IoU is information only.
- Re-read the job's earlier owner decisions (`docs/OWNER_REQUESTS.md`, SESSION_LOG) and apply them first.
- Experiments come after the proven chain has been applied, not instead of it.

Related: [[apply-proven-methods-by-default]], [[anime-sculpted-eyes-method]], [[fit-geometry-per-model]].

**Owner, again on 2026-12-14 (saint r2):** "tripo does very good geometry clay you don't need art you can just see art colors and trace geometry and paint accordingly". This now covers EVERY job and every part, not just faces:
- the ART decides only which colour each sculpted part gets;
- the CLAY decides every edge.

On the saint I briefed "lids skin" from a misreading. The art shows the lid rims white, so the fix was to give the rim the art's colour (white) and to trace the clay rim for the edge, not to fit the art's outline.

**2026-12-25, coder man:** the owner took 9.3 mm2 of black off the smooth lip under the moustache in Orca himself ("there were leaks in here i fixed them"). bare_edge.py had listed it and I had called it "one joined line". A listed spill on a face is repaired, never explained away.
