"""r1e E4: his stole on the shoulder top and the back + the back collar line (BRIEF fault 4).
Region (working frame): z in [ZLO, ZHI] and (y > YB (the back) or x < XS (his right shoulder)).  In balls along every
gold|white and gold|green line in the region (farthest-point samples every STEP mm, radius RB):
  1 speck: white / gold / green pieces < SPECK mm2 take their main neighbour (ragged fragments, flecks in the band);
  2 csmooth (couple r7 smooth_line via r1c c4_spot) gold|white, gold|green and green|white, sigma SIG: a designed
    smooth line;  3 white pieces < WSPECK mm2 (flecks in the gold band) take their main neighbour.
Protected faces (face design) never change.  usage: e4_stole.py in.npz in_prot.npy out.npz"""
import sys, os, json, time
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "color_r1c")); sys.path.insert(0, H)
import c4_spot as C4  # noqa
import r6  # noqa
import r1e  # noqa
ZLO, ZHI = float(os.environ.get("ZLO", 158)), float(os.environ.get("ZHI", 178))
YB, XS = float(os.environ.get("YB", 3.0)), float(os.environ.get("XS", -21.0))
SIG = float(os.environ.get("SIG", 0.6)); RB = float(os.environ.get("RB", 3.2)); STEP = float(os.environ.get("STEP", 3.5))
SPECK = float(os.environ.get("SPECK", 0.5)); WSPECK = float(os.environ.get("WSPECK", 1.0))
t0 = time.time()
d = C4.load(sys.argv[1], sys.argv[2])
V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
Vw = V @ r1e.r1d.rot(r1e.r1d.TURN["groom"]).T + [0, 0, 1.0]      # working frame for the region test
C = Vw[F].mean(1)
reg = (C[:, 2] > ZLO) & (C[:, 2] < ZHI) & ((C[:, 1] > YB) | (C[:, 0] < XS))
fa, fb = r6.adjacency(F)
bd = reg[fa] & reg[fb] & (((L[fa] == 3) & np.isin(L[fb], [2, 4])) | ((L[fb] == 3) & np.isin(L[fa], [2, 4])))
Cp = V[F].mean(1)
P = (Cp[fa[bd]] + Cp[fb[bd]]) / 2
pts = [P[0]]; dist = np.linalg.norm(P - P[0], axis=1)
while dist.max() > STEP:
    i = int(np.argmax(dist)); pts.append(P[i]); dist = np.minimum(dist, np.linalg.norm(P - P[i], axis=1))
spots = [{"id": f"stole_{k}", "p": [float(x) for x in p], "r": RB,
          "ops": [{"op": "speck", "labels": [2, 3, 4], "max_mm2": SPECK},
                  {"op": "csmooth", "a": 3, "b": 2, "sigma": SIG, "band": 0.5, "min_len": 1.0, "max_dev": 0.6},
                  {"op": "csmooth", "a": 3, "b": 4, "sigma": SIG, "band": 0.5, "min_len": 1.0, "max_dev": 0.6},
                  {"op": "csmooth", "a": 4, "b": 2, "sigma": SIG, "band": 0.5, "min_len": 1.0, "max_dev": 0.6},
                  {"op": "speck", "labels": [2], "max_mm2": WSPECK}]}
         for k, p in enumerate(pts)]
A0 = r6.normals(V, F)[1]; L0 = L.copy(); V0, F0 = V.copy(), F.copy()
d, rep = C4.run(d, spots, log=lambda *a: None)
A1 = r6.normals(d["v"], d["f"])[1]
before = {int(k): round(float(A0[L0 == k].sum()), 2) for k in (2, 3, 4)}
after = {int(k): round(float(A1[d["l"] == k].sum()), 2) for k in (2, 3, 4)}
info = {"spots": len(spots), "line_edges": int(bd.sum()), "mm2_before": before, "mm2_after": after,
        "faces": [len(F0), len(d["f"])], "seconds": round(time.time() - t0, 1),
        "skipped": [k for k, v in rep.items() if any(isinstance(x, dict) and x.get("skipped") for x in v.values())]}
print(json.dumps(info))
np.savez(sys.argv[3], v=d["v"], f=d["f"].astype(np.int32), l=d["l"].astype(np.int16), cap=d["cap"], src=d["src"])
np.save(sys.argv[3].replace(".npz", "_prot.npy"), d["protect"])
json.dump({"info": info, "spots": rep}, open(sys.argv[3] + ".json", "w"), indent=1, default=str)
