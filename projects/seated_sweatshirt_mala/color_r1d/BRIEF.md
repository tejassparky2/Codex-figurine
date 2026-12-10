# seated_sweatshirt_mala r1d: colour EVERY sculpted hair strand of brows + moustache (owner circles on r1c)

Owner 2026-12-10 on r1c: "Better but still not colored full correctly to clay mainly mustage", with 5 circles
(`color_r1d/owner_circles_r1c.jpg`, a bust-front view):
1. image-left brow, OUTER tail: sculpted strands continue past the black (skin-coloured clay strands).
2. image-left brow, INNER end (towards the bindi/nose bridge): strands left skin.
3. image-right brow, INNER end: strands left skin.
4. + 5. moustache, BOTH mouth corners: the sculpted moustache curls down past the corners (~1.3 mm below the corner
   chord). r1c left them skin with a "no droop" lip guard. The owner wants them BLACK: colour the full clay moustache.
Rule (same as r1c): colour exactly what the sculpt has. Every raised hair strand of the brows and the moustache is
black, up to its foot; no skin-coloured strand texture anywhere on them. Only the lips and smooth skin stay skin.

Input `color_r1c/final_r1c.npz` (eyes, nape, specks, mala, bindi unchanged). Reuse r1c's `c1_trace.py`, c2-c5, and the
registry tools (relief.py band-pass per-vertex relief, hmap, conforming_cut). TIME BOX 30 min, checkpoint at ~15 min.
Renders only, no git, change only brows + moustache.

## How
- Find strand texture by SHAPE, not by the current paint: fine-scale band-pass relief (height above a ~0.3-0.5 mm
  smoothed copy) and its direction coherence; hair strands are long parallel ridges/grooves of higher amplitude than skin
  pores. Grow each brow/moustache region from its current black over connected strand texture until it reaches smooth
  skin (pore-level relief). Then close / open / smooth like r1c and conforming-cut.
- Moustache: drop the r1c lip guard; keep only the LIPS (the lip surface below the moustache foot) as skin. Include
  both corner curls to their tips.
- Check each of the 5 circles on a grey | r1c | r1d crop at 50 px/mm from the bust front AND yaw +-35 (owner looks at
  the bust front): no skin-coloured strand left inside the circles.

## Report
Per circle: mm² added, before/after crop paths. hair_edge_score, view_sawtooth (`--views=`), islands, outside-box
change ~0. Renders like r1c (face close-ups grey | r1c | r1d, bust-front hero, art side-by-side). Reply with the report
text and the PROVEN row table.
