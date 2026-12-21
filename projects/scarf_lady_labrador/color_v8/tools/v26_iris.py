"""v26_iris.py IN OUT [r_mm=0.89] : owner 2026-12-21 "pupil size should be same in both eyes and eyes should be fully colored in its sculp".
Per eye, in its own frontal frame (work14/eyemask_*.npz from v4_eyes: op = opening traced on the clay, icx/icy = gaze centre):
the iris = ONE true circle of the SAME radius in both eyes, cut into the triangles (SDF, face_trace.cut_split); every face seen inside
the opening becomes black inside the circle and white outside (skin inside the opening -> white).  Lash faces (outside op) untouched."""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
import face_trace as FT
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
fa = [k for k in z if k not in ("v", "f", "l") and len(z[k]) == len(F)]; ex = {k: z[k] for k in fa}
RMM = float(sys.argv[3]) if len(sys.argv) > 3 else 0.89
def view(V, F, m):
    E = RD.EmbreeIds(V, F); ids, fr = RD.ortho(E, None, m["d"], m["c"], float(m["hw"]), float(m["hw"]), float(m["ppm"]))
    H, W = ids.shape; ok = ids >= 0; f = np.clip(ids, 0, None); hw = float(m["hw"]); ppm = float(m["ppm"])
    xs = (np.arange(W) + 0.5) / ppm - hw; ys = hw - (np.arange(H) + 0.5) / ppm; gx, gy = np.meshgrid(xs, ys)
    P = m["c"] + gx[..., None] * fr["s"] + gy[..., None] * fr["u"]; T0 = V[F[f, 0]]; nf = np.cross(V[F[f, 1]] - T0, V[F[f, 2]] - T0)
    den = nf @ fr["d"]; den = np.where(np.abs(den) < 1e-12, 1e-12, den); dd = np.where(ok, ((T0 - P) * nf).sum(-1) / den, 1e9)
    return ids, fr, dd
for nm in ("R", "L"):
    m = dict(np.load(f"work14/eyemask_{nm}.npz")); ppm = float(m["ppm"]); hw = float(m["hw"]); op = m["op"]
    opd = ndi.binary_dilation(op, iterations=int(0.06 * ppm))           # include the lid-margin pixels so no skin rim stays inside
    icx, icy = float(m["icx"]), float(m["icy"]); r = RMM * ppm
    ids, fr, dd = view(V, F, m); H, Wd = ids.shape
    def proj(P):
        rel = P - m["c"]; return (rel @ fr["s"] + hw) * ppm - 0.5, (hw - rel @ fr["u"]) * ppm - 0.5, rel @ fr["d"]
    def samp(img, x, y): return img[np.clip(np.round(y).astype(int), 0, H - 1), np.clip(np.round(x).astype(int), 0, Wd - 1)]
    x, y, t = proj(V); inw = (x >= 0) & (x < Wd - 1) & (y >= 0) & (y < H - 1)
    vis = np.zeros(len(V), bool); vis[inw] = (np.abs(t[inw] - samp(dd, x[inw], y[inw])) < 0.06) & samp(opd, x[inw], y[inw])
    fld = np.full(len(V), np.nan); fld[vis] = (r - np.hypot(x[vis] - icx, y[vis] - icy)) / ppm
    arrs = [L] + [ex[k] for k in fa]
    V, F, arrs, ncut = FT.cut_split(V, F, fld, arrs); L = arrs[0]; [ex.__setitem__(k, a) for k, a in zip(fa, arrs[1:])]
    ids2, _, dd2 = view(V, F, m)
    C = V[F].mean(1); x, y, t = proj(C); inw = (x >= 0) & (x < Wd - 1) & (y >= 0) & (y < H - 1); idx = np.flatnonzero(inw)
    seen = np.zeros(len(F), bool); seen[np.unique(ids2[(ids2 >= 0) & opd])] = True
    idx = idx[(seen[idx] | (np.abs(t[idx] - samp(dd2, x[idx], y[idx])) < 0.06)) & samp(op, x[idx], y[idx])]
    idx = idx[np.isin(L[idx], [0, 1, 2])]
    new = np.where(np.hypot(x[idx] - icx, y[idx] - icy) <= r, 1, 2).astype(np.int16)
    ch = int((L[idx] != new).sum()); L[idx] = new
    pr = ex.get("protect", np.zeros(len(F), bool)).astype(bool); pr[idx] = True; ex["protect"] = pr
    print(nm, "iris r", RMM, "mm; cut", ncut, "faces in opening", len(idx), "changed", ch)
np.savez(sys.argv[2], v=V.astype(np.float32), f=F.astype(np.int32), l=L, **ex)
