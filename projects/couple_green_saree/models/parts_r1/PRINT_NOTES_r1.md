# couple_green_saree r1 parts: print plan (owner 2026-12-08, option A)

These are candidate parts, NOT the READY files. Make the READY files with `tilt_project.py` only after the owner OKs
the renders.

All layers are 0.16 mm. Turn = rotation about Z before the X tilt, in the `tilt_project.py --turn` convention.
- The owner's turn is already baked into both 3MFs, so their placement.json says turn 0.
- At READY time, use `--turn 0` with the tilt below.

| Part | Faces | Size (mm, as turned) | Turn / tilt | Stops | Heads (T1-T4) |
|---|---|---|---|---|---|
| groom | 1.09 M | 58.8 x 70.8 x 199.0 | -75 / -45 | 1 | Yellow, Grass Green -> Black, Apricot, Pure White |
| bride | 1.11 M | 56.7 x 44.4 x 189.6 | -30 / -25 | 2 | Yellow -> Red, Red -> Pure White, Grass Green -> Black, Apricot |

Both parts are over 1 M faces, so the slicer may offer to simplify. Do not accept: keep the full mesh.

## Groom (tilt -45, 1 stop)
- **Stop at about 128.8 mm** (any height from 126.32 to 131.37): T2 Grass Green -> Black.
  - Last green is at 126.02 mm; the first black is at 131.67 mm.
- Plate height 157.6 mm.

## Bride (tilt -25, 2 stops; the exporter lists 3 pauses)
`fig.py export` puts each swap at the middle of its own window, so its print-notes and the sliced test G-code show
**3** M600 (147.89 / 155.14 / 165.38). The first two swaps can share one stop:

- **Stop 1 at about 148.6 mm** (any height from 148.12 to 149.14), both swaps at once:
  - T3 Grass Green -> Black (last green 146.35, first black 149.44);
  - T2 Red -> Pure White (last red 147.82, first white 162.47).
- **Stop 2 at about 165.4 mm** (any height from 164.18 to 166.57): T1 Yellow -> Red.
  - Last gold is at 163.88 (nath and earrings); the first red is at 166.87 (bindi, sindoor).
- At READY time pass, for example: `--pause 148.6:T3 148.6:T2 165.4:T1`.
- Run `scripts/check_ready.py READY.3mf --expect ...` before sending.
- Plate height 175.2 mm.

## Other print notes
- Hand-painting: 0 mm2.
- Soles: after the 1.0 mm cut the groom touches 75.5 % of his footprint and the bride 60.5 % (her saree hem). Both
  are under 80 %. Owner's call:
  - a deeper cut (whole couple: 1.5 mm gives 67 %, 2.0 mm 71 %, 2.5 mm 73 %);
  - or a flat-top base with sanding.
- Glue joint: 1087.6 mm2, identical on both parts.
  - His right hand on her arm: the joint is under his palm.
  - His left wrist: behind her far shoulder.
  - Body contact: the crevice between them.
- READY time:
  - Paint the support enforcer on the base (the tilt_project default).
  - His glasses: check for trapped lens supports (grandma v3 lesson).
  - Her nath: see the fragile gate in color_r1 REPORT.
