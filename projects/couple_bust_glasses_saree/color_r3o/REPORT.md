# Round r3o (2026-12-16): owner circles on the r3n front render: his hairline, her bangles
State: renders sent, waiting for the OK. NO print files. Both parts watertight, 1 body. Change check: groom only in the hairline box (20.4 mm2), bride only round the wrist / forearm edge.
| Circle | Cause | Fix | Result |
|---|---|---|---|
| Hairline | black paint stopped in chunks up to 1.6 mm below the sculpted crease | `tools/h1_hair.py`: clay_snap reach 1.6, then edge_cut without pins (0.6, 0.3) | edge on the clay valley 14 % -> 88 % |
| Bangles | colour ignored the 8 sculpted rings; elbow-side ring stopped early; undersides purple / skin | `tools/b0_map.py` (unroll wrist) + `tools/b1_rings.py`: grooves tracked -> ring middles as seeds, circle + 2nd harmonic per ring gives seeds all round -> watershed on clay curvature -> edge_cut | gold, purple x2, gold x2, purple x2, gold as the art, all the way round |
| Saree / forearm edge (in the same circle) | saw-tooth | same watershed, skin / saree seeds 1.2 mm inside | on the crease |
| Hidden strip between bangles and wrist | 66 mm2 saree colour, came out as a spot on the arm | `tools/b2_patch.py` (run after b1) | skin |
Order: b0_map -> b1_rings -> b2_patch; h1_hair. REUSABLE IDEA: one seed per sculpted part + watershed on clay curvature = one colour per part.
Failed: seeds only from the visible arc (undersides kept the old paint); "inside the ring circle = arm" mask (ate the gold ring; extrapolated plane is 1-2 mm off); flooding the saree border (notch in the gold border, so it keeps its own edge).
Left: ~3 mm2 gold spill onto a purple ring, seen only from below; right edge of the gold saree border a little wavy; ragged saree edge on her back. Gold to brush by hand 1173 mm2 (was 957: now includes the undersides, which do not show).
Not run: autocheck, B4 sweep, fragile gate, pause plan.
