"""r3 item 7 probe: can the glue faces be flat?  The membrane (groom cap faces) is interior; its BOUNDARY loop is the seam
on the outer surface, which no interior change can move.  Fit 1 and 2 planes (k-planes) to the membrane and to its seam
loop; report rms / max per plane and the seam's deviation (how far a planar cut would leave the current seam).
usage: t7_glue_planes.py GROOM.npz OUT.json"""
import sys, json, numpy as np
z = np.load(sys.argv[1]); V = z["v"]; F = z["f"].astype(np.int64); cap = z["cap"].astype(bool)
Fc = F[cap]; A = 0.5 * np.linalg.norm(np.cross(V[Fc[:, 1]] - V[Fc[:, 0]], V[Fc[:, 2]] - V[Fc[:, 0]]), axis=1); C = V[Fc].mean(1)
e = np.sort(np.concatenate([Fc[:, [0, 1]], Fc[:, [1, 2]], Fc[:, [2, 0]]]), 1)
u, cnt = np.unique(e, axis=0, return_counts=True); seam = np.unique(u[cnt == 1]); S = V[seam]


def fit(P, w=None):
    w = np.ones(len(P)) if w is None else w; c = (P * w[:, None]).sum(0) / w.sum(); X = (P - c) * np.sqrt(w)[:, None]
    n = np.linalg.svd(X, full_matrices=False)[2][-1]; d = (P - c) @ n
    return c, n, float(np.sqrt((w * d ** 2).sum() / w.sum())), float(np.abs(d).max())


out = {"membrane_mm2": round(float(A.sum()), 1), "seam_vertices": int(len(seam))}
c, n, r, m = fit(C, A); out["one_plane_membrane"] = {"normal": n.round(3).tolist(), "rms": round(r, 2), "max": round(m, 2)}
c, n, r, m = fit(S); out["one_plane_seam"] = {"normal": n.round(3).tolist(), "rms": round(r, 2), "max": round(m, 2)}
# 2 planes (k-planes, init split along the main axis)
ax = np.linalg.svd(C - C.mean(0), full_matrices=False)[2][0]; lab = ((C - C.mean(0)) @ ax > 0).astype(int)
for it in range(30):
    fs = [fit(C[lab == k], A[lab == k]) for k in (0, 1)]
    d = np.stack([np.abs((C - f[0]) @ f[1]) for f in fs], 1); new = d.argmin(1)
    if (new == lab).all(): break
    lab = new
out["two_planes_membrane"] = [{"mm2": round(float(A[lab == k].sum()), 1), "normal": fs[k][1].round(3).tolist(), "rms": round(fs[k][2], 2), "max": round(fs[k][3], 2)} for k in (0, 1)]
json.dump(out, open(sys.argv[2], "w"), indent=1); print(json.dumps(out))
