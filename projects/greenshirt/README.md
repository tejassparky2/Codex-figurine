# greenshirt — statue bust, 4 filaments

## Commands, in order

```
python3 scripts/remove_bg.py projects/greenshirt/input -o projects/greenshirt/nobg
python3 scripts/generate_render.py projects/greenshirt/nobg -o .../renders_statue \
    -s pixar -q high -v 2 -e "<statue extra, FINISH paragraph replaced>"
#   -> approved/client.png  (client chose v1)
python3 scripts/gen_textured_for_color.py .../approved/client.png .../models
python3 scripts/decimate_3mf.py .../models/client_geometry.3mf -o work/geo_thin.3mf
python3 scripts/repair_3mf.py work/geo_thin.3mf -o work/geo_thin_ok.3mf
python3 scripts/paint_exact.py .../client_textured.glb --geometry work/geo_thin_ok.3mf \
    -o work/d4.3mf --palette "#272725,#C08553,#C1C6A4,#D4A139" \
    --height 120 -k 64 --obj --smooth 8 --exact
python3 scripts/recolor_slots.py work/d4.3mf -o work/d4_art.3mf \
    --palette "#141414,#CE9159,#BEC3A2,#F2AF3F"
python3 scripts/optimize_toolchanges.py ... --min-area 1.5 --keep-area 0 --despeckle 1.0
python3 scripts/clean_regions.py ... --min-area 1.5
python3 scripts/repair_3mf.py ... ; render_3mf.py ; verify_3mf.py
```

## Flat art was tried and rejected — this is a FACE, not a character

EXP-061 (Krishna) showed purpose-drawn flat art beats shaded art as Tripo input.
That does NOT generalise to a human portrait, and both attempts here failed:

- **AI `flatten` pass**: genuinely flat (181 colour buckets vs thousands) but the
  likeness drifted — heavier beard, longer face, different eyes. Not the client.
- **`flatten_art.py` arithmetic quantisation**: likeness exact by construction,
  but the face went blotchy. Hard-quantising a shaded face destroys the tonal
  modelling that makes it read as a face.

A stylised character reads from line and silhouette; a human portrait reads from
tone. Remove the tone and you lose either the person or the face. Both outputs
are kept in `rejected_flat/` as evidence.

So: shaded render to Tripo, colour reduction on the MODEL with `--from-model`.

## Palette — 4, not 5

`--from-model` at n=5 spent a slot on shirt *shadow* (`#585945`, 2.32%), and at
n=6 it added a second one (5.43%). Both are leak generators, not regions. The
bust has four real regions, so it gets four filaments.

| filament | region | area |
|---|---|---|
| `#141414` black | hair, beard, brows, eyes | 29.31% |
| `#BEC3A2` sage  | shirt | 61.15% |
| `#CE9159` skin  | face, neck, ears | 9.21% |
| `#F2AF3F` gold  | neck chain | 0.34% |

**No white slot.** The eye whites are not on the model: 54 vertices out of
725,000 in the face region are truly light, against 0.274% of the art. This is
EXP-029 again — Tripo did not bake the sclera. A white filament would paint
0.06% of the surface, so it is not worth a toolhead. The eyes print dark.

## Decimation

1,405,104 faces, median edge 0.178 mm — 2.24x finer than a 0.4 mm bead. Thinned
to 279,676; area per slot matched the full mesh within 0.07 percentage points.
Clears Bambu's 1M warning.

## Verified

60.21 x 100.16 x 120.00 mm, 279,676 faces, watertight, bodies=1, 4 filaments.
Toolchanges 1,490 -> 1,380, mean 2.15 filaments per layer. NOT yet sliced.
Set `filament_max_volumetric_speed` to 12 (EXP-053).
