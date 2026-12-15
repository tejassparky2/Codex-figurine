"""tseg2 5: pins.  Candidate points on the coincident joint (z_*.npz) every ~2.5 mm; a pin (hole 2.0 x 5 mm each side, along the slide
direction) is feasible when the exact dilated hole (wall 1.2 mm) stays inside the solid, with each side in its own part and the
other parts' pins / pocket clear.  Saint|cobra: 3 pins, far apart, not mirror-symmetric; saint|pot: 1 pin.  -> pins.json
Feasibility by scripts/f1/pin_holes.py's own tests (Surf distance to the assembled solid), final check = pin_holes' booleans."""
from jlib import *
import json
from pin_holes import Surf, hole_samples, frame, hole_solid, place
Z = {k: np.load(f"z_{k}.npz") for k in ("saint", "cobra", "pot")}; pj = np.load("pot_joint.npz"); D = pj["D"] / np.linalg.norm(pj["D"]); R_, DEP, WALL = 1.0, 5.0, 1.2
M = {k: mk(z["v"], z["f"]) for k, z in Z.items()}; out = []; rep = {}
def cands(A, B, d, grid, zr=None):
    z = Z[A]; f = z["f"][z["cap"]]; c = z["v"][f].mean(1); n = meshops.face_normals_areas(z["v"], f)[0]; zb = Z[B]; cb = zb["v"][zb["f"][zb["cap"]]].mean(1); m = (cKDTree(cb).query(c)[0] < 0.25) & (n @ d > 0.75); c = c[m]; _, i = np.unique(np.floor(c / grid).astype(int), axis=0, return_index=True); return c[i]
def walls(A, B, d, C):
    u, w, dd = frame(d); Rm = np.c_[u, w, dd]; res = np.full(len(C), -9.0); SU = Surf(US[0], US[1]); SA, SB = (Surf(Z[k]["v"].astype(float), Z[k]["f"].astype(np.int64)) for k in (A, B)); loc = hole_samples(R_, DEP, 16, 11)
    tl = np.linspace(0.4, DEP, 8); inA = (SA.sd((C[:, None] - tl[None, :, None] * d).reshape(-1, 3), 8) < 0).reshape(len(C), -1).all(1); inB = (SB.sd((C[:, None] + tl[None, :, None] * d).reshape(-1, 3), 8) < 0).reshape(len(C), -1).all(1); k = np.flatnonzero(inA & inB); print(A, B, "candidates", len(C), "two-sided", len(k), flush=True)
    for i in range(0, len(k), 300):
        q = C[k[i:i + 300]]; res[k[i:i + 300]] = (-SU.sd((q[:, None] + (loc @ Rm.T)[None]).reshape(-1, 3), 8)).reshape(len(q), -1).min(1)
    # each half must also keep the wall from the OTHER joints of its own part (pocket of the pot): distance to own non-mating surface
    return res
# assembled solid's outer surface = outer faces of all parts (joints excluded)
st = np.load("st.npz"); US = (st["V"], st["F"].astype(np.int64))
d1 = np.array([0, 1.0, 0]); C = cands("saint", "cobra", d1, 2.5); w = walls("saint", "cobra", d1, C); ok = w >= WALL + 0.1
pz = Z["pot"]; pc = pz["v"][pz["f"]].mean(1); ok &= cKDTree(pc).query(C)[0] > 8; E = C[ok]; W = w[ok]; rep["saint|cobra"] = {"candidates": len(C), "feasible": int(ok.sum()), "range": [E.min(0).round(1).tolist(), E.max(0).round(1).tolist()]}; print(rep, flush=True)
np.save("pin_feas.npy", np.c_[E, W])
