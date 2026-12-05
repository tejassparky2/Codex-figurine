"""Overlay: grey sculpt with the paint boundaries drawn (black|skin red, others blue), judged chain of r6.B1 coloured by
local turning, fixture circle.  usage: ovl.py part.npz out.jpg X Y Z HALF yaws [elev] [W]"""
import sys, json
from pathlib import Path
import numpy as np, cv2
H = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2])); sys.path.insert(0, str(H.parents[2] / "scripts"))
from look import Look, label
from pipeline import boundary as B
from pipeline import fixtures as FX
from scipy.ndimage import gaussian_filter1d

def chains_of(V, F, L, fx):
    class M: pass
    m = M(); m.V, m.F, m.L = V, F, L
    ids = FX._judged(m, fx); topo = B.Topo(V, F, ids)
    eid = B.pair_edges(topo, L[ids], 0, 1)
    out = []
    for ch in B._chains(topo.ev[eid], topo.V):
        P = topo.V[ch]
        if len(P) < 2: continue
        out.append(P)
    return out

def draw(img, cam, P, col, r=1):
    q = cam.project(P).reshape(-1, 3)
    for i in range(len(q) - 1):
        cv2.line(img, (int(q[i, 0]), int(q[i, 1])), (int(q[i + 1, 0]), int(q[i + 1, 1])), col, r)

if __name__ == "__main__":
    a = sys.argv
    z = np.load(a[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    p = [float(x) for x in a[3:6]]; half = float(a[6]); yaws = [float(x) for x in a[7].split(",")]
    elev = float(a[8]) if len(a) > 8 else 0; W = int(a[9]) if len(a) > 9 else 450
    circ = json.load(open(H.parent / "circles.json"))
    fx = [f for f in circ["fixtures"] if f["id"].startswith("r6.B1")][0]
    # crop for speed
    cen = V[F].mean(1); sel = np.linalg.norm(cen - np.asarray(p), axis=1) < half * 2.5
    Fs = F[sel]; vid, inv = np.unique(Fs, return_inverse=True); Vs = V[vid]; Fs = inv.reshape(-1, 3); Ls = L[sel]
    prot = z["protect"][sel]
    lk = Look(Vs, Fs, Ls)
    chs = chains_of(Vs, Fs, Ls, fx)
    rows = [[], [], []]
    for y in yaws:
        g, cam = lk.shot(p, half, y, elev, W, "grey")
        fl, _ = lk.shot(p, half, y, elev, W, "flat")
        ids, _ = lk.ids(p, half, y, elev, W)
        labimg = np.where(ids >= 0, Ls[np.maximum(ids, 0)], -1)
        pimg = np.where(ids >= 0, prot[np.maximum(ids, 0)], False)
        g2 = g.copy()
        for a_, b_, col in ((0, 1, (0, 0, 255)), (0, 2, (255, 0, 0)), (1, 2, (255, 160, 0))):
            ma = (labimg == a_).astype(np.uint8); mb = (labimg == b_).astype(np.uint8)
            k = np.ones((3, 3), np.uint8)
            e = (cv2.dilate(ma, k) > 0) & (cv2.dilate(mb, k) > 0)
            g2[e] = col
        fl2 = fl.copy(); fl2[pimg & (labimg == 1)] = (120, 60, 120); fl2[pimg & (labimg == 0)] = (120, 200, 200)
        c = cam.project(np.asarray([fx["at"]]))[0]; rpx = int(fx["radius"] / cam.mm_per_px(c[2]))
        for im in (g2, fl2):
            cv2.circle(im, (int(c[0]), int(c[1])), rpx, (0, 200, 0), 1)
        for P in chs:
            draw(fl2, cam, P, (0, 255, 255), 2)
        rows[0].append(label(g, f"grey y{int(y)}")); rows[1].append(label(g2, f"bnd y{int(y)}")); rows[2].append(label(fl2, f"flat+chain y{int(y)}"))
    cv2.imwrite(a[2], np.concatenate([np.concatenate(r, 1) for r in rows], 0), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print("chains", [round(float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()), 2) for P in chs])
