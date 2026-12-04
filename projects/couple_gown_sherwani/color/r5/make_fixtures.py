"""owner circles -> circles.json fixtures (part frame, 130 mm, as the gate loads the exported 3MF).
Each spec: [id, part, x, z (whole 150 mm frame, front view), radius_mm (part frame), expect, note]; 'at' = the front-most
surface point of that part at (x, z).  usage: make_fixtures.py parts_dir round circles.json"""
import json, sys, numpy as np
from pathlib import Path
S = 130 / 150; DZ = -0.8667
SPECS = [
 ["r5.G1 brow inner end", "groom", 23.9, 125.0, 0.35, "colour:black", "sculpted brow ridge left skin past the black brow end"],
 ["r5.G2 cheek crease line", "groom", 17.5, 114.0, 0.6, "not:black", "dotted black line along the face/ear crease"],
 ["r5.G3 temple hairline", "groom", 45.5, 121.0, 1.3, "clean_boundary:skin,black", "spiky hair edge and black dots at the temple"],
 ["r5.G4 ear/hair border", "groom", 46.2, 115.5, 1.3, "clean_boundary:skin,black", "black specks on the ear, skin dots in the hair"],
 ["r5.G5 jaw skin dot", "groom", 43.6, 111.0, 0.5, "not:skin", "skin dot inside the beard below the ear"],
 ["r5.G6 collar", "groom", 36.5, 101.0, 1.0, "not:black", "beard black painted onto the collar"],
 ["r5.G6 neck", "groom", 43.0, 104.9, 0.4, "not:skin", "skin neck between beard and collar (art: beard down to the collar)"],
 ["r5.G7 cuff edge", "groom", 19.3, 73.3, 0.4, "not:skin", "ragged skin/purple edge at the cuff (wrist inside the cuff is now lining)"],
 ["r5.G9 fingers", "groom", 38.0, 49.5, 0.8, "not:purple", "lower halves of the right-hand fingers were purple"],
 ["r5.B5 left bangles", "groom", 7.0, 74.2, 0.4, "colour:gold", "bride's LEFT bangles (in the groom part: clasped hands) were skin; art gold"],
 ["r5.B1 earring top", "bride", -27.6, 103.4, 0.5, "not:gold", "flat gold smear on the earlobe around the stud"],
 ["r5.B2 temple skin tongue", "bride", 4.8, 109.0, 0.4, "not:skin", "jagged skin tongue and dots in the hair at her left temple"],
 ["r5.B1 eye-corner streak", "bride", -17.4, 112.2, 0.25, "not:skin", "0.3 x 3 mm skin streak in the hair above her right eye (inside the eye protect window: autocheck never saw it)"],
 ["r5.B3 necklace pendant", "bride", -8.85, 86.3, 0.22, "colour:gold", "necklace partly skin; art gold"],
 ["r5.B4 bodice side", "bride", -16.8, 76.0, 0.5, "colour:gold", "bodice side wall beside the right arm was skin"],
 ["r5.B6 right bangles", "bride", -15.5, 57.0, 0.4, "colour:gold", "lower right bangles were skin; art gold"],
]
pdir, rnd, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
C = json.load(open(out)); fx = [f for f in C["fixtures"] if not f["id"].startswith("r5.")]
cache = {}
for fid, part, x, zz, r, exp, note in SPECS:
    if part not in cache:
        z = np.load(pdir / (part + ".npz")); cache[part] = z["v"][z["f"]].mean(1)
    c = cache[part]; xp, zp = x * S, zz * S + DZ
    col = np.flatnonzero((np.abs(c[:, 0] - xp) < 0.12) & (np.abs(c[:, 2] - zp) < 0.12))
    at = c[col[np.argmin(c[col, 1])]]
    kind, _, rest = exp.partition(":")
    e = {"kind": "colour", "colour": rest, "min_share": 0.95} if kind == "colour" else \
        {"kind": "not", "colour": rest, "max_mm2": 0.05} if kind == "not" else \
        {"kind": "clean_boundary", "colours": rest.split(","), "max_islands": 0}
    fx.append({"id": fid, "round": rnd, "note": note, "part": part, "at": [round(float(a), 3) for a in at], "radius": r,
               "view_dir": [0, 1, 0], "expect": e})
C["fixtures"] = fx; out.write_text(json.dumps(C, indent=1)); print(len(fx), "fixtures written")
