"""r3j neckline (bride): gold border on the chest edge and over the shoulder, clean chest skin / blouse / saree.
Start = color_r3i/work/b_i1.npz = r3i WITHOUT its neck step (i2), so the purple spills of r3i never exist.
All edges are the clay's creases, read from the crease maps of j2_curv.py; areas are painted with scripts/beard_outline.py
(apply_cut: triangles cut along the gold and blouse edges).  Cameras: rv-style yaw,elev.
usage: j3_neck.py IN.npz OUT.npz [SHEET_PREFIX]"""
import sys, json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, str(Path(__file__).parent)); import j1_probe as j  # noqa: E402
import beard_outline as bo  # noqa: E402
PPM = 36
# --- cam A (45,15): chest edge.  hem = saree top edge; gold top = groove under the hem; gold bottom = end of the sculpted texture
HEM = [(-1.5, 45.9), (0, 46.85), (2, 47.75), (5, 48.9), (7.3, 50.0), (9.6, 51.15), (10.6, 51.5), (12, 52.0), (15, 53.6), (20, 56.4), (25, 59.3), (30, 62.3), (33, 64.1), (35.5, 65.7)]
GTOP = [(-1.9, 41.5), (-1.0, 42.2), (0, 43.0), (2.5, 44.9), (5, 46.5), (7.4, 47.85), (10, 49.2), (12.5, 50.55), (15, 51.95), (17.5, 53.35), (20, 54.8), (22.5, 56.25), (25, 57.75), (27.5, 59.2), (30, 60.8), (32.6, 62.5)]
GBOT = [(32.6, 62.4), (30, 60.4), (27.5, 58.55), (25, 56.6), (22.5, 54.6), (20, 52.75), (17.5, 50.75), (15, 48.9), (12.5, 46.9), (10, 44.9), (7.5, 43.0), (5, 41.0), (2.5, 39.0), (0.7, 37.35), (0.0, 36.6)]
A = {"cam": "45,15", "window": [-8, 40, 24, 70], "regions": [
    {"name": "saree_skin", "from": 0, "to": 4, "polygon": HEM + [(35.5, 63.5), (33.5, 61), (20, 48), (12, 40), (8, 26), (-3, 26), (-3, 42)]},
    {"name": "kurta_contact", "from": 0, "to": 5, "polygon": [(-1.5, 46.4), (-1.5, 55), (1.6, 55), (1.4, 50), (0.3, 47.6)]},
    {"name": "gold_chest", "from": [0, 4, 5], "to": 6, "polygon": None, "cut": True, "cut_band": 1.0}]}
# --- cam F (30,10), which sees the wall of the blouse's rolled edge: boundary = the crease at the foot of that wall (skin inside)
BLOUSE_F = [(11.75, 52.85), (11.0, 53.6), (10.6, 54.45), (10.3, 55.3), (10.1, 56.3), (10.03, 57.2), (10.1, 58.2), (10.38, 59.1), (10.9, 60.0), (11.6, 61.2), (12.4, 62.4), (13.3, 63.7), (14.2, 64.9), (15.2, 66.0), (16.1, 67.0), (17.4, 68.3)]
Fc = {"cam": "30,10", "window": [4, 28, 48, 72], "regions": [
    {"name": "chest_skin", "from": 5, "to": 0, "curve": BLOUSE_F, "close": [(24, 68.3), (24, 56.5), (12.6, 50.5)], "cut": True, "cut_band": 1.0}]}
# --- the same edge under and behind the chin: cam E1 (30,0) sees the wall, cam E2 (60,0) sees the skin up to the hair (visible faces only)
E1 = {"cam": "30,0", "window": [8, 26, 54, 74], "regions": [
    {"name": "chest_skin_chin", "from": 5, "to": 0, "reach": 0.3, "curve": [(14.9, 64.0), (15.9, 65.0), (16.8, 65.9), (17.6, 66.65), (18.5, 67.55), (19.5, 68.5), (20.5, 69.45)],
     "close": [(21.2, 69.4), (21.2, 63)], "cut": True, "cut_band": 1.0}]}
E2 = {"cam": "60,0", "window": [-2, 16, 56, 76], "regions": [
    {"name": "chest_skin_back", "from": 5, "to": 0, "reach": 0.15, "curve": [(5.4, 64.4), (5.98, 65.4), (6.72, 66.7), (7.5, 68.15), (8.35, 69.6), (9.2, 70.85), (9.95, 71.75)],
     "close": [(10.7, 71.7), (12.5, 70), (11, 63)], "cut": True, "cut_band": 1.0}]}
# --- cam V (45,25): where the blouse edge meets the hem (skin tongue -> blouse), and the hair-thin skin line on the hem -> saree
V_ = {"cam": "45,25", "window": [2, 34, 38, 66], "regions": [
    {"name": "blouse_vertex", "from": 0, "to": 5, "reach": 0.15, "polygon": [(9.8, 48.5), (10.7, 49.0), (11.65, 49.55), (11.15, 49.95), (10.5, 50.35), (9.8, 50.35)]},
    {"name": "hem_line", "from": 0, "to": 4, "reach": 0.1, "polygon": [(1.5, 44.4), (5, 46.1), (7, 47.02), (10, 48.52), (11.5, 49.25), (11.5, 48.6), (7, 46.4), (1.5, 43.8)]}]}
# --- cam B (20,25): shoulder band from her forearm up to the crest; left = crease, right = end of the sculpted texture
BL = [(23.7, 3.2), (24.2, 5.0), (25.05, 7), (26.4, 10), (27.7, 12.6), (28.9, 14.9), (30.1, 17.3), (31.4, 20.1), (32.7, 23), (34.0, 25.8), (35.1, 27.9), (36.1, 30), (37.3, 32.5), (38.5, 35), (39.7, 37.5),
      (40.9, 40), (42.3, 42.6), (43.7, 45.1), (45, 47.1), (46.5, 48.9), (48, 50.35), (50, 51.7), (52, 52.55), (54, 53.0)]
BR = [(26.9, 2.6), (27.6, 4.6), (28.7, 7.5), (29.65, 9.5), (30.65, 11.5), (31.65, 13.35), (32.7, 15.35), (33.9, 17.8), (35, 20.1), (36.2, 23), (37.4, 25.8), (38.4, 28.2), (39.3, 30.5), (40.3, 33), (41.3, 35.2),
      (42.3, 37.35), (43.5, 39.8), (44.5, 41.75), (45.4, 43.35), (46.4, 45.05), (47.4, 46.6), (48.6, 48), (50, 49.1), (52, 50.1), (54, 50.7)]
# --- cam G (-60,20): over the crest; top = sculpted ridge, bottom = crease; the two meet in a point behind the crest
GL = [(-12.4, 44.85), (-11.5, 44.0), (-10.5, 42.9), (-9.6, 41.5), (-8.95, 40.0), (-8.5, 38.4), (-8.2, 36.8), (-8.05, 35.2)]
GR = [(-15.2, 43.6), (-14.0, 42.75), (-12.8, 41.7), (-11.8, 40.6), (-10.8, 39.3), (-9.8, 37.8), (-8.9, 36.3), (-8.1, 35.0)]


def lift(V, F, s, uv, win):
    cam = j.cam_of(s); C = V[F].mean(1); q = C @ np.array([cam["right"], cam["up"]]).T
    sel = np.flatnonzero((q[:, 0] > win[0] - 1) & (q[:, 0] < win[1] + 1) & (q[:, 1] > win[2] - 1) & (q[:, 1] < win[3] + 1))
    hm, _ = bo.raster(V, F[sel], cam, win, 20); return bo.lift(np.asarray(uv, float), hm, cam, win, 20)


def to_cam(P, s):
    c = j.cam_of(s); return P @ np.array([c["right"], c["up"]]).T


def crumbs(V, F, L):
    """skin pieces < 5 mm2 between the sleeve and the saree (x 23-49, y < -36, z 25-45): nobody's skin, saree fold."""
    C = V[F].mean(1); Ar = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    ix = np.flatnonzero((L == 0) & (C[:, 0] > 23) & (C[:, 0] < 49.5) & (C[:, 1] < -35) & (C[:, 2] > 25) & (C[:, 2] < 45)); f = F[ix]
    e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); fi = np.tile(np.arange(len(f)), 3); k = e[:, 0].astype(np.int64) * (len(V) + 1) + e[:, 1]
    o = np.argsort(k, kind="stable"); k, fi = k[o], fi[o]; q = k[1:] == k[:-1]; _, c = connected_components(coo_matrix((np.ones(q.sum()), (fi[:-1][q], fi[1:][q])), shape=(len(f),) * 2), directed=False)
    ar = np.bincount(c, Ar[ix]); m = ar[c] < 5; print("crumbs:", (ar < 5).sum(), "pieces", Ar[ix[m]].sum().round(3), "mm2 skin -> saree; kept", np.round(ar[ar >= 5], 1)); L = L.copy(); L[ix[m]] = 4; return L


def main():
    z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
    bg = z["brush_gold"].astype(bool); assert (L[bg] == 4).all(); L[bg] = 6
    Ar = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); C = V[F].mean(1)
    # protect her hand and arms: every skin piece except the body (face + chest) and the streaks on the saree
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); k = e[:, 0].astype(np.int64) * (len(V) + 1) + e[:, 1]; fi = np.tile(np.arange(len(F)), 3)
    o = np.argsort(k, kind="stable"); k, fi = k[o], fi[o]; q = k[1:] == k[:-1]; a, b = fi[:-1][q], fi[1:][q]
    s = (L[a] == 0) & (L[b] == 0); _, c = connected_components(coo_matrix((np.ones(s.sum()), (a[s], b[s])), shape=(len(F),) * 2), directed=False)
    sk = L == 0; u, inv = np.unique(c[sk], return_inverse=True); ar = np.bincount(inv, Ar[sk]); prot = np.zeros(len(F), bool); ix = np.flatnonzero(sk)
    for i in np.flatnonzero(ar > 10):
        q = ix[inv == i]; m = C[q].mean(0)
        if m[2] < 50: prot[q] = True; print("protect skin piece", ar[i].round(1), m.round(1))
    prot |= (L == 6) & (C[:, 2] < 32) & (C[:, 0] < 22)                                  # bangles
    prot |= (L == 6) & (C[:, 2] > 66) & (C[:, 1] > -30)                                 # earring
    arr = {"l": L, "cap": z["cap"], "prot": prot}
    top3 = np.vstack([lift(V, F, "20,25", BL, [14, 62, 0, 62]), lift(V, F, "-60,20", GL, [-24, 2, 22, 50])])
    bot3 = np.vstack([lift(V, F, "20,25", BR, [14, 62, 0, 62]), lift(V, F, "-60,20", GR, [-24, 2, 22, 50])])
    A["regions"][2]["polygon"] = np.vstack([bo.spline(GTOP), bo.spline(GBOT)]).tolist()
    tB, bB = bo.spline(BL), bo.spline(BR)
    nB = lambda e, d: (e + d * np.stack([-np.gradient(e[:, 1]), np.gradient(e[:, 0])], 1) / np.maximum(np.linalg.norm(np.gradient(e, axis=0), axis=1, keepdims=True), 1e-9))
    B = {"cam": "20,25", "window": [20, 58, 2, 58], "regions": [
        {"name": "left_out", "from": [0, 6], "to": 4, "polygon": np.vstack([tB, nB(tB, 2.0)[::-1]]).tolist()},
        {"name": "right_out", "from": [0, 6], "to": 4, "polygon": np.vstack([bB, nB(bB, -1.6)[::-1]]).tolist()},
        {"name": "gold_shoulder", "from": [0, 4], "to": 6, "polygon": np.vstack([tB, bB[::-1]]).tolist(), "cut": True, "cut_band": 1.0}]}
    i0 = [i for i, p in enumerate(BL) if p[0] >= 43][0]; i1 = [i for i, p in enumerate(BR) if p[0] >= 45.3][0]
    tD, bD = bo.spline(to_cam(top3[i0:], "-35,45")), bo.spline(to_cam(bot3[i1:], "-35,45"))
    D = {"cam": "-35,45", "window": [-2, 30, -16, 14], "regions": [
        {"name": "left_out_D", "from": 0, "to": 4, "polygon": np.vstack([tD, nB(tD, 2.0)[::-1]]).tolist()},
        {"name": "gold_crest", "from": [0, 4], "to": 6, "polygon": np.vstack([tD, bD[::-1]]).tolist(), "cut": True, "cut_band": 1.0}]}
    # skin / orange crumbs in the two narrow folds between the sleeve and the saree (front and back of the sleeve): saree in the clay
    S = {"cam": "35,10", "window": [30, 50, 12, 38], "regions": [
        {"name": "sleeve_fold", "from": 0, "to": 4, "polygon": [(42.4, 33.6), (44.0, 33.6), (43.4, 28), (42.4, 24), (41.2, 19), (40.4, 16), (38.6, 16), (39.6, 20), (40.6, 24)]}]}
    S1 = {"cam": "30,0", "window": [32, 48, 24, 46], "regions": [
        {"name": "sleeve_fold_in", "from": [0, 5], "to": 4, "reach": 0.12, "polygon": [(42.38, 40.1), (42.15, 38.8), (41.9, 37.6), (41.7, 36), (41.42, 35), (41.0, 33.3), (40.45, 31.5), (39.95, 30), (38.2, 30), (39.5, 33), (40.5, 36), (41.6, 38.8)]}]}
    S2 = {"cam": "-30,10", "window": [14, 30, 12, 30], "regions": [
        {"name": "sleeve_back", "from": [0, 5], "to": 4, "reach": 0.15, "polygon": [(22.6, 24.9), (21.3, 22.5), (20.6, 21.25), (19.85, 20.0), (18.9, 18.3), (19.5, 18), (21.5, 18), (22.8, 23.5)]}]}
    info = {}
    for sp in (A, Fc, E1, E2, V_, B, D, S, S1, S2):
        spec = {"camera": j.cam_of(sp["cam"]), "window": sp["window"], "ppm": PPM, "reach": 0.5, "regions": sp["regions"]}; print("cam", sp["cam"])
        V, F, arr, inf, regs, ras = bo.apply_cut(V, F, arr, spec, arr["prot"]); info[sp["cam"] + "/" + sp["regions"][0]["name"]] = inf
    L = arr["l"].astype(np.int64); L = crumbs(V, F, L); g = L == 6; L[g] = 4
    np.savez(sys.argv[2], v=V, f=F.astype(np.int32), l=L.astype(np.int16), cap=arr["cap"].astype(bool), brush_gold=g)
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); _, n = np.unique(e[:, 0].astype(np.int64) * (len(V) + 1) + e[:, 1], return_counts=True)
    info["faces"] = len(F); info["bad_edges"] = int((n != 2).sum()); print("faces", len(F), "bad edges", info["bad_edges"])
    json.dump(info, open(sys.argv[2] + ".json", "w"), indent=1)


if __name__ == "__main__":
    main()
