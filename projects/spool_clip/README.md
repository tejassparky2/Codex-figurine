# Spool clip (owner 2026-12-23)
Owner: "design prefer fit clib which stay on rool and when I unload and keep filament on table i can lock filament end with clip so it won't tangles", "Most filament I have are numakers", "For our clip keep simple and easy".
- One piece, `clip.py` (manifold3d): a U that springs on the rim, filament end pressed in from the outside. 12 mm wide, about 1 g, printed on its side (layers follow the U), no support, own one-layer brim only around it.
- Sizes: S rim 2.0-2.8 mm (1 groove on the back), M 2.8-3.6 (2 grooves), L 3.6-4.5 (3 grooves). Numakers' rim thickness is NOT known: no source gives it; clips on MakerWorld show a thicker lip at the edge. So a test plate with one of each first.
- `SpoolClip-Test3-A1.3mf`: 22 min, 3.3 g Black, Bambu warning empty, verify PASS. Calculated, not printed: grip 6-33 N, filament snap 11-28 N, bend at most 1.9 %.
- Many: `python clip.py plate M=24 many.npz` -> `scripts/export_paint.py` -> `scripts/a1_base_project.py IN OUT WORK "#0E0E10" wall_generator=arachne wall_loops=5 layer_height=0.2 brim_type=no_brim enable_support=0`. (100 % infill makes Bambu refuse the file; 5 walls already fill it.)
- Mouth looks outside on purpose: the running filament between the rims can never catch in it.
- Seen on MakerWorld (not copied): 372860 + 860914 (Numakers rim clips, PETG advised), 2404610 (sits in the two spool holes; reviews: holes of newer spools differ, often does not fit), 802915 MANTA (slides on the running filament; reviews split between "works" and "jammed my AMS": not for our long U1 prints).
