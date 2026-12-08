"""r1e E5: her blouse hems (BRIEF fault 5): the red|green lower hem (back/side) and both red|skin sleeve hems.
No crisp sculpted crease along them (renders/ grey): designed smooth line = csmooth (couple r7 smooth_line via r1c
c4_spot) sigma SIG in balls along the lines, after a speck pass (red / green / skin pieces < SPECK mm2 -> neighbour) and
an 'open' of red strands narrower than 2 x OPEN mm (the spike on her right arm).
Lines: red|green with z in [Z0G, Z1G] (working frame) and red|skin with z in [Z0S, Z1S] (the neckline above stays).
usage: e5_blouse.py in.npz out.npz"""
import sys, os, json, time
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "color_r1c")); sys.path.insert(0, H)
import c4_spot as C4  # noqa
import r6  # noqa
import r1e  # noqa
_ca = C4.csmooth.cut_artefacts


def _ca_safe(V, F, L, *a, **k):   # r7 cut_artefacts indexes an empty array when a small piece has no foreign border
    try:
        return _ca(V, F, L, *a, **k)
    except IndexError:
        return L, 0


C4.csmooth.cut_artefacts = _ca_safe
Z0G, Z1G = float(os.environ.get("Z0G", 125)), float(os.environ.get("Z1G", 160))
Z0S, Z1S = float(os.environ.get("Z0S", 126)), float(os.environ.get("Z1S", 149))
SIG = float(os.environ.get("SIG", 1.0)); RB = float(os.environ.get("RB", 6.0)); STEP = float(os.environ.get("STEP", 5.0))
MAXDEV = float(os.environ.get("MAXDEV", 1.0))
TANZ = float(os.environ.get("TANZ", 0.6))
SPECK = float(os.environ.get("SPECK", 0.5)); OPEN = float(os.environ.get("OPEN", 0.2))
t0 = time.time()
z = np.load(sys.argv[1])
d = {"v": z["v"].astype(np.float64), "f": z["f"].astype(np.int64), "l": z["l"].astype(np.int16),
     "cap": z["cap"].astype(bool), "src": z["src"], "protect": np.zeros(len(z["f"]), bool)}
V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
Vw = V @ r1e.r1d.rot(r1e.r1d.TURN["bride"]).T + [0, 0, 1.0]
Cw = Vw[F].mean(1); Cp = V[F].mean(1)
fa, fb = r6.adjacency(F)
zz = (Cw[fa, 2] + Cw[fb, 2]) / 2


def pair(a, b):
    return ((L[fa] == a) & (L[fb] == b)) | ((L[fa] == b) & (L[fb] == a))


spots = []
for nm, a, b, z0, z1 in (("hem", 5, 4, Z0G, Z1G), ("sleeve", 5, 0, Z0S, Z1S)):
    bd = pair(a, b) & (zz > z0) & (zz < z1)
    P = (Cp[fa[bd]] + Cp[fb[bd]]) / 2
    pts = [P[0]]; dist = np.linalg.norm(P - P[0], axis=1)
    while dist.max() > STEP:
        i = int(np.argmax(dist)); pts.append(P[i]); dist = np.minimum(dist, np.linalg.norm(P - P[i], axis=1))
    Pw = (Cw[fa[bd]] + Cw[fb[bd]]) / 2
    for k, p in enumerate(pts):
        if b == 0:    # sleeve: only where the red|skin line runs round the arm (tangent mostly horizontal); the
            near = Pw[np.linalg.norm(P - p, axis=1) < 2.0]     # body|arm contact line (vertical) stays as it was
            ax = np.linalg.svd(near - near.mean(0), full_matrices=False)[2][0] if len(near) > 5 else np.array([0, 0, 1.0])
            if abs(ax[2]) > TANZ:
                continue
        spots.append({"id": f"{nm}_{k}", "p": [float(x) for x in p], "r": RB,
                      "ops": [{"op": "speck", "labels": [0, 4, 5], "max_mm2": SPECK},
                              {"op": "open", "a": 5, "w": OPEN}] + ([{"op": "open", "a": 0, "w": 0.3}] if b == 0 else []) + [
                              {"op": "csmooth", "a": a, "b": b, "sigma": SIG, "band": 0.6, "min_len": 1.0, "max_dev": MAXDEV},
                              {"op": "speck", "labels": [0, 4, 5], "max_mm2": SPECK}]})
for k, pw in enumerate(json.loads(os.environ.get("EXTRA", "[]"))):   # explicit spots (working frame): narrow skin fingers
    spots.append({"id": f"extra_{k}", "p": [float(x) for x in r1e.r1d.to_part(np.array(pw[:3]), "bride")], "r": pw[3],
                  "ops": [{"op": "open", "a": 0, "w": pw[4]}, {"op": "speck", "labels": [0, 4, 5], "max_mm2": SPECK}]})
print("spots", [s_["id"] for s_ in spots])
A0 = r6.normals(V, F)[1]; L0 = L.copy(); n0 = len(F)
d, rep = C4.run(d, spots, log=lambda *a: None)
A1 = r6.normals(d["v"], d["f"])[1]
info = {"spots": len(spots), "faces": [n0, len(d["f"])],
        "mm2_before": {k: round(float(A0[L0 == k].sum()), 2) for k in (0, 4, 5)},
        "mm2_after": {k: round(float(A1[d["l"] == k].sum()), 2) for k in (0, 4, 5)},
        "skipped": [k for k, v in rep.items() if any(isinstance(x, dict) and x.get("skipped") for x in v.values())],
        "seconds": round(time.time() - t0, 1)}
print(json.dumps(info))
np.savez(sys.argv[2], v=d["v"], f=d["f"].astype(np.int32), l=d["l"].astype(np.int16), cap=d["cap"], src=d["src"])
json.dump({"info": info, "spots": rep}, open(sys.argv[2] + ".json", "w"), indent=1, default=str)
