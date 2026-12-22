# Spool clip (owner 2026-12-23)
Owner: "design prefer fit clib which stay on rool and when I unload and keep filament on table i can lock filament end with clip so it won't tangles", "Most filament I have are numakers", "For our clip keep simple and easy".
Then: "Just crave Y3D on clip", "It should fit and stay both when loaded or unloaded" (photo of his two spools on the U1), "Make it cooler and creative but easy to use and reliable".
Then: "Make more creative cool cute lovely but should be easy to use and reliable" -> v3.
**v3 = kitten with its yarn (current, `clip.py`)**: ears, eyes, whiskers, two paws = the spring lip that holds the filament end, heart, Y3D. 13 mm wide, 21.8 mm high, 3.6 mm above the rim (ears, 45 degree sides). `SpoolClip-Kitten-Test3-A1.3mf`: S, M, L, 31 min at 0.16, 3.7 g Black, Bambu warning empty, verify PASS. Calculated, not printed: grip 6-31 N, snap about 18 N, bend at most 2.0 %. Picture: `pic.sh`.
v2 (`clip_v2_monster.py`):
- v2 = a small monster that bites the filament: eyes above it, teeth on the spring lip, Y3D cut into the chin. One piece, `clip.py` (manifold3d), about 1 g, printed on its side (layers follow the U), no support, own one-layer brim only around it.
- Loaded: his two spools hang about 10 mm apart (read off the photo), so only 1.8 mm stands above the rim; filament holder on the OUTSIDE face; the part between the rims is 1.5 mm thin with sloped ends. Clip goes on the rim that looks away from the printer.
- Unloaded: the end is pressed DOWN between face and lip; that pushes the clip onto the rim.
- Sizes, dots on the inner leg: 1 = S rim 2.0-2.8 mm, 2 = M 2.8-3.6, 3 = L 3.6-4.5. Numakers' rim thickness is NOT known (no source gives it), so a test plate with one of each first.
- `SpoolClip-Y3D-Test3-A1.3mf`: 26 min at 0.16, 3.1 g Black, Bambu warning empty, verify PASS. Calculated, not printed: grip 5-25 N, filament snap about 17 N, bend at most 1.8 %.
- Many: `python clip.py plate M=24 many.npz` -> `scripts/export_paint.py` -> `scripts/a1_base_project.py IN OUT WORK "#0E0E10" wall_generator=arachne wall_loops=5 layer_height=0.16 brim_type=no_brim enable_support=0`. (100 % infill makes Bambu refuse the file; 5 walls already fill it.)
- Seen on MakerWorld (not copied): 372860 + 860914 (Numakers rim clips, PETG advised), 2404610 (sits in the two spool holes; reviews: holes of newer spools differ, often does not fit), 802915 MANTA (slides on the running filament; reviews split between "works" and "jammed my AMS": not for our long U1 prints).
