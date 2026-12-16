"""As-printed fit: surface points of part A's printed beads tested against part B's printed beads, over poses.
fit.py A A.npz B B.npz dx dy dz(direction A is pulled OUT, assembly frame)"""
import sys, json, numpy as np
from scipy.spatial import cKDTree
A, An, B, Bn = sys.argv[1:5]; out = np.array(list(map(float, sys.argv[5:8]))); out /= np.linalg.norm(out); tag = sys.argv[8] if len(sys.argv) > 8 else ""
def load(n, p):
    z = np.load(n + "_beads.npz"); m = np.load(p); v, f, c = m["v"].astype(float), m["f"].astype(int), m["cap"].astype(bool); return z, v, f, c
za, va, fa, ca = load(A, An); zb, vb, fb, cb = load(B, Bn)
def asm(z, p): return (p - z["tr"]) @ z["M"].T - z["off"]
def plate(z, p): return (p + z["off"]) @ z["M"] + z["tr"]
def tri(v, f): return v[f].mean(1), np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
Ca, Na = tri(va, fa[ca]); Aa = np.linalg.norm(Na, axis=1) / 2; Na /= np.maximum(2 * Aa[:, None], 1e-12)
Cb, _ = tri(vb, fb[cb]); tb = cKDTree(Cb); ta = cKDTree(Ca)
near = tb.query(Ca, distance_upper_bound=0.8)[0] < 0.8; Ca2, Na2 = Ca[near], Na[near]; t2 = cKDTree(Ca2); joint_area = Aa[near].sum()
# surface points of A
o = za["outer"]; xy, zt, w, h = za["xy"][o], za["ztop"][o].astype(float), za["w"][o].astype(float), za["h"][o].astype(float)
mid = np.c_[xy, zt - h / 2]; q = asm(za, mid); d, _ = t2.query(q, distance_upper_bound=0.5, workers=-1); k = d < 0.5; xy, zt, w, h, mid = xy[k], zt[k], w[k], h[k], mid[k]
j = t2.query(q[k], workers=-1)[1]; np_ = Na2[j] @ za["M"]          # normal in A's plate frame
nh = np_[:, :2]; l = np.linalg.norm(nh, axis=1); nh = nh / np.maximum(l, 1e-9)[:, None]
pts = []; 
for a in np.deg2rad([-85, -55, -25, 0, 25, 55, 85]):
    r = (w - h) / 2 + h / 2 * np.cos(a); pts.append(np.c_[mid[:, :2] + nh * r[:, None], mid[:, 2] + h / 2 * np.sin(a)])
for s in (-.5, 0, .5):                                                # flat top / bottom of the bead
    for zz in (-1, 1): pts.append(np.c_[mid[:, :2] + nh * ((w - h) * s)[:, None] , mid[:, 2] + zz * h / 2 * .999])
P = np.concatenate(pts); rep = len(pts); Nn = np.tile(Na2[j], (rep, 1)); dz = np.tile(np_[:, 2], rep); G = asm(za, P)
# deviation of the printed surface of A from its own mesh (validation)
db, jb = t2.query(G, workers=-1); dev = ((G - Ca2[jb]) * Na2[jb]).sum(1); keep = (db < .5) & (dev > -.12); G, Nn, dz, dev, P = G[keep], Na2[jb[keep]], dz[keep], dev[keep], P[keep]
print("joint area", round(joint_area, 1), "mm2; A points", len(G), " printed surface vs mesh p5/50/95/99/max", np.percentile(dev, [5, 50, 95, 99, 100]).round(3))
# B beads near its caps, one tree with the layer as a far third axis
qb = asm(zb, np.c_[zb["xy"], zb["ztop"] - zb["h"] / 2]); kb = np.zeros(len(qb), bool)
for s in range(0, len(qb), 2000000): kb[s:s + 2000000] = tb.query(qb[s:s + 2000000], distance_upper_bound=1.6, workers=-1)[0] < 1.6
BX, BT, BW, BH = zb["xy"][kb], zb["ztop"][kb].astype(float), zb["w"][kb].astype(float), zb["h"][kb].astype(float); LAY = np.round(BT / .16).astype(int)
T = cKDTree(np.c_[BX, LAY * 50.0]); print("B samples", len(BX))
def inside(g):
    p = plate(zb, g); lay = np.ceil(p[:, 2] / .16 - 1e-9).astype(int); dz_ = p[:, 2] - (lay - .5) * .16
    dd, ii = T.query(np.c_[p[:, :2], lay * 50.0], k=4, distance_upper_bound=.6, workers=-1); ok = np.isfinite(dd); ii = np.where(ok, ii, 0)
    hw = (BW[ii] - .16) / 2 + np.sqrt(np.maximum(.08 ** 2 - dz_ ** 2, 0))[:, None]; return (ok & (hw - dd > 0)).any(1)
cell = lambda g: np.unique(np.floor(g / .25).astype(int), axis=0)
def depth(shift, g=None):
    g = (G if g is None else g) + shift; i = np.flatnonzero(inside(g)); d = np.zeros(len(g))
    act = i
    for s in np.arange(.02, .62, .02):
        if not len(act): break
        d[act] = s; act = act[inside(g[act] - Nn[act] * s)]
    return d
# nominal area per 0.25 mm cell group: share of joint cells touched
allc = len(cell(G)); res = {}
def rep_(name, shift, g=None):
    d = depth(shift, g); gg = (G if g is None else g); r = {"shift": [round(float(x), 3) for x in shift]}
    for th in (0, .04, .08, .12, .2): r[f">{th}"] = round(100 * len(cell(gg[d > th])) / allc, 2)
    r["p99_mm"] = round(float(np.percentile(d, 99)), 3); r["max_mm"] = round(float(d.max()), 3); res[name] = r; print(name, json.dumps(r), flush=True); return d
d0 = rep_("seated", np.zeros(3))
for s in (.05, .1, .15, .2, .3, .5, 1, 2, 5, 10, 20, 35): rep_(f"out {s}", out * s)
np.savez(f"d0_{A}_{B}{tag}.npz", G=G, d=d0, N=Nn, dz=dz, dev=dev)
# supported undersides of A sag: printed down faces move down in the print by 0.1 / 0.2 mm
for sag in (.1, .2):
    g = G + np.where((dz < -.5)[:, None], np.array([0, 0, -sag]) @ za["M"].T, 0); rep_(f"sag {sag} seated", np.zeros(3), g); rep_(f"sag {sag} out .15", out * .15, g)
json.dump(res, open(f"fit_{A}_{B}{tag}.json", "w"), indent=1)
