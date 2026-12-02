# blessing rayaru — 6 or 7 filaments

Client supplied the flat art AND ran Tripo themselves, so this job started at
the paint stage. Textured GLB and geometry 3MF came from the same Tripo task,
so there is no transfer and no alignment error (EXP-058/061).

## Commands

```
python3 scripts/palette_from_input.py "input/blessing rayaru.png" \
    --glb "models/blessing rayaru_textured.glb" -n 8 --from-model
#   -> 7 real regions; the 8th held 0.30% and was dropped

python3 scripts/paint_exact.py "models/blessing rayaru_textured.glb" \
    --geometry "models/blessing rayaru_geometry.3mf" -o work/r6b.3mf \
    --palette "#7A4C2A,#9D0A15,#F13C06,#EF963A,#F5B70C,#F9F3E8" \
    --height 120 -k 64 --obj --smooth 8 --exact

python3 scripts/recolor_slots.py work/r6b.3mf -o work/r6b_art.3mf \
    --palette "#5C3A1E,#800C16,#E63E05,#FFB054,#F9C302,#FFFFFF"
python3 scripts/optimize_toolchanges.py ... --min-area 1.5 --keep-area 0 --despeckle 1.0
python3 scripts/clean_regions.py ... --min-area 2.0
python3 scripts/repair_3mf.py ... ; render_3mf.py ; verify_3mf.py
```

## Palette

Seven regions have real surface. Skin and gold DO separate on this art, unlike
the pushpa statue (EXP-049/051) — the trim is a saturated yellow well clear of
the skin tone.

| filament | region | 7-col area | 6-col area |
|---|---|---|---|
| `#E63E05` orange | robe | 40.32% | 40.32% |
| `#7A4F2C` / `#5C3A1E` brown | base, carving (+ mala/book/eyes at 6) | 26.64% | 32.99% |
| `#FFB054` skin | face, hands, feet | 15.44% | 15.36% |
| `#800C16` maroon | cushion | 6.66% | 6.61% |
| `#1E0C03` near-black | mala, book, eyes | 6.18% | — merged |
| `#FFFFFF` white | beard, tilak, brows | 2.71% | 2.71% |
| `#F9C302` gold | robe trim | 2.05% | 2.01% |

## Which to print

**6 is the better choice.** Visually indistinguishable from 7 — the mala and
eyes become warm dark brown rather than near-black, which matches the source art
anyway. And it is cheaper: toolchanges 3,433 against 3,860.

A first attempt at 6 merged the MAROON into the orange instead, and the cushion
disappeared into the robe. Merging the near-black into the brown is the right
cut on this figure; merging by "smallest slot" would have been wrong.

## Not decimated

777,444 faces, under Bambu's 1M warning, so it ships as generated. Per EXP-066,
decimating to the nozzle costs colour-boundary sharpness and buys nothing here.

## Verified

105.62 x 86.56 x 120.00 mm, 777,444 faces, watertight, bodies=1.
NOT yet sliced. Set `filament_max_volumetric_speed` to 12, not 25 (EXP-067).
