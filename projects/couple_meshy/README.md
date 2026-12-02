# Wedding couple, 150 mm, six filaments — Meshy multi-view build

`couple_meshy_150mm.3mf` (+ `.obj`/`.mtl`)

| | |
|---|---|
| Size | 71.75 x 55.75 x 150.00 mm |
| Mesh | 907,091 vertices, 1,814,570 faces |
| Topology | **0 open edges**, 12 non-manifold, 1 body |
| `verify_3mf.py` | passed |
| `render_3mf.py` | `views.png` |

| filament | hex | area |
|---|---|---|
| maroon | `#931D1B` | 23.23% |
| blue | `#123C9C` | 15.28% |
| gold | `#D8A13B` | 28.61% |
| cream | `#F0DCBC` | 22.88% |
| skin | `#E9AC70` | 5.03% |
| dark | `#211913` | 4.97% |

**Buy maroon and cream, not red and white.** Those two hexes come from the
client's own art, measured by area-weighted clustering over six reference views
(`projects/tripo_body_join/reference/ref_palette.py`): the reference cream is
`#F0DCBC` against pure white at dE 21.6, and the reference maroon `#931D1B`
against bright red at dE 22.4. The other four were already within dE 13.

## Why this build and not a graft

Every earlier attempt grafted a head-only bust onto a body, and each failed in a
different place: a 2 mm shelf at the shoulder, a torn face where the cut field
crossed it, a lump where the body's cap had nothing covering it. The last one
was unfixable in principle -- probed over z 88..120 there is no cut height where
the bust covers the body's cross-section, because the body's section still holds
the dupatta and the bride's braid and the bust reaches neither.

This is one generation, so there is no cut, no cap and no seam.

## Why Meshy and not Tripo

Measured at identical print scale (26 mm head block):

| | triangles | open edges |
|---|---|---|
| Tripo bust (heads only) | 0.080 mm | 0 — but needs a graft |
| Tripo multi-view couple | 0.187 mm | 5 |
| **Meshy multi-view couple** | **0.193 mm** | **0** |

The triangle counts are nearly equal, but Meshy spends them better: its faces
have a defined brow, an eyelid crease, beard strand texture and the bride's bead
chain where Tripo's are a smooth mass. Meshy also welds with zero open edges.

## Known limits

- **Faces are simplified.** At 150 mm for two figures each head is ~20 mm and an
  eye is ~1 mm. Six flat filaments cannot draw that, and with a 0.4 mm nozzle
  the sub-millimetre detail would not print even if the geometry held it.
  For faces that read, print a bust at 120 mm+ -- a separate product.
- **Not opened in a slicer.** No Orca import, no slicing, no print.
- Six filaments on a four-toolhead U1 still needs the layer-use analysis of
  EXP-072 before it can print.
