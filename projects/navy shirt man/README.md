# navy shirt man — 5 filaments, 120 mm

Standing male figurine from a supplied Pixar-style render. 30.06 x 46.81 x
120.00 mm, one body, watertight.

| filament | region | area |
|---|---|---|
| `#1A1A1A` black | hair, eyebrows | 7.48% |
| `#2C3956` navy | shirt | 32.78% |
| `#6D8DB0` light blue | jeans | 35.22% |
| `#C29155` skin | face, arms, hands | 14.84% |
| `#D8D4CF` off-white | sneakers, watch | 9.68% |

Five colours — the U1's four toolheads plus one swap.

## The conversion call was NOT bought

Stage 3 normally spends two Tripo calls: `image_to_model` for the textured GLB
and `convert_model` for repaired geometry, because the GLB is documented as
"many shells, thousands of open edges" and unprintable. **Measured on this
model that is false.** Welding the GLB by vertex position gives:

```
0 open edges        1 connected body (100% of vertices)
131 non-manifold    -- the same sliver count Tripo's repaired output carries
```

`verify_3mf.py` confirms it independently through trimesh: watertight,
bodies=1, passed. So the geometry comes from the GLB and `convert_model` was
never run. See EXP-070.

This also removes the nearest-vertex colour fusion. Fusion exists to carry
colour from the GLB onto a *separate* mesh; here colour and geometry are the
same mesh, so every face already knows its own colour and nothing is matched
across two coordinate frames.

## Hair and shirt had to be separated by chroma, not colour distance

Hair `#40403E` and shirt `#2C3956` are **dE 21.0** apart — inside the range
that bleeds — so they quantise into a single slot at 40.26% of the surface, and
the hair would print navy. No palette fixes this.

Connectivity does not fix it either: they touch at the nape, so the dark slot is
**one island spanning z 45.9..120.0 mm**.

What separates them is **blue chroma measured on the model**:

```
shirt   b* ~ -22      z 52..97
blend   b* ~ -10      z 97..105
hair    b* ~  +0.5    z 105..120
```

Split on `b* > -11`, with `z > 95 mm` only as a guard so a dark shadow low on
the garment cannot be called hair. A plane alone would have sheared off the
sideburns and the hair at the nape.

Lab L gaps across the five slots max out at **25.4**, under the ~30 threshold,
so there is no ambient-occlusion bleed into black.

## Commands

```
python scripts/gen_textured_for_color.py "approved/navy_shirt_man.png" models   # GLB only
python scripts/palette_from_input.py "approved/navy_shirt_man.png" --glb <glb> -n 5 --from-model
python "work/from_glb.py"        # weld, orient, scale, quantise -> nsm_quant.3mf
python "work/finish.py"          # hair/shirt split -> nsm_print.3mf
python scripts/smooth_labels.py work/nsm_print.3mf -o models/navy_shirt_man_5col.3mf --smooth 6 --frac 0.60
```

Boundary edges 9,063 -> 7,982 (**11.9% smoother**), every slot held to within
0.01%.

## Verified

`verify_3mf.py` **1/1 passed** — 709,442 vertices, 1,419,000 faces, bodies=1,
0 open edges, 131 non-manifold (Tripo sub-nozzle slivers, auto-repaired on
import), 5 filaments. `render_3mf.py` run, 5 views, checked against the
approved art: hair, shirt, skin, jeans, shoes and the watch all read correctly
with no bleed.

**Not opened in a slicer.** Before slicing: `filament_max_volumetric_speed` =
12, not 25 (EXP-067), and check layer 1 is model-dominated rather than
support-dominated.
