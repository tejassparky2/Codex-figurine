"""Couple r5: groom moustache = the round-3 thin band (owner refused r3 for the chin, not the moustache; r4 painted the
whole sculpted moustache up to the nose = 'too thick'), joined at both tips to the r4g solid beard by a slim round
stroke (art couple_v2: the moustache ends turn down into the beard). Works in the groom head frame (r4/groom/frame.json,
world mm): x' right, z' up (+100). Labels from r3 come by nearest face centroid (r3 part -> whole: (v + [0,0,0.8667]) / (130/150)).
usage: moustache.py in.npz out.npz [W=0.8] [BOX_X=9.6] [Z0=88.0] [Z1=95.5]"""
import json, sys, numpy as np
from scipy.spatial import cKDTree
import geo
src, dst = sys.argv[1], sys.argv[2]
W = float(sys.argv[3]) if len(sys.argv) > 3 else 0.8
BX = float(sys.argv[4]) if len(sys.argv) > 4 else 9.6
Z0 = float(sys.argv[5]) if len(sys.argv) > 5 else 88.0
Z1 = float(sys.argv[6]) if len(sys.argv) > 6 else 95.5
z = dict(np.load(src)); V = z["v"] * geo.SC; F = z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy()
per = geo.person_of(z["parent"]); prot = z["prot"].copy()
fr = json.load(open(geo.C / "r4" / "groom" / "frame.json")); o = np.array(fr["origin"]); M = np.array(fr["M"])
q = (V[F].mean(1) - o) @ M.T + [0, 0, 100.]
box = (per == 1) & (np.abs(q[:, 0]) < BX) & (q[:, 2] > Z0) & (q[:, 2] < Z1) & (q[:, 1] < 6)
g = np.load(geo.C / "parts130_r3" / "groom.npz"); gv = (g["v"].astype(float) + [0, 0, 0.8667]) / (130 / 150)
gc = gv[g["f"]].mean(1); T = cKDTree(gc)
idx = np.flatnonzero(box); d, j = T.query(V[F[idx]].mean(1)); l3 = g["l"][j].astype(np.int16)
print("box faces %d, r3 match median %.4f mm, p99 %.4f" % (len(idx), np.median(d), np.percentile(d, 99)))
qx, qz = q[idx, 0], q[idx, 2]
band = (l3 == geo.BLACK) & (qz > 90.6)                       # r3 moustache (its beard sides were lower, z < 90.6)
beard = (L[idx] == geo.BLACK) & (((np.abs(qx) > 8.0) & (qz < 92.0)) | (qz < 89.0))   # r4g beard: cheeks at the corners + chin below the lip
new = np.where(band | beard, geo.BLACK, geo.SKIN).astype(np.int16)
# join strokes: from each band tip down to the nearest beard face
for s in (-1, 1):
    side = band & (s * qx > 0)
    if not side.any(): continue
    k = np.argmax(s * qx[side]); A = np.array([qx[side][k], qz[side][k]])
    bs = beard & (s * qx > 0)
    if not bs.any(): print("side", s, "no beard face in the box"); continue
    P = np.c_[qx[bs], qz[bs]]; B = P[np.argmin(np.hypot(*(P - A).T))]
    dv = B - A; t = np.clip(((qx - A[0]) * dv[0] + (qz - A[1]) * dv[1]) / max(dv @ dv, 1e-9), 0, 1)
    dist = np.hypot(qx - (A[0] + t * dv[0]), qz - (A[1] + t * dv[1]))
    st = dist <= W / 2; new[st] = geo.BLACK
    print("side %+d: tip (%.2f, %.2f) -> beard (%.2f, %.2f), gap %.2f mm, stroke faces %d" % (s, *A, *B, np.hypot(*dv), st.sum()))
keep_other = ~np.isin(L[idx], [geo.SKIN, geo.BLACK])            # never touch white teeth / gold / purple
new[keep_other] = L[idx][keep_other]
ch = new != L[idx]; print("changed %d faces (black->skin %d, skin->black %d)" % (ch.sum(), (ch & (new == geo.SKIN)).sum(), (ch & (new == geo.BLACK)).sum()))
L[idx] = new                                   # NOT protected: autocheck must see the beard and the joins
z["l"] = L.astype(z["l"].dtype); z["prot"] = prot; np.savez(dst, **z)
