"""Earring stems strengthened only where it does not change the look (coordinator 2026-12-14 18:05): material is
added in air voxels next to each stem; a voxel is free when the model hides it in all 13 views (yaw 0,+-35,+-60,
+-90,180 level; 0/+-90/180 from 25 deg below; 0 from 25 above); otherwise it spends pixels of each view in which it
would be seen, and each view's budget is BUDGET mm2 (default 0.06, the cap is 0.1 after meshing).  Voxels are added
shell by shell (distance from the stem), weakest z row first, so it fattens the thin neck only; no bar, no plate.
usage: ear_budget.py in.npz out.npz [BUDGET_MM2=0.06] [VX=0.03] [DMAX_MM=0.6]"""
import sys, math, json
from pathlib import Path
import numpy as np, cv2, manifold3d as mf
from scipy import ndimage
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "scripts"))
import fragile_fix as FX
src, dst = sys.argv[1], sys.argv[2]
BUDGETS = [float(t) for t in (sys.argv[3] if len(sys.argv) > 3 else "0.06").split(":")]
VX = float(sys.argv[4]) if len(sys.argv) > 4 else 0.03
DMAX = float(sys.argv[5]) if len(sys.argv) > 5 else 0.6
FX.VX = VX
import inspect, textwrap
_src = inspect.getsource(FX._union).replace('p.volume() > 0.02', 'p.volume() > 0.0005')
_ns = dict(FX.__dict__); exec(_src, _ns); UNION = _ns['_union']
z = dict(np.load(src)); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"]
extra = {k: np.asarray(v) for k, v in z.items() if k not in ("v", "f", "l") and np.asarray(v).shape[:1] == (len(F),)}
# stem band (ear_check.py): earring xy box and z band
EARS = {"earR": ([6.75, 9.81], [5.14, 11.9], [166.77, 168.17]), "earL": ([24.38, 27.69], [3.01, 9.7], [166.74, 167.94])}
VIEWS = [(y, 0) for y in (0, 35, -35, 60, -60, 90, -90, 180)] + [(0, -25), (90, -25), (-90, -25), (180, -25), (0, 25)]
def basis(yaw, el):
    a, e = math.radians(yaw), math.radians(el)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])
    r = np.cross(d, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, d)
    return d, r, u
M = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32)))
sc = FX.scene_of(V, F)
fills, rep = [], {}
for nm, (xr, yr, zr) in EARS.items():
    pad = DMAX + 0.1
    lo = np.array([xr[0] - pad, yr[0] - pad, zr[0]]); hi = np.array([xr[1] + pad, yr[1] + pad, zr[1]])
    n = np.ceil((hi - lo) / VX).astype(int)
    xs, ys, zs = [lo[i] + (np.arange(n[i]) + 0.5) * VX for i in range(3)]
    inside = np.zeros(n, bool)
    for k, h in enumerate(zs):
        img = np.zeros((n[1], n[0]), np.uint8)
        for poly in M.slice(float(h)).to_polygons():
            p = np.asarray(poly)
            if len(p) < 3: continue
            q = np.round(np.c_[(p[:, 0] - lo[0]) / VX - 0.5, (p[:, 1] - lo[1]) / VX - 0.5] * 16).astype(np.int32)
            m = np.zeros_like(img); cv2.fillPoly(m, [q], 1, lineType=cv2.LINE_8, shift=4); img ^= m
        inside[:, :, k] = img.T.astype(bool)
    # the earring's own solid = components of inside within the xy box (not the ear / hair)
    inb = np.zeros(n, bool)
    ix = (xs >= xr[0]) & (xs <= xr[1]); iy = (ys >= yr[0]) & (ys <= yr[1])
    inb[np.ix_(ix, iy, np.ones(n[2], bool))] = True
    # the stem = per-slice free pieces whose bounds lie in the earring's xy box +-0.3 (ear_check.py's section)
    stem = np.zeros(n, bool)
    bx0, bx1 = (xr[0] - 0.3 - lo[0]) / VX, (xr[1] + 0.3 - lo[0]) / VX
    by0, by1 = (yr[0] - 0.3 - lo[1]) / VX, (yr[1] + 0.3 - lo[1]) / VX
    for k in range(n[2]):
        lab2, n2 = ndimage.label(inside[:, :, k])
        for s_ in ndimage.find_objects(lab2):
            pass
        objs = ndimage.find_objects(lab2)
        for i, sl in enumerate(objs):
            if sl is None: continue
            if sl[0].start >= bx0 and sl[0].stop <= bx1 and sl[1].start >= by0 and sl[1].stop <= by1:
                stem[:, :, k] |= lab2 == i + 1
    sec0 = stem.sum((0, 1)) * VX * VX
    dist = ndimage.distance_transform_edt(~stem) * VX
    cand = (~inside) & (dist <= DMAX) & (dist > 0)
    ci = np.argwhere(cand); P = lo + (ci + 0.5) * VX
    vis = np.zeros((len(ci), len(VIEWS)), bool); pix = []
    for j, (yw, el) in enumerate(VIEWS):
        d, r, u = basis(yw, el)
        res = sc.run(P.astype(np.float32), np.repeat((-d).astype(np.float32)[None], len(P), 0), output=1)
        vis[:, j] = res["geomID"] < 0
        pix.append(np.c_[np.floor(P @ r / VX), np.floor(P @ u / VX)].astype(np.int64))
    BUDGET = BUDGETS[0] if nm == "earR" or len(BUDGETS) == 1 else BUDGETS[1]
    cap = int(BUDGET / VX / VX)
    accmap = np.zeros(n, bool)
    used = [set() for _ in VIEWS]
    acc = np.zeros(len(ci), bool)
    dsh = np.round(dist[cand] / VX).astype(int)
    zrow = ci[:, 2]
    sec = sec0.copy()
    live = sec0 > 0                      # rows where the stem hangs free (ear_check counts only those)
    def try_add(i):
        js = np.flatnonzero(vis[i])
        for j in js:
            key = (pix[j][i, 0], pix[j][i, 1])
            if key not in used[j] and len(used[j]) >= cap: return False
        for j in js: used[j].add((pix[j][i, 0], pix[j][i, 1]))
        acc[i] = True; accmap[tuple(ci[i])] = True; sec[zrow[i]] += VX * VX; return True
    # free (hidden) voxels first, everywhere
    for i in np.flatnonzero(~vis.any(1)): try_add(i)
    # then always feed the weakest live row, nearest shell first, until that row cannot grow
    byrow = {k: list(np.flatnonzero(zrow == k)[np.argsort(dsh[zrow == k], kind="stable")]) for k in np.flatnonzero(live)}
    stuck = set()
    while True:
        rows = [k for k in byrow if k not in stuck]
        if not rows: break
        k = min(rows, key=lambda r: sec[r])
        grown = False
        for t, i in enumerate(byrow[k]):
            if acc[i]: continue
            c = ci[i]; okc = False
            for dd in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
                q = c + np.array(dd)
                if (q < 0).any() or (q >= n).any(): continue
                if stem[tuple(q)] or accmap[tuple(q)]: okc = True; break
            if not okc: continue
            if try_add(i):
                grown = True; del byrow[k][t]; break
        if grown: continue
        if not grown: stuck.add(k)
    fill = np.zeros(n, bool); fill[tuple(ci[acc].T)] = True
    labf, nf = ndimage.label(fill | stem)
    good = np.unique(labf[stem]); fill &= np.isin(labf, good[good > 0])
    sec1 = (stem | fill).sum((0, 1)) * VX * VX
    band = (zs >= zr[0] + 0.1) & (zs <= zr[1] - 0.1)
    free = int((acc & ~vis.any(1)).sum())
    lv = band & (sec0 > 0)
    rep[nm] = dict(stem_min_before=round(float(sec0[lv].min()), 3), stem_min_after_vox=round(float(sec1[lv].min()), 3), min_z=round(float(zs[lv][np.argmin(sec1[lv])]), 2),
                   added_mm3=round(float(fill.sum() * VX ** 3), 3), free_voxels=free,
                   view_pixels_mm2={f"{v[0]},{v[1]}": round(len(s) * VX * VX, 3) for v, s in zip(VIEWS, used)})
    print(nm, json.dumps(rep[nm]), flush=True)
    if fill.sum() >= 10:
        Wv, ff = FX._mesh_fill(fill | (stem & ndimage.binary_dilation(fill, iterations=2)), lo + 0.5 * VX,
                               (np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])), sigma=0.5)
        fills.append(Wv); fills.append(ff)
for i in range(0, len(fills), 2):
    V, F, L, extra = UNION(V, F, L, extra, fills[i], fills[i + 1], 3, print)
out = {"v": V.astype(z["v"].dtype), "f": F.astype(z["f"].dtype), "l": L.astype(z["l"].dtype)}
out.update(extra)
np.savez(dst, **out)
json.dump(rep, open(dst + ".json", "w"), indent=1)
print("wrote", dst, len(F))
