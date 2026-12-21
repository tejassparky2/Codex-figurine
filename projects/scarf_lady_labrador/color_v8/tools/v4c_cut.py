"""v4c_cut.py IN.npz OUT.npz : cut the v4 eye designs INTO the triangles (conforming cut, scripts/face_trace.cut_split), so the iris is a
true circle and the white / lash edges follow the traced clay lines at sub-triangle resolution (the eyeball dome has big triangles:
per-face majority gave a blocky iris).  Per eye (work/eyemask_*.npz from v4_eyes.py): vertices visible in the eye view (|depth - view
depth| < 0.05 mm) get signed distances in mm of (1) the opening outline, (2) the iris circle, (3) the lash outline (blurred 0.04 mm);
each field is cut in turn; then every face in the eye zone takes its label from its centroid in the masks (lash black, iris & opening
black, opening white, zone rest skin).  Faces of the eye zone are marked protect (edge_all keeps them)."""
import sys
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import face_trace as FT
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
extra = {k: z[k] for k in z if k not in ("v", "f", "l")}
fa_keys = [k for k in extra if len(extra[k]) == len(F)]
W = Path(sys.argv[1]).parent
def sdf(m, ppm, blur=0.04):
    din = ndi.distance_transform_edt(m); dout = ndi.distance_transform_edt(~m)
    s = (dout - din) / ppm                    # > 0 outside, < 0 inside
    return ndi.gaussian_filter(s, blur * ppm)
def sample(img, x, y):
    H, Wd = img.shape; x = np.clip(x, 0, Wd - 1.001); y = np.clip(y, 0, H - 1.001); x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)
prot = extra.get("protect", np.zeros(len(F), bool)).astype(bool)
for name in ("R", "L"):
    m = np.load(W / f"eyemask_{name}.npz"); ppm = float(m["ppm"]); hw = float(m["hw"]); c, s_, u_, d_ = m["c"], m["s"], m["u"], m["d"]
    op, lash, iris = m["op"], m["lash"], m["iris"]; dd = m["dd"]
    zone = cv2.dilate((op | lash | (m["clr"] if "clr" in m.files else op)).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(0.15 * ppm) + 1,) * 2)).astype(bool)
    fields = [sdf(op, ppm), None, sdf(lash, ppm)]
    icx, icy, ir = float(m["icx"]), float(m["icy"]), float(m["ir"])
    for k in range(3):
        rel = V - c; x = (rel @ s_ + hw) * ppm - 0.5; y = (hw - rel @ u_) * ppm - 0.5; t = rel @ d_
        inwin = (x >= 0) & (x < op.shape[1] - 1) & (y >= 0) & (y < op.shape[0] - 1)
        vis = np.zeros(len(V), bool); vis[inwin] = np.abs(t[inwin] - sample(dd, x[inwin], y[inwin])) < 0.05
        vis[inwin] &= sample(zone.astype(float), x[inwin], y[inwin]) > 0.5
        fld = np.full(len(V), np.nan)
        if k == 1: fld[vis] = (np.hypot(x[vis] - icx, y[vis] - icy) - ir) / ppm
        else: fld[vis] = sample(fields[k], x[vis], y[vis])
        arrs = [L] + [extra[kk] for kk in fa_keys]
        V, F, arrs, n = FT.cut_split(V, F, fld, arrs)
        L = arrs[0]; [extra.__setitem__(kk, arr) for kk, arr in zip(fa_keys, arrs[1:])]
        print(name, ["opening", "iris", "lash"][k], "cut faces", n, "->", len(F))
    # relabel by centroid
    Cc = V[F].mean(1); rel = Cc - c; x = (rel @ s_ + hw) * ppm - 0.5; y = (hw - rel @ u_) * ppm - 0.5; t = rel @ d_
    inwin = (x >= 0) & (x < op.shape[1] - 1) & (y >= 0) & (y < op.shape[0] - 1)
    idx = np.flatnonzero(inwin); xi = np.round(x[idx]).astype(int); yi = np.round(y[idx]).astype(int)
    visf = np.abs(t[idx] - dd[yi, xi]) < 0.05
    idx, xi, yi = idx[visf], xi[visf], yi[visf]
    inz = zone[yi, xi]; idx, xi, yi = idx[inz], xi[inz], yi[inz]
    lab = np.zeros(len(idx), np.int16)                     # skin
    opn = op[yi, xi]; lab[opn] = 2
    irs = (np.hypot(x[idx] - icx, y[idx] - icy) <= ir) & opn; lab[irs] = 1
    lab[lash[yi, xi]] = 1
    L[idx] = lab
    pr = extra.get("protect"); pr = pr.astype(bool); pr[idx] = True; extra["protect"] = pr
    print(name, "faces relabelled", len(idx))
np.savez(sys.argv[2], v=V.astype(np.float32), f=F.astype(np.int32), l=L, **extra)
