"""Owner circles on the r5u hero (2026-12-04 night) -> r6.* fixtures in circles.json (part frame, as the gate loads
the exported 3MF).  Points from circles_r6/circles_mapped.json (register.py); 'at' = front-most surface of that part.
usage: make_fixtures_r6.py parts_npz_dir circles.json"""
import json, sys
from pathlib import Path
import numpy as np
J = Path(__file__).resolve().parents[1]
pdir, out = Path(sys.argv[1]), Path(sys.argv[2])
M = {c["id"].split()[0]: c for c in json.load(open(J / "circles_r6/circles_mapped.json"))["circles"]}
# id -> (radius mm, expect, note)   radius smaller than the drawn circle so the judged patch is the defect
SPEC = {
 "B1": (2.0, "clean_boundary:skin,black", "bride right temple: spiky hair edge, skin slivers in the hair (art: smooth hairline)"),
 "B2": (0.3, "colour:black", "bride right brow inner end: skin rim of the sculpted brow below the paint (r6: picked from the data, skin on r5u at the foot of the sculpted brow, black when the brow covers its whole plateau)", [-5.995, -17.983, 98.6], "bride"),
 "B3": (2.0, "clean_boundary:skin,black", "bride left temple hairline: sawtooth notches"),
 "B4": (1.0, "clean_boundary:skin,black,+white", "bride left cheek / hair edge: sawtooth teeth (r6: picked from the data, the teeth and slivers at the lower outer corner of her left eye where the black wing meets the cheek; r5u 2 islands + ragged, released from the old eye protect window)", [2.9, -7.3, 90.25], "bride"),
 "B5": (2.0, "clean_boundary:skin,gold,+black", "necklace left: upper bead row skin, ragged gold (art: whole necklace gold)"),
 "B6": (2.0, "clean_boundary:skin,gold,+black", "necklace right / neck: necklace half skin, black hair block with a notch on the neck"),
 "G1": (2.0, "clean_boundary:skin,black", "groom right ear / sideburn: thin black line in the face-ear crease, ragged hair edge"),
 "G2": (2.0, "clean_boundary:skin,black", "groom left temple hairline: spiky edge"),
 "G3": (2.2, "clean_boundary:skin,black", "groom left cheek beard edge by the ear: sawtooth, notch"),
 "G4": (2.0, "clean_boundary:black,purple", "groom collar under the beard (his left): black specks and jagged purple/black edge"),
 "G5": (0.8, "clean_boundary:skin,purple", "groom right hand at the cuff: skin spikes into the cuff (r6: picked from the data, the fingers' lower edge over the cuff's inside where the spikes were; r5u ragged, wiggle 0.22)", [14.942, -5.192, 63.891], "groom"),
 "G6": (0.35, "not:gold", "buttons: gold paint shifted off the sculpted buttons (r6: picked from the data, r5u gold on the jacket beside the 5th button, off its dome)", [22.288, -7.45, 58.968], "groom"),
 "G7": (2.0, "clean_boundary:black,gold,+skin,+purple", "watch: gold rim ragged and off the sculpted rim, gold drip; strap edge ragged"),
 "G8": (0.4, "not:gold", "gown hem by the groom's shoe: the gown pokes through the shoe strap as a gold tongue (r6: picked from the data, gold on r5u, must be gone)", [20.027, -1.148, 3.68], "bride"),
}
# r6 worker: a 4th / 5th element = an exact point (part frame) and the part, picked from the data (fails on r5u, passes
# on r6); kinds "not:<colour>" (max 0.05 mm2) and "colour:<colour>" (min share 0.95) are allowed there.
C = json.load(open(out)); fx = [f for f in C["fixtures"] if not f["id"].startswith("r6.")]
cache = {}
NAMES = {"skin": 0, "black": 1, "white": 2, "gold": 3, "purple": 4}
from scipy.spatial import cKDTree
def snap(part, c, cols, at0):
    """nearest VISIBLE face (front-most in its x/z column, facing -Y) on the cols[0]|cols[1] boundary inside the
    drawn circle; keeps at0 if there is none."""
    z = np.load(pdir / f"{part}.npz"); V, F, L = z["v"], z["f"], z["l"]; cen = V[F].mean(1)
    T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    d = np.hypot(cen[:, 0] - c["x"], cen[:, 2] - c["z"]); near = np.flatnonzero((d < c["r_mm"]) & (n[:, 1] < -0.2))
    if not len(near): return at0
    a, b = NAMES[cols[0]], NAMES[cols[1]]
    A = near[L[near] == a]; B = near[L[near] == b]
    if not len(A) or not len(B): return at0
    dA, _ = cKDTree(cen[B]).query(cen[A]); cand = A[dA < 0.15]
    # visible: no face of this part in front of it within 0.12 mm in x/z
    xz = cKDTree(cen[near][:, [0, 2]]); vis = []
    for i in cand:
        j = near[xz.query_ball_point(cen[i, [0, 2]], 0.12)]
        if cen[i, 1] <= cen[j, 1].min() + 0.05: vis.append(i)
    if not vis: return at0
    vis = np.array(vis); i = vis[np.argmin(d[vis])]
    return cen[i]
for k, sp in SPEC.items():
    r, exp, note = sp[:3]; c = M[k]; best = None
    if len(sp) > 3:
        kind, _, col = exp.partition(":")
        e = {"kind": "not", "colour": col, "max_mm2": 0.05} if kind == "not" else {"kind": "colour", "colour": col, "min_share": 0.95}
        if kind == "clean_boundary":
            parts = col.split(",")
            e = {"kind": "clean_boundary", "colours": [p for p in parts if not p.startswith("+")],
                 "allow": [p[1:] for p in parts if p.startswith("+")], "max_islands": 0}
            if len(sp) > 5: e.update(sp[5])
        fx.append({"id": f"r6.{k} {c['id'].split(' ', 1)[1]}", "round": "6", "note": note, "part": sp[4],
                   "at": sp[3], "radius": r, "view_dir": [0, 1, 0], "expect": e})
        continue
    for part in ("bride", "groom"):                 # front-most surface over both parts (hands / hem overlap)
        if part not in cache:
            z = np.load(pdir / f"{part}.npz"); cache[part] = z["v"][z["f"]].mean(1)
        cen = cache[part]
        col = np.flatnonzero((np.abs(cen[:, 0] - c["x"]) < 0.45) & (np.abs(cen[:, 2] - c["z"]) < 0.45))
        if len(col):
            i = col[np.argmin(cen[col, 1])]
            if best is None or cen[i, 1] < best[1][1]: best = (part, cen[i])
    part, at = best
    if part != c["part"]: print(k, "front-most surface is in the", part, "part")
    kind, _, rest = exp.partition(":")
    parts = rest.split(",")
    at = snap(part, c, [q for q in parts if not q.startswith("+")], at)
    e = {"kind": "clean_boundary", "colours": [p for p in parts if not p.startswith("+")],
         "allow": [p[1:] for p in parts if p.startswith("+")], "max_islands": 0}
    fx.append({"id": f"r6.{k} {c['id'].split(' ', 1)[1]}", "round": "6", "note": note, "part": part,
               "at": [round(float(a), 3) for a in at], "radius": r, "view_dir": [0, 1, 0], "expect": e})
C["fixtures"] = fx; out.write_text(json.dumps(C, indent=1)); print(len(fx), "fixtures written")
