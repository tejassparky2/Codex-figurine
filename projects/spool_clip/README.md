# Spool clip (owner 2026-12-23)
Owner: "design prefer fit clib which stay on rool and when I unload and keep filament on table i can lock filament end with clip so it won't tangles", "Most filament I have are numakers", "For our clip keep simple and easy".
Then: "Just crave Y3D on clip", "It should fit and stay both when loaded or unloaded" (photo of his two spools on the U1), "Make it cooler and creative but easy to use and reliable".
Then: "Make more creative cool cute lovely but should be easy to use and reliable" -> v3.
Then: "for clip the filament goes and it holds strong and when needed it comes smooth? and you can make it multi colur so it looks good cute creative cool" -> v4.
## v5 = V slot (current `clip.py`, 24 Dec ~13:20): the fit test was printed
Owner: "Filament clip small one good but Filament not getting locked and coming off". So S fits his spools (rim 2.0-2.8 mm); the v4 filament lock FAILED.
- Why: v4's mouth opened to the TOP, the way the loose end pulls, and it held only by a printed spring 0.15 mm tighter than the filament.
- v5: slot between paws and belly, open to the OUTSIDE: the filament is pressed toward the rim. V, 4 degrees a side (locks itself like a jam cleat), 1.50 mm at the bottom, 2.0 at the mouth, 4.4 deep; the slot waves
  0.3 mm along the filament, so it cannot slide. Calculated, pressed in with 20 N: slides above about 25 N (v4: 2.8), pulls straight out with about 21 N, filament bent 2.6 %. To open: lift one end and peel.
- Works for a slot printed 0.25 mm narrower to 0.2 mm wider than drawn; `slot_printed.py G-CODE` = the printed lines give exactly the drawn width.
- Grip on the rim as v4 (127 against 134 N/mm). Stands 5.5 mm out from the rim (v4: 4.6): keep it on the rim that looks away from the printer.
- `SpoolClip-3-NewLock-Test-Small-A1.3mf`: one small clip, one colour, 18 min, 1.6 g. Bambu warning empty, 0 patches in the air, first layer ok, verify PASS. NOT printed yet. When it locks: `four.sh S` = 24 small in 4 colours (the 24-plates
  in this folder are still v4: do not print them). Old design: `clip_v4_squeeze.py`. Pictures: `pic5.py`, `sect.py`, `compose5.py`.

## 24 Dec: four colours for the A1 (v4 files)
Owner: "Give filaments clips to print in a1 i have pink green white black loaded", then "Not pink it's in u1 instead of pink orange". `four.sh NAME` (t3, mix, S, M, L) with `kit_mix.py` (clips by size + body colour) and `pic3.py` (picture). White kittens with orange ears / cheeks / heart, green and orange kittens with white ones, white bright spots in every eye (white prints in every layer anyway: no extra change).
- `SpoolClip-1-FitTest-S-M-L-A1.3mf`: one of each size, one colour, 26 min, 3.7 g. FIRST: the clip was never printed, the rim size of his spools is not known. Dots on the inner leg: 1 = S (rim 2.0-2.8 mm), 2 = M (2.8-3.6), 3 = L (3.6-4.5).
- `SpoolClip-2-Kittens-24-S-M-L-A1.3mf`: 8 of each size, 9 h 47, white 64, black 15, orange 30, green 22 g, 193 colour changes, no supports, tower x 23-66 y 202-246. `...-24-all-S / -M / -L-A1.3mf`: 24 of one size, same hours, made and checked, not sent.
- 0.20 mm layers: 9 h 44 against 11 h 58 at 0.16; 24 white ones only: 7 h. A third body colour costs almost nothing more than a second one. First layer 25 / 45 mm/s (the clock stand came loose on this plate three times on 24 Dec).
- Checks: Bambu warning empty, 0 patches in the air, first layer ok (its brim warning is about the whole plate; every clip has its own one-layer foot around it, peel it off), verify PASS. Not printed yet.

**v4 = colour kitten whose paws SQUEEZE the filament (current, `clip.py`)**. v3 held the end only against popping out: its hole (1.85) was wider than the filament (1.75), so the end could slide lengthwise (same complaint as the MakerWorld Numakers clip). Now hole 1.6, mouth 1.35, spring 1.0 thick x 6.8 long. Calculated: squeeze 4.7 N, lengthwise slip above about 2.8 N, snap in and out about 12 N, bend 1.3 %; hole flared at both ends. NOT printed yet.
- Colour = 3 labels from the cutters (`colours()`): body, black (eyes, mouth, whiskers, Y3D), pink (ears, nose, cheeks, heart). Exact edges, no hand painting. Body spool is free: white, orange, light blue, pink with a red heart.
- `SpoolClip-Kitten-FitTest-S-M-L-Black-A1.3mf` = one colour, one of each size, 29 min: print FIRST (fit + squeeze).
- `SpoolClip-Kitten-Colour-24xM-A1.3mf` = 24 pieces, 8 h 25, 107 g (about 30 g clips, the rest purge and tower), about 135 colour changes: the changes depend on the HEIGHT, not on the number of clips, so always print many at once. Tower at x 15 y 195 (the default place ran 1 mm past the plate edge). Made in size M; make it again in the size that fits.
- `lay_colour.py GCODE Z,Z OUT.png` draws a printed layer in its colours. The slice of the DELIVERED file is `w_*/re/plate_1.gcode`, `w_*/out` is the first slice without the purge table (it said 6 h 56).
v3 (`clip_v3_onecolour.py`):
**v3 = kitten with its yarn **: ears, eyes, whiskers, two paws = the spring lip that holds the filament end, heart, Y3D. 13 mm wide, 21.8 mm high, 3.6 mm above the rim (ears, 45 degree sides). `SpoolClip-Kitten-Test3-A1.3mf`: S, M, L, 31 min at 0.16, 3.7 g Black, Bambu warning empty, verify PASS. Calculated, not printed: grip 6-31 N, snap about 18 N, bend at most 2.0 %. Picture: `pic.sh`.
v2 (`clip_v2_monster.py`):
- v2 = a small monster that bites the filament: eyes above it, teeth on the spring lip, Y3D cut into the chin. One piece, `clip.py` (manifold3d), about 1 g, printed on its side (layers follow the U), no support, own one-layer brim only around it.
- Loaded: his two spools hang about 10 mm apart (read off the photo), so only 1.8 mm stands above the rim; filament holder on the OUTSIDE face; the part between the rims is 1.5 mm thin with sloped ends. Clip goes on the rim that looks away from the printer.
- Unloaded: the end is pressed DOWN between face and lip; that pushes the clip onto the rim.
- Sizes, dots on the inner leg: 1 = S rim 2.0-2.8 mm, 2 = M 2.8-3.6, 3 = L 3.6-4.5. Numakers' rim thickness is NOT known (no source gives it), so a test plate with one of each first.
- `SpoolClip-Y3D-Test3-A1.3mf`: 26 min at 0.16, 3.1 g Black, Bambu warning empty, verify PASS. Calculated, not printed: grip 5-25 N, filament snap about 17 N, bend at most 1.8 %.
- Many: `python clip.py plate M=24 many.npz` -> `scripts/export_paint.py` -> `scripts/a1_base_project.py IN OUT WORK "#0E0E10" wall_generator=arachne wall_loops=5 layer_height=0.16 brim_type=no_brim enable_support=0`. (100 % infill makes Bambu refuse the file; 5 walls already fill it.)
- Seen on MakerWorld (not copied): 372860 + 860914 (Numakers rim clips, PETG advised), 2404610 (sits in the two spool holes; reviews: holes of newer spools differ, often does not fit), 802915 MANTA (slides on the running filament; reviews split between "works" and "jammed my AMS": not for our long U1 prints).
- One medium clip alone (`four.sh t1`) = 17 min against 26 min for all three sizes: print the three. `first_layer.py` warns on the single clip only because one small clip is printed slowly for cooling; measured on the lines: the outer wall hangs 47 % for one layer (z 0.6, a 45 degree step), 7 % after that, the same on every plate.
