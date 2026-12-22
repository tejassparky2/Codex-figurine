"""t21_spikes.py IN.npz OUT.npz [R_OPEN=0.15 MAXA=0.12] : r8f, black spikes / teeth sticking out of the brows (seen in zoom_all r8f, a black
triangle on top of her right brow).  Face-frame raster (80 px/mm) of the brow band, black minus its opening by an R_OPEN mm disc =
thin teeth; each tooth < MAXA mm2 that touches skin -> its faces -> skin (front faces and the faces right behind them, 0.5 mm)."""
import sys, os, json
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fgrid
z = dict(np.load(sys.argv[1])); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy()
RO = float(sys.argv[3]) if len(sys.argv) > 3 else 0.15; MAXA = float(sys.argv[4]) if len(sys.argv) > 4 else 0.12; PPM = 80
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); q = C - o; ac, bc, hc = q @ eu, q @ ev, q @ en
A1 = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); rep = []
for (a0, a1) in [tuple(float(x) for x in w.split(":")) for w in os.environ.get("BANDS", "-11.5:0.5,2.5:13.5").split(",")]:
    keep = (ac > a0 - 2) & (ac < a1 + 2) & (bc > 0) & (bc < 7) & (np.linalg.norm(q, axis=1) < 18)
    g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, float(os.environ.get("B0", 1.2)), float(os.environ.get("B1", 5.5)), PPM); fid = g["fid"]; lab = np.where(fid >= 0, L[np.clip(fid, 0, None)], -1)
    Bk = lab == 1; Sk = lab == 0; r = int(round(RO * PPM)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    teeth = Bk & ~ndi.binary_opening(Bk, structure=xx * xx + yy * yy <= r * r); lb, n = ndi.label(teeth)
    hm = fgrid.sample(np.where(np.isfinite(g["h"]), g["h"], -99.0), g, C, -99)
    for i in range(1, n + 1):
        pc = lb == i; area = pc.sum() / PPM / PPM; ring = ndi.binary_dilation(pc, iterations=2) & ~pc
        if not (0.002 < area < MAXA and (ring & Sk).sum() > 0.25 * ring.sum()): continue
        ids = np.unique(fid[pc]); ids = ids[ids >= 0]
        # faces of the tooth = those ids + black faces right behind them within the tooth footprint
        cc = np.c_[ac, bc]; inpc = fgrid.sample(pc.astype(np.float32), g, C, 0.0) > 0.5
        more = np.flatnonzero(inpc & (L == 1) & (hc > hm - 0.5)); ids = np.union1d(ids, more); ids = ids[L[ids] == 1]
        L[ids] = 0; rep.append(dict(at_ab=[round(float(ac[ids].mean()), 2), round(float(bc[ids].mean()), 2)], area_px_mm2=round(float(area), 4), faces=int(len(ids)), mesh_mm2=round(float(A1[ids].sum()), 4)))
print(json.dumps(rep)); z["l"] = L; np.savez(sys.argv[2], **z)
