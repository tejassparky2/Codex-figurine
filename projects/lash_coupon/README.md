# lash_coupon: colour test coupon for the Snapmaker U1 (2026-12-14)

The owner approved it: "Yes make coupon will print after I woke". It measures which painted band widths and dot sizes
survive when printed on a curved, face-like surface in the figurine orientation. The question it settles is the lash
width: the proven rule is 0.40-0.45 mm, and the brainstorm suggested 0.48-0.52 mm.

## Print file
`models/LashCoupon-U1-tilt45-READY.3mf` was built with tilt_project.py from the Family70-Grandpa owner template.
- Orientation: tilted -45 deg about X, face up, as the figurines print. A support enforcer is painted on the base (1,568 faces, 1,806 mm2).
- Layers: 0.16 mm for the whole print. Infill: gyroid 10 %, 3 walls.
- Heads: **T1 Black #0E0E10, T2 Pure White #FFFFFF, T3 not used, T4 Apricot #E6BAA8 (skin)**. No pauses.
- Slice (check_ready PASS): **1 h 45 min, 20.3 g** (black 4.31, white 1.79, skin 14.19), 121 layers, 146 tool changes.
- Size: 73.4 x 24.6 x 10.0 mm flat (verify_3mf). On the plate it measures 73.4 x ~25 x 19.4 mm.
- Over the < 1 h target. Most of the time goes on tree supports under the 45-deg plate and on the prime tower. The first
  version (94 x 36 mm) took 2 h 51 min and used 34 g.

## Layout
Render: `renders/LashCoupon_top.png`. Hold the coupon with the digit strip at the TOP. That edge is the high side in the print.
- **Cylinder body** (radius 12 mm, 8 mm high). It has 5 rows. Rows A to E run along it, and each row sits at one print
  slope. The print slope is the angle of the surface normal from vertical.
  - A = 5 deg, near-flat top skin. Black on skin.
  - B = 25 deg. White band in a black stripe.
  - C = **45 deg, the face slope**. Black on skin.
  - D = 65 deg. White in black.
  - E = 85 deg, nearly a wall. Black on skin.
  - Left block: 6 HORIZONTAL segments, 2.6 mm long. They run parallel to the layers, like a lash.
  - Right block: 6 VERTICAL segments, 2 mm long, crossing the layers.
  - Digits 1-6 = band width **1 = 0.35, 2 = 0.40, 3 = 0.425, 4 = 0.45, 5 = 0.50, 6 = 0.60 mm**, measured on the surface.
  - In rows B and D, the black stripes of neighbouring horizontal widths touch. Each white band still has its own 0.6 mm black margin.
- **Face dome** (21 x 18 mm):
  - Two Pixar eyes in 0.45 mm sockets: white opening, black iris (r 1.3), white catchlight on the upper left.
    - LEFT eye: lash 0.425 mm, catchlight 0.75 mm2.
    - RIGHT eye: lash 0.50 mm, catchlight 0.50 mm2.
    - The lash is painted outward from the upper rim, on the skin.
  - Forehead row (print slopes 9-32 deg) and cheek row (76-84 deg), left to right: black dots 0.5 / 0.75 / 1.0 mm2,
    then white dots 0.5 / 0.75 / 1.0 mm2, each on a black disc 2 mm across.

## How to judge the print
1. Photograph the coupon square-on, straight above, next to a ruler, in daylight. Then photograph the face dome close up.
2. For each row A to E, and for H and V, note each width 1-6 as one of:
   - **continuous**: one unbroken line;
   - **dashed**: broken, with skin gaps;
   - **missing**: not there;
   - **fat**: clearly wider than its neighbours.
   Do the same for every dot: present, shrunk, or missing.
3. For the lash question, look at row C-H (horizontal at 45 deg) and the two eyes. The smallest width that is
   continuous in C-H and in the eye lash is the lash width to use.
4. Compare with the prediction below. A band the prediction calls "survives" that prints missing points to the printer
   or the filament. A band that prints where the prediction says "missing" means the prediction model is too strict.

## G-code prediction (tools/gcode_predict.py, before printing)
- **Method:**
  - Each band centreline is sampled every 0.05 mm and moved into the print frame.
  - At each sample, find the nearest visible extrusion in the G-code: outer or overhang wall, top surface, gap infill.
    The search point is moved half a line width (0.2 mm) inside the surface, horizontally, because that is where wall
    paths run.
  - That path's tool is the colour the band shows. "%" = share of samples showing the band's colour. "gap" = longest
    missing run in mm. "w" = predicted printed width (median of cross-sections).
- **Limits:**
  - This is a model of where the paths are, not of the printer itself.
  - The numbers depend on the inset: with no inset, row C-H 0.35-0.45 came out 0 %; with 0.2 mm in all directions,
    0 %; with the horizontal-only inset used here, 96 % but only 0.22 mm wide.
  - The firm results are the ones that held under all three: the 0.35 mm vertical bands are dropped at every slope, and
    vertical bands below 0.50 mm are lost at 45 deg and steeper.

| Row (print slope) | colour | dir | 0.35 | 0.4 | 0.425 | 0.45 | 0.5 | 0.6 |
|---|---|---|---|---|---|---|---|---|
| A (5 deg) | black on skin | H | 0% gap 2.64 w 0.00 | 100% gap 0.00 w 0.42 | 100% gap 0.00 w 0.46 | 100% gap 0.00 w 0.46 | 100% gap 0.00 w 0.52 | 100% gap 0.00 w 0.62 |
| A (5 deg) | black on skin | V | 0% gap 2.05 w 0.00 | 93% gap 0.15 w 0.42 | 88% gap 0.25 w 0.46 | 88% gap 0.25 w 0.46 | 100% gap 0.00 w 0.54 | 100% gap 0.00 w 0.62 |
| B (25 deg) | white on black | H | 98% gap 0.05 w 0.38 | 98% gap 0.05 w 0.38 | 98% gap 0.05 w 0.38 | 98% gap 0.05 w 0.38 | 92% gap 0.10 w 0.50 | 92% gap 0.10 w 0.50 |
| B (25 deg) | white on black | V | 0% gap 2.05 w 0.00 | 95% gap 0.10 w 0.40 | 95% gap 0.10 w 0.42 | 95% gap 0.10 w 0.46 | 95% gap 0.10 w 0.50 | 95% gap 0.10 w 0.60 |
| C (45 deg) | black on skin | H | 96% gap 0.05 w 0.22 | 96% gap 0.05 w 0.22 | 96% gap 0.05 w 0.22 | 96% gap 0.05 w 0.46 | 96% gap 0.05 w 0.68 | 98% gap 0.05 w 0.68 |
| C (45 deg) | black on skin | V | 0% gap 2.05 w 0.00 | 0% gap 2.05 w 0.00 | 0% gap 2.05 w 0.00 | 0% gap 2.05 w 0.00 | 58% gap 0.65 w 0.26 | 98% gap 0.05 w 0.62 |
| D (65 deg) | white on black | H | 98% gap 0.05 w 0.36 | 100% gap 0.00 w 0.36 | 98% gap 0.05 w 0.36 | 100% gap 0.00 w 0.36 | 96% gap 0.05 w 0.54 | 96% gap 0.05 w 0.54 |
| D (65 deg) | white on black | V | 0% gap 2.05 w 0.00 | 100% gap 0.00 w 0.40 | 100% gap 0.00 w 0.42 | 100% gap 0.00 w 0.46 | 100% gap 0.00 w 0.50 | 100% gap 0.00 w 0.60 |
| E (85 deg) | black on skin | H | 100% gap 0.00 w 0.32 | 98% gap 0.05 w 0.32 | 98% gap 0.05 w 0.32 | 98% gap 0.05 w 0.32 | 96% gap 0.05 w 0.64 | 98% gap 0.05 w 0.64 |
| E (85 deg) | black on skin | V | 0% gap 2.05 w 0.00 | 0% gap 2.05 w 0.00 | 0% gap 2.05 w 0.00 | 0% gap 2.05 w 0.00 | 0% gap 2.05 w 0.00 | 95% gap 0.05 w 0.62 |

| Feature | slope | centre tool | design area mm2 | predicted area mm2 |
|---|---|---|---|---|
| dot-forehead-B0.5 | 32 | black | 0.5 | 0.36 |
| dot-forehead-B0.75 | 19 | black | 0.75 | 0.78 |
| dot-forehead-B1 | 9 | black | 1 | 1.05 |
| dot-forehead-W0.5 | 9 | white | 0.5 | 0.40 |
| dot-forehead-W0.75 | 19 | white | 0.75 | 1.03 |
| dot-forehead-W1 | 32 | white | 1 | 1.20 |
| dot-cheek-B0.5 | 84 | black | 0.5 | 0.22 |
| dot-cheek-B0.75 | 78 | black | 0.75 | 0.46 |
| dot-cheek-B1 | 76 | black | 1 | 0.87 |
| dot-cheek-W0.5 | 76 | white | 0.5 | 0.60 |
| dot-cheek-W0.75 | 78 | white | 0.75 | 0.68 |
| dot-cheek-W1 | 84 | white | 1 | 0.86 |

| Lash | width | survive | longest gap mm | predicted width median / p10 |
|---|---|---|---|---|
| eye-L-lash | 0.425 | 52% | 1.37 | 0.18 / 0.00 |
| eye-R-lash | 0.5 | 60% | 0.79 | 0.40 / 0.00 |

## Files and commands (repo root, e3d venv)
- Build: `tools/build_coupon.py models`. It writes coupon.npz and coupon_layout.json. Paint comes from analytic
  fields with exact level-set cuts. Checks: 0 open edges, 1 body, 299,392 faces, 33 faces < 1e-6 mm2.
- Export: `scripts/export_paint.py models/coupon.npz models/LashCoupon-U1.3mf --palette "#0E0E10,#FFFFFF,#01387B,#E6BAA8" --to-slot 3,0,1 --tilt-x -45 --name LashCoupon --no-gate`.
- READY file: `tilt_project.py models/LashCoupon-U1.3mf <Family70-Grandpa-U1.3mf> models/LashCoupon-U1-tilt45-READY.3mf --tilt-x -45`.
- Checks:
  - `verify_3mf.py`: PASS. Watertight, 1 body, paint codes none / 8 / 1C = slots 1, 2, 4.
  - `render_3mf.py`: renders/LashCoupon_views.png.
  - `tools/render_top.py`: renders/LashCoupon_top.png.
  - `check_ready.py --expect` (no pauses): PASS. Log: work/check_ready.log.
  - Prediction: `tools/gcode_predict.py`, written to work/prediction.json and work/prediction.md.
- The first, larger version of the builder is kept as work/build_coupon_v1_94mm.py: 94 x 36 mm, 2 h 51 min, 34 g.
