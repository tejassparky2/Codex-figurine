# krishna — the recipe that worked

Six filaments, one hand-touch. Repeat this for the next figure.

## 1. Draw the art FLAT, do not photograph or posterise

The client drew a flat five-colour Krishna themselves: clean vector regions,
black outlines, a stated legend. That beat every shaded-input attempt.

The rule is NOT "always give Tripo shaded art" (EXP-058 said that and it was too
broad) and NOT "flatten whatever you have" (EXP-057, that produced clipart).
It is: the figure must still read as three-dimensional. A purpose-drawn flat
illustration carries the form in its line work and silhouette and discards only
tone, so Tripo reconstructs fine and bakes an already-quantised texture —
**453 colour buckets against thousands for a shaded render.**

## 2. Generate geometry AND texture in one Tripo run

Both halves from the same task means there is no transfer and no alignment
error. `paint_exact.py` rasterises the texture onto the mesh it belongs to:
9,951,970 texels, 99.72% of faces hit directly. Everything in EXP-059/060 —
coin-flip boundaries, the feature floor, ICP — simply does not arise.

Do NOT colour a mesh from a different source if you can avoid it. Transferring
onto the client's own production mesh needed ICP and still lost small features.

## 3. Paint, clean, repair

```
python3 scripts/paint_exact.py  <textured.glb> --geometry <geometry.3mf> \
    -o v5.3mf --palette "#579DF3,#141414,#E6C120,#1D8134,#6B4A2F,#F2F0EA" \
    --height 100 -k 64 --obj --smooth 8 --exact

python3 scripts/optimize_toolchanges.py v5.3mf -o v5_opt.3mf \
    --min-area 1.5 --keep-area 0 --despeckle 1.0

python3 scripts/clean_regions.py v5_opt.3mf -o v6.3mf --min-area 1.5
python3 scripts/repair_3mf.py v6.3mf -o v6_final.3mf
python3 scripts/render_3mf.py ... ; python3 scripts/verify_3mf.py ...
```

`--keep-area 0` matters: the default 0.6 *rescues* exactly the fragments that
need killing. `clean_regions.py` then takes the rest — `optimize_toolchanges
--despeckle` only removes islands surrounded by ONE colour, so fringe in a
three-way corner survives it. That fringe is what makes an eye look dirty:
white went from **115 pieces to 10**, losing 7.9 mm² of 456.7, both eyes intact.

## 4. Spend the sixth slot on white

At five, the eyes print solid black — the art's white sclera, tilak and butter
have nowhere to go. White costs 1.69% of the surface and 302 toolchanges and is
the difference between a face that reads and one that does not.

| filament | region | area |
|---|---|---|
| `#141414` black | hair, brows, eyes, outlines | 36.0% |
| `#6B4A2F` brown | pot, base | 27.7% |
| `#579DF3` blue | skin | 16.6% |
| `#E6C120` yellow | dhoti, jewellery, crown | 11.1% |
| `#1D8134` green | feather, sash | 7.0% |
| `#F2F0EA` white | sclera, tilak, butter | 1.7% |

## 5. Six filaments on four toolheads

- **Snapmaker U1**: just print. Its firmware already ran six (`T0,T1,T4,T5,T6,T7`)
  with no pause and `manual_filament_change = 0`.
- **Bambu A1 (4 AMS slots)**: black does not exist below 34 mm and only 0.7% of
  the brown sits above it. `confine_slot_z.py --confine "#6B4A2F=0:34.2"` gives
  brown 0–33.1 mm and black 34.3–100 mm, a 1.2 mm gap: share one toolhead,
  pause at layer 169, swap brown → black.

## What still needs a brush

The **tilak** is drawn as sub-millimetre strokes with a black outline. A 1 mm
stroke is 2.5 beads at a 0.4 mm nozzle and the mesh triangles across it are
coarser than the stroke, so it resolves as a dotted line. Three targeted rescue
attempts grabbed hair faces instead. One brush stroke settles it.

Same for the **green feather** if it is merged away on a 4-head setup.

## Verified

67.45 × 63.64 × 100.00 mm, 847,176 faces, watertight, bodies=1, 6 filaments.
Under Bambu's 1M triangle warning, so no decimation.
Set `filament_max_volumetric_speed` to 12 — the default 1.6 costs 4x the print
time (EXP-053).
