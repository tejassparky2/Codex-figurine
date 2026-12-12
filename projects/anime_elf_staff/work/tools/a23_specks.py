"""Clear black specks left inside the repainted lower-lid band: a23_specks.py ORIG.npz IN.npz OUT.npz
Zoomed front camera; a black pixel whose 13x13 neighbourhood is < 30 % black, within 12 px of the newly-white band is a speck; its face (and hidden
black faces projecting there at the visible depth) turn white.  Repeats until none are left (max 4 passes)."""
import sys, json, numpy as np
sys.path.insert(0, "tools"); import rv
from scipy import ndimage as ndi
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
Y0 = float(np.degrees(np.arctan2(-en[0], -en[1]))); p = o - 0.4 * ev + 1.5 * ev
L0 = np.load(sys.argv[1])["l"]; z = dict(np.load(sys.argv[2])); V = z["v"]; F = z["f"]; L = z["l"].copy(); C = V[F].astype(float).mean(1)
for W, half in ((1800, 8.0), (3600, 8.0)):
    Hh = W * 2 // 5; cam = rv.cam_at(p, half, Y0, 0, W, Hh)
    for it in range(4):
        lk = rv.Look(V, F, L.astype(np.int16)); ids = np.asarray(lk.ids(p, half, Y0, 0, W, Hh=Hh)[0]); ok = ids >= 0
        new = np.zeros(ids.shape, bool); new[ok] = (L[ids[ok]] == 2) & (L0[ids[ok]] == 1)
        blk = np.zeros(ids.shape, bool); blk[ok] = L[ids[ok]] == 1
        frac = ndi.uniform_filter(blk.astype(float), 13)
        sp = blk & (frac < 0.3) & ndi.binary_dilation(new, iterations=12)
        zb = np.full(ids.shape, np.inf); zb[ok] = cam.project(C[ids[ok]])[:, 2]
        cand = np.flatnonzero(L == 1); P = cam.project(C[cand]); px = np.round(P[:, 0]).astype(int); py = np.round(P[:, 1]).astype(int)
        v = (px >= 0) & (px < W) & (py >= 0) & (py < Hh); cand, px, py, dz = cand[v], px[v], py[v], P[v, 2]
        spd = ndi.binary_dilation(sp, iterations=2)
        sel = np.union1d(ids[sp], cand[spd[py, px] & (np.abs(dz - zb[py, px]) < 0.2)])
        sel = sel[L[sel] == 1]; print(f"W {W} pass {it}: speck pixels {sp.sum()}, faces {len(sel)}")
        if len(sel) == 0: break
        L[sel] = 2
z["l"] = L; np.savez(sys.argv[3], **z); print("total black->white vs original", int(((L == 2) & (L0 == 1)).sum()))
