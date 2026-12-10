# anime_elf_staff A2d: strength leftovers as ADDITIVE solids (URGENT, 35 min, parallel to A2c)

Owner: "make sure all overhangs are strong enough to survive support removals and shipping". A1/A2/A2b never got to
these (time box). A parallel worker (A2c) is rebuilding the fists/staff; you must NOT edit the figure mesh. Instead
build ADDITIVE closed solids that the coordinator will union (manifold3d) into the figure afterwards.
Reference geometry: `work/raw150.npz` (figure coordinates are the same in every A-round file; front = -Y,
150 mm). Fragile gate outputs: `work/gate_a2b_fig/fragile.json` (features + positions), A1_REPORT.md table.

## Items
1. Twin tails: the right tail tip is 0.97 mm² (needs >= 2 mm²); hair locks 1.0 / 1.7 mm² (gate features #19 / #22).
   Thicken tips by a solid that hugs the tip (offset-shell of the tip region, 0.4-0.6 mm, closed), and if a tail hangs
   free from the back/cape at the print tilt (-45), add a hidden bridge at the BACK (>= 2.5 mm², tapering, behind the
   tail, not visible from the front +-35).
2. Ear tips: measure sections (>= 1.9 mm² within 2 mm of the tip); cap thin tips with a hugging solid if needed.
3. Cape edge + skirt hem (gate FAIL, free spans 41 / 52 mm, sheets): measure the sheet thickness along the edges;
   if < 1.2 mm, add an INSIDE thickening solid (offset inward, hidden under the cape/skirt), so the edge reaches 1.2 mm.
   Report the thickness map numbers (p5/median) before/after.
4. Anything else the gate lists < 1.9 mm² that is not the staff/fists.
Each solid: closed, manifold, overlapping its host by >= 0.2 mm so the union fuses; colour label = host label.
Output: `work/a2d_add.npz` (v, f, l per face, `item` id per face) + a JSON table (item, volume, section before/after,
visible? y/n) + a test union with `work/figure_a2b.npz` (only to check: 1 body, watertight, re-run fragile gate at -45
on that union and report). Renders: each item before/after close-up (front and back), 5-view turn of the test union.
Reply: report + PROVEN rows. No colouring, slicing, git.
