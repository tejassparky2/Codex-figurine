"""r3j circle 6 (bride jaw / hair beside the blouse shoulder): hair edge on the crease at the foot of the hair's wall (r3i's line lay
0.3-0.5 mm up the wall = a pale rim from yaw 72-130, with a notch at its upper end); camera yaw 110, which sees the wall.
usage: j6_jaw.py IN.npz OUT.npz"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import j1_probe as j
import beard_outline as bo
# upwards (hair on the left of travel)
LINE = [(-15.6, 71.2), (-15.1, 71.62), (-14.55, 72.0), (-14.0, 72.5), (-13.55, 73.15), (-13.15, 74.0), (-12.68, 75.0), (-12.2, 76.0), (-11.77, 77.0), (-11.42, 78.0), (-11.12, 79.0), (-10.87, 79.8), (-10.74, 80.5), (-10.68, 81.2)]
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64)
e = bo.spline(LINE); t = np.gradient(e, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); nl = np.stack([-t[:, 1], t[:, 0]], 1)
w = lambda a, n=40: np.r_[np.full(len(e) - n, a), np.linspace(a, .3, n)][:, None]
hair = np.vstack([e, (e + nl * w(1.0))[::-1]]); skin = np.vstack([e, (e - nl * w(0.8))[::-1]])
arr = {k: z[k] for k in ("l", "cap", "brush_gold")}
spec = {"camera": j.cam_of("110,0"), "window": [-24, -4, 66, 86], "ppm": 50, "reach": 0.5, "regions": [
    {"name": "c6_hair", "from": 0, "to": 1, "reach": 0.3, "polygon": hair.tolist(), "cut": True, "cut_band": 0.8},
    {"name": "c6_skin", "from": 1, "to": 0, "reach": 0.08, "polygon": skin.tolist()},
    {"name": "c6_hair_foot", "from": 0, "to": 1, "reach": 0.1, "polygon": [(-19.9, 71.45), (-19.0, 72.6), (-17.4, 72.4), (-17.4, 71.95), (-18.2, 71.75), (-19.0, 71.5)]}]}
V2, F2, arr, info, regs, ras = bo.apply_cut(V, F, arr, spec)
# the blouse lip beside her neck: the wall of the rolled edge is blouse down to the crease at its foot (camera yaw 40, elev -10: sees the wall)
FOOT = [(8.6, 55.1), (9.3, 56.15), (10.0, 57.22), (11.0, 58.55), (12.0, 59.75), (13.0, 60.85), (14.0, 61.87), (15.0, 62.8), (16.0, 63.7), (17.0, 64.5), (18.0, 65.1), (18.4, 65.3)]
e = bo.spline(FOOT); w1 = np.r_[np.linspace(.2, 1.0, 60), np.full(len(e) - 60, 1.0)][:, None]; nl = np.array([[-0.71, 0.71]])
spec = {"camera": j.cam_of("40,-10"), "window": [7, 21, 51, 69], "ppm": 60, "reach": 0.5, "regions": [
    {"name": "blouse_lip", "from": 0, "to": 5, "reach": 0.2, "polygon": np.vstack([e, (e + nl * w1)[::-1]]).tolist(), "cut": True, "cut_band": 0.6},
    {"name": "lip_skin", "from": 5, "to": 0, "reach": 0.2, "polygon": np.vstack([e, (e - nl * w1)[::-1]]).tolist()}]}
V2, F2, arr, inf2, regs, ras = bo.apply_cut(V2, F2, arr, spec); info["blouse_lip"] = inf2

# its last 3 mm, hidden behind the neck from yaw 40 (camera yaw 52, elev -15) + the skin slivers between the hair and the blouse top
TIP = bo.spline([(10.7, 59.35), (11.4, 60.02), (12.1, 60.6), (12.7, 61.05), (13.2, 61.45), (13.6, 61.8), (13.8, 62.0)]); n = len(TIP)
w2 = np.r_[np.linspace(.3, .95, n // 2), np.linspace(.95, .25, n - n // 2)][:, None]
spec = {"camera": j.cam_of("52,-15"), "window": [7, 17, 56, 66], "ppm": 80, "reach": 0.5, "regions": [
    {"name": "blouse_tip", "from": 0, "to": 5, "reach": 0.25, "polygon": np.vstack([TIP, (TIP + nl * w2)[::-1]]).tolist(), "cut": True, "cut_band": 0.4},
    {"name": "tip_skin", "from": 5, "to": 0, "reach": 0.25, "polygon": np.vstack([TIP, (TIP - nl * 0.8)[::-1]]).tolist()},
    {"name": "hair_on_blouse", "from": 0, "to": 1, "reach": 0.25, "polygon": [(10.6, 61.35), (11.4, 61.65), (12.2, 62.0), (12.8, 62.2), (13.5, 62.15), (13.75, 62.0), (13.9, 62.3), (13.0, 62.7), (11.8, 62.7), (10.7, 62.3)]}]}
V2, F2, arr, inf3, regs, ras = bo.apply_cut(V2, F2, arr, spec); info["blouse_tip"] = inf3


def crumbs(V, F, L, c, r, mx):
    """pieces < mx mm2 within r mm of c take the label they touch most."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    ix = np.flatnonzero(np.linalg.norm(V[F].mean(1) - np.asarray(c), axis=1) < r + 3); f = F[ix]; l = L[ix].copy()
    A = 0.5 * np.linalg.norm(np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]), axis=1); near = np.linalg.norm(V[f].mean(1) - np.asarray(c), axis=1) < r
    e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); fi = np.tile(np.arange(len(f)), 3); k = e[:, 0].astype(np.int64) * (len(V) + 1) + e[:, 1]
    o = np.argsort(k, kind="stable"); k, fi = k[o], fi[o]; q = k[1:] == k[:-1]; a, b = fi[:-1][q], fi[1:][q]; tot = 0.0; cnt = 0
    for _ in range(3):
        s = l[a] == l[b]; _, cc = connected_components(coo_matrix((np.ones(s.sum()), (a[s], b[s])), shape=(len(f),) * 2), directed=False); ar = np.bincount(cc, A)
        ids = np.unique(cc[near]); ids = ids[ar[ids] < mx]; ch = 0
        for i in ids:
            m = cc == i; d = a[(m[a]) & (~m[b])]; nb = np.r_[l[b[m[a] & ~m[b]]], l[a[m[b] & ~m[a]]]]
            if len(nb): l[m] = np.bincount(nb).argmax(); tot += ar[i]; ch += 1
        cnt += ch
        if not ch: break
    L = L.copy(); L[ix] = l; print("crumbs", cnt, "pieces", round(tot, 3), "mm2"); info["crumbs"] = [cnt, round(float(tot), 3)]; return L


arr["l"] = crumbs(V2, F2, arr["l"].astype(np.int64), (29.5, 3.2, 71.5), 5.0, 0.6).astype(arr["l"].dtype)
z.update(arr); z["v"] = V2; z["f"] = F2.astype(np.int32); np.savez(sys.argv[2], **z)
ed = np.sort(np.vstack([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), 1); _, n = np.unique(ed[:, 0].astype(np.int64) * (len(V2) + 1) + ed[:, 1], return_counts=True)
info["bad_edges"] = int((n != 2).sum()); json.dump(info, open(sys.argv[2] + ".json", "w"), indent=1); print("faces", len(F2), "bad edges", info["bad_edges"])
