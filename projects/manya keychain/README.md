# manya keychain — 4 filaments, one piece

Flat-backed relief name keychain, built **directly from the reference art**, not
from image-to-3D. 70.00 x 48.42 x 11.90 mm, one body, watertight.

| filament | region | area |
|---|---|---|
| `#1A1A1A` black | plate, outline, hair, bow, dress, pupils | 74.62% |
| `#D42026` red | MANYA lettering, lips | 13.06% |
| `#E79D6B` skin | face, arms, hands | 9.12% |
| `#F2E7DE` cream | handbag, eye whites | 3.20% |

Four colours, four toolheads, **no M600**.

## Why Tripo was abandoned on this job

Tripo was run once on the figure crop (`approved/manya.png`) and the result is
unusable: a lump with no readable pose and a leftover slab of plaque on its
back. See `work/m3_views.png`. The cause is in the art — the baby's body is
**cut off behind the lettering**, so there is no lower half to reconstruct and
Tripo invented one.

**Do not re-run Tripo on a cropped figure that the artwork truncates.** The
~35 credits are spent; `models/manya_tasks.json` is kept so the task ids are
not orphaned.

The reference is a flat moulded rubber keychain, so the right build is a
relief: silhouette, lettering and figure all come straight from the art and the
printed part matches it exactly rather than approximately. Lettering stays
crisp, which matters most here — on a name keychain the letters are the
product.

## Heights

Distance transform inside each region, mapped through a circular-cap profile
(0 at the region's own edge, full height `radius` mm inward). That gives the
rounded moulded look instead of flat plateaus, and narrow features correctly
stay lower than broad ones.

```
plate      3.0 mm            letters  +1.8 over 0.9 mm
figure    +7.6 over 6.0 mm   hair/bow +1.3 over 2.2 mm   bag +0.6
```

The outer rim is therefore 3.0 mm of plate all round, with the art rising
inboard of it — the same section as the moulded original.

## Three defects found and fixed during the build

1. **Skin classified as red.** Letter red and skin both satisfy `r-g > 55`.
   They separate on the green channel: letter red is `g~26`, skin is `g~153`.
2. **The keyring hole was filled.** A blanket `binary_fill_holes` capped it and
   the keychain could not be threaded. Background is now found by *connectivity*
   to the image border, and enclosed white regions over 300 px stay open.
   Hole is **3.1 mm** — fine for a standard split ring.
3. **The handbag was punched through.** The bag is near-white (245,240,236)
   against 253 paper, so a plain "not white" test cut a 7 mm hole in it. Same
   connectivity fix.

Plus 3 corner-only cell contacts from decimation, which are non-manifold edges;
`depinch()` opens them out. Verify went `non_manifold=3` -> **watertight**.

## Printing

Flat on the plate, back down. A relief is a single-valued height field, so there
are **no overhangs and no supports anywhere** — the only vertical faces are the
outer rim and the keyring bore.

## Commands

```
python "projects/manya keychain/relief/segment.py"
python "projects/manya keychain/relief/build_relief.py"
python "projects/manya keychain/relief/mesh_relief.py"
python scripts/verify_3mf.py  "projects/manya keychain/models/manya_keychain_4col.3mf"
python scripts/render_3mf.py  "projects/manya keychain/models/manya_keychain_4col.3mf" -o .../manya_keychain_views.png
python "projects/manya keychain/relief/topdown.py" <3mf> <png> 14
```

## Verified

`verify_3mf.py` **1/1 passed** — 253,286 vertices, 506,580 faces, bodies=1,
watertight, 0 open edges, 0 non-manifold, 4 filaments.
`render_3mf.py` run; it orbits horizontally so on a flat part it shows only
edge-on profiles (and mirrored art from the far side — not a fault). The face-on
check is `relief/topdown.py`, in `models/manya_keychain_top.png`.

**Not opened in a slicer.**
