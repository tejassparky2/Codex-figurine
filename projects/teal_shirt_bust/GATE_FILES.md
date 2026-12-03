# teal_shirt_bust gate files (JSON is gitignored; copies for another account)

## circles.json
```
{"job": "teal_shirt_bust",
 "palette": {"skin": "#E6BAA8", "black": "#0E0E10", "white": "#FFFFFF", "shirt": "#4B5320", "gold": "#FFCC33"},
 "fixtures": []}
```

## objects.json
```
{"job": "teal_shirt_bust",
 "palette": {"skin": "#E6BAA8", "black": "#0E0E10", "white": "#FFFFFF", "shirt": "#4B5320", "gold": "#FFCC33"},
 "_note": "round 1: no owner circles yet. Eyes and teeth are designed (color/tools/design_bust.py) and protected from autocheck by the npz 'protect' mask.",
 "objects": [], "pairs": [], "boundaries": []}
```

## declared.json
```
{"_doc": "teal_shirt_bust, model mm (printable frame: centred XY, z 0-120, front -Y). Designed regions measured on the mesh (color/final/teal_shirt_bust.npz); autocheck strands inside them are not leaks. Measured 2026-12-04 by outer-surface label profiles in 0.5 mm bins (0.2 mm for the goatee).",
 "designed": [
  {"id": "jaw band R (in front of the ear)", "at": [14.8, 0.7, 86.8], "radius": 4.0, "kinds": ["strand"],
   "_why": "black band 3.5 mm wide on a surface facing +x (normal x 0.93); the front view sees it edge-on. Art: thin beard sides (owner 'Just reduce the side of beard')"},
  {"id": "jaw band L (in front of the ear)", "at": [-14.2, -0.1, 89.6], "radius": 4.0, "kinds": ["strand"],
   "_why": "black band 4.5 mm wide, normal x -0.94; edge-on from the front"},
  {"id": "beard back edge R", "at": [14.3, 3.5, 82.0], "radius": 2.5, "kinds": ["strand"],
   "_why": "black 4 mm wide (y 0.5-4.5) on a surface facing +x (0.86); seen edge-on from the back"},
  {"id": "beard back edge L", "at": [-13.5, 3.7, 82.0], "radius": 2.5, "kinds": ["strand"],
   "_why": "mirror of the right side, same sculpted beard band"},
  {"id": "goatee right bar", "at": [8.1, -8.7, 80.2], "radius": 1.0, "kinds": ["strand"],
   "_why": "1.2 mm wide on the front surface at z 80.2 (three nozzle widths); in the approved art"},
  {"id": "watch strap end at the base", "at": [6.6, -27.9, 0.3], "radius": 1.5, "kinds": ["strand"],
   "_why": "the black strap is 3+ mm wide where it meets the flat base; the flagged sliver is the strap's bottom rim"}
 ]}
```

## JOB.yaml
```
# JOB.yaml - one spec per job (docs/WORKFLOW_V2.md S0).  No customer names here: job ids only.
job: teal_shirt_bust
product: bust          # figure | couple | figure_group | bust | idol | cake_topper | base | keychain | clock
style: semi_real              # pixar | semi_real | statue  (ask the owner when the job does not say)
height_mm: 120.0
approved: approved/         # the approved render file; the only input to 3D
printer: {heads: 4, nozzle: 0.4, layer: 0.2, tilt_deg: -34.5, allow_upright: true}
palette:                    # colour name -> spool on the shelf (pipeline/rules.py SHELF); hexes are filled in
  skin: Apricot
  black: Black
  white: Pure White
  shirt: Army Green           # owner 2026-12-03: 'Model 2 shirt army green' (art is teal)
  gold: Yellow                # watch case, bracelet, ring, ear stud
people:
  - id: person1
    objects:                # every object the customer would name, with its colour
      skin: skin
      hair: black
      brows: black
      eyes: {style: semi_real}
      beard: black            # stubble in the art -> one solid beard + moustache shape (RULES 3.3)
      mouth: {teeth: true}
      garments:
        - {name: shirt, colour: shirt}   # buttons shirt-coloured (plain clothes, RULES 3.2)
      accessories:
        - {name: watch, colour: gold}    # dial navy in the art -> black
        - {name: bracelet, colour: gold}
        - {name: ring, colour: gold}
base: {text: [], heart: false, flat_top: false}   # kit.py base; more keys: pipeline/basekit.py DEFAULTS
soles: {max_cut_mm: 1.5}     # kit.py soles: plane cut when under 80 % of the footprint touches (RULES 5.7)
parts: {island_share: 0.05}  # kit.py split: one part per entry of `people`, in that order
measured: {}                # filled by tools: eyes: {person1: {left_opening_mm: 0.0, right_opening_mm: 0.0}}
files: {circles: circles.json, objects: objects.json, contacts: contacts.json, corrections: corrections.json}
decisions:
  - "2026-12-03 owner: 'Model 2 shirt army green' -> the free-retry GLB, shirt Army Green"
  - "2026-12-03 owner sent the render: 'make a 3d model for this it need to be delivered witin 8th'"
due: 2026-12-08               # dated owner rulings for this job
```
