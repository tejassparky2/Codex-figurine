"""v31_flatedge.py MESH OUTDIR [--box x0,x1,y0,y1,z0,z1] [--min 1.0] : colour edges that lie on FLAT clay = leaks (blue tongue on the wrist,
black heel on the shoe, 2026-12-22: 834 auto_review spots had buried both).  16 yaws x 3 elevations, 11 px/mm: every colour boundary pixel whose
clay in 0.5 mm shows no crease / step (depth minus its local plane) is flat; runs of flat edge >= --min mm are clustered in 3D over all views,
sorted by length, drawn as paint | relief crops.  Expected flat edges (scarf stripes 3|4 4|5 3|5, iris 1|2) are skipped."""
import sys
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
a = sys.argv; out = Path(a[2]); out.mkdir(parents=True, exist_ok=True); MIN = float(a[a.index("--min") + 1]) if "--min" in a else 1.0
PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in ["#E6BAA8", "#1C1C20", "#F4F4F2", "#01387B", "#FFCC33", "#8C979D", "#D7CAAB", "#F1B3C0"]], float)
SKIP = {(3, 4), (4, 5), (3, 5), (1, 2)}
z = np.load(a[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(int)
bx = [float(t) for t in a[a.index("--box") + 1].split(",")] if "--box" in a else None
lo, hi = V.min(0), V.max(0)
if bx: lo, hi = np.array(bx[::2]), np.array(bx[1::2])
c = (lo + hi) / 2; R = float(np.linalg.norm(hi - lo) / 2) * 0.86; ppm = 11.0 if not bx else min(60.0, 2000 / R / 2)
E = RD.EmbreeIds(V, F); pts = []; lens = []; prs = []; vw = []
views = [(y, e) for e in (0, 30, -25, 65) for y in range(0, 360, 45 if e in (30, -25) else 30 if e == 0 else 90)]
for vi, (y, e) in enumerate(views):
    print("view", y, e, flush=True); ids, fr = RD.ortho(E, None, RD.view_dir(y, e), c, R, R, ppm); ok = ids >= 0; f = np.clip(ids, 0, None); H, W = ids.shape
    xs = (np.arange(W) + 0.5) / ppm - R; ys = R - (np.arange(H) + 0.5) / ppm; gx, gy = np.meshgrid(xs, ys)
    P = c + gx[..., None] * fr["s"] + gy[..., None] * fr["u"]; T0 = V[F[f, 0]]; nf = np.cross(V[F[f, 1]] - T0, V[F[f, 2]] - T0)
    den = nf @ fr["d"]; den = np.where(np.abs(den) < 1e-12, 1e-12, den); t = np.where(ok, ((T0 - P) * nf).sum(-1) / den, 60.0); t = np.clip(t, -200, 200)
    P3 = P + t[..., None] * fr["d"]
    # deviation from the local plane: second differences over 0.35 mm in 4 directions
    k = max(2, int(0.45 * ppm)); dev = np.zeros_like(t); ts = ndi.gaussian_filter(t, 0.06 * ppm)
    for dy, dx in ((0, k), (k, 0), (k, k), (k, -k)):
        dev = np.maximum(dev, np.abs(np.roll(ts, (dy, dx), (0, 1)) + np.roll(ts, (-dy, -dx), (0, 1)) - 2 * ts))
    dev = ndi.maximum_filter(dev, size=2 * int(0.2 * ppm) + 1)
    sl = np.hypot(*np.gradient(ts)) * ppm; lab = np.where(ok, L[f], -1)
    for ax in (0, 1):
        l2 = np.roll(lab, -1, ax); b = (lab != l2) & (lab >= 0) & (l2 >= 0) & (dev < 0.05) & (sl < 1.2); b[-1] = 0; b[:, -1] = 0
        yy, xx = np.nonzero(b); p, q = lab[yy, xx], l2[yy, xx]; lo_, hi_ = np.minimum(p, q), np.maximum(p, q)
        keep = np.array([(i, j) not in SKIP for i, j in zip(lo_, hi_)], bool) if len(yy) else np.zeros(0, bool)
        pts.append(P3[yy[keep], xx[keep]]); prs.append(lo_[keep] * 10 + hi_[keep]); vw.append(np.full(keep.sum(), vi))
pts = np.vstack(pts); prs = np.concatenate(prs); vw = np.concatenate(vw)
if bx: k = ((pts >= lo) & (pts <= hi)).all(1); pts, prs, vw = pts[k], prs[k], vw[k]
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
res = []
for pr in np.unique(prs):
    i = np.flatnonzero(prs == pr); vx = np.unique(np.floor(pts[i] / 0.1).astype(int), axis=0, return_inverse=True); cell = (vx[0] + 0.5) * 0.1; inv = vx[1].ravel()
    from scipy.spatial import cKDTree
    pa = cKDTree(cell).query_pairs(0.45, output_type="ndarray"); n = len(cell)
    cc = connected_components(coo_matrix((np.ones(len(pa)), (pa[:, 0], pa[:, 1])), shape=(n, n)), directed=False)[1]
    for j in range(cc.max() + 1):
        m = cc == j; ext = np.linalg.norm(np.ptp(cell[m], 0)); 
        if ext < MIN: continue
        best = np.bincount(vw[i][m[inv]], minlength=len(views)).argmax(); res.append((float(ext), pr, cell[m].mean(0), int(best), int(m.sum())))
res.sort(key=lambda r: -r[0]); print(len(res), "flat colour edges >=", MIN, "mm")
tiles = []
for n, (ext, pr, p, best, cnt) in enumerate(res[:60]):
    print(f"{n:2d} {ext:5.1f} mm  {pr // 10}|{pr % 10}  at {p.round(1).tolist()}  view {views[best]}")
    r = max(2.5, ext * 0.75); pp = 300 / 2 / r; ids, fr = RD.ortho(E, None, RD.view_dir(*views[best]), p, r, r, pp); ok = ids >= 0; f = np.clip(ids, 0, None)
    nn = np.cross(V[F[f, 1]] - V[F[f, 0]], V[F[f, 2]] - V[F[f, 0]]); nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-12)
    ld = -fr["d"] + 0.4 * fr["u"] + 0.3 * fr["s"]; ld /= np.linalg.norm(ld); sh = np.clip(np.abs(nn @ ld), 0, 1) ** 1.5 * 0.75 + 0.25
    im = np.full(ids.shape + (3,), 255.0); im[ok] = PAL[L[f[ok]]] * sh[ok, None]; cl = np.full(ids.shape + (3,), 255.0); cl[ok] = 215 * sh[ok, None]
    t = np.hstack([im, cl]).astype(np.uint8)[:300, :600].copy(); t = cv2.resize(t, (600, 300)); cv2.putText(t, f"{n}: {ext:.1f}mm", (5, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 0, 0), 2); tiles.append(t)
for s in range(0, len(tiles), 15):
    g = tiles[s:s + 15]; g += [np.full((300, 600, 3), 255, np.uint8)] * (15 - len(g)); cv2.imwrite(str(out / f"flat_{s // 15}.jpg"), np.vstack([np.hstack(g[i:i + 3]) for i in range(0, 15, 3)])[..., ::-1])
