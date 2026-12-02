"""How a pair of glasses is held: one measure for any mesh (r3, 70th before/after).
Rim mask from a REFERENCE mesh where the rims still stand free (first hit frame colour, solid exit < 3 mm, air behind);
on the TEST mesh, per rim pixel: joined = the solid behind the rim front runs > JOIN mm into the head.
Reports: rim width/depth/cross-section along the centre line (reference and test), stand-off, % of centre line joined,
longest free span, join root thickness.  usage: frame_measure.py tag ref.npz test.npz label cx cy cz dx dy dz HW HH"""
import sys
import numpy as np
from scipy import ndimage
from skimage.morphology import skeletonize
from PIL import Image
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\projects\family_70th_birthday\color\glasses_fuse")
import raycam
PX, JOIN = 0.05, 4.0


def load(p):
    z = np.load(p); return z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int)


def three(sc, L, org, d):
    def cast(o):
        res = sc.run(o.astype(np.float32), np.repeat(np.asarray(d, np.float32)[None], len(o), 0), output=1)
        return res["geomID"] >= 0, res["tfar"].astype(float), res["primID"].astype(np.int64)
    h1, t1, p1 = cast(org)
    h2, t2, _ = cast(org + d * (t1 + 1e-3)[:, None])
    h3, t3, p3 = cast(org + d * (t1 + t2 + 2e-3)[:, None])
    return h1, t1, L[np.maximum(p1, 0)], np.where(h1 & h2, t2, np.inf), np.where(h1 & h2 & h3, t3, np.inf)


def measure(tag, ref, test, FL, cen, d, HW, HH, out=None):
    d = np.asarray(d, float); d /= np.linalg.norm(d)
    up = np.array([0, 0, 1.0]) - d[2] * d; up /= np.linalg.norm(up); r = np.cross(d, up)
    W, Hh = int(2 * HW / PX), int(2 * HH / PX)
    gx, gy = np.meshgrid((np.arange(W) + 0.5) * PX - HW, HH - (np.arange(Hh) + 0.5) * PX)
    org = np.asarray(cen, float)[None] + gx.reshape(-1, 1) * r + gy.reshape(-1, 1) * up - d * 60
    Vr, Fr, Lr = load(ref)
    h1, t1, l1, ex, gp = three(raycam.scene_of(Vr, Fr), Lr, org, d)
    M = (h1 & (l1 == FL) & (ex < 3.0) & (gp > 0.15)).reshape(Hh, W)
    T1 = t1.reshape(Hh, W)
    M &= np.abs(T1 - np.median(T1[M])) < 4
    lab, n = ndimage.label(M); sz = ndimage.sum(M, lab, range(1, n + 1)) * PX * PX
    M = np.isin(lab, 1 + np.flatnonzero(sz > 8.0))
    # drop the arms' front ends: keep what lies within the bounding hull of the lens holes + 2.5 mm
    lens = ndimage.binary_fill_holes(M) & ~M
    ll, nl = ndimage.label(lens); ls = ndimage.sum(lens, ll, range(1, nl + 1)) * PX * PX
    lens = np.isin(ll, 1 + np.flatnonzero(ls > 20))
    M &= ndimage.distance_transform_edt(~lens) * PX < 3.0
    EXr, GPr = ex.reshape(Hh, W), gp.reshape(Hh, W)
    sk = skeletonize(M)
    wid = 2 * ndimage.distance_transform_edt(M) * PX
    k = int(0.5 / PX)
    def loc(a, f=np.nanmedian):
        b = np.where(M & np.isfinite(a), a, np.nan)
        return ndimage.generic_filter(b, f, size=2 * k + 1, mode="constant", cval=np.nan) if False else b
    ys, xs = np.nonzero(sk)
    # per centre-line point: width there, median depth of rim pixels within 0.5 mm
    Mi = np.argwhere(M)
    from scipy.spatial import cKDTree
    tr = cKDTree(Mi * PX)
    nb = tr.query_ball_point(np.c_[ys, xs] * PX, 0.5)
    dep = np.array([np.median(EXr[Mi[i, 0], Mi[i, 1]]) for i in nb])
    gap = np.array([np.median(GPr[Mi[i, 0], Mi[i, 1]][np.isfinite(GPr[Mi[i, 0], Mi[i, 1]])]) if len(i) else np.nan for i in nb])
    w = wid[ys, xs]
    sec = w * dep
    print(f"== {tag}: rims face-on {M.sum() * PX * PX:.0f} mm2, centre line {sk.sum() * PX:.0f} mm")
    print(f"   REFERENCE rim: width min/5%/median {np.min(w):.2f}/{np.percentile(w, 5):.2f}/{np.median(w):.2f} mm; depth "
          f"5%/median {np.percentile(dep, 5):.2f}/{np.median(dep):.2f} mm; cross-section min/5%/median "
          f"{sec.min():.2f}/{np.percentile(sec, 5):.2f}/{np.median(sec):.2f} mm2; air gap behind 10%/median/90% "
          f"{np.nanpercentile(gap, 10):.1f}/{np.nanmedian(gap):.1f}/{np.nanpercentile(gap, 90):.1f} mm")
    Vt, Ft, Lt = load(test)
    h1, t1, l1, ex, gp = three(raycam.scene_of(Vt, Ft), Lt, org, d)
    EX = ex.reshape(Hh, W); Tt = t1.reshape(Hh, W)
    # widened rim on the test mesh: frame colour first, front within 1 mm of the reference front nearby
    idx = tuple(ndimage.distance_transform_edt(~M, return_distances=False, return_indices=True))
    near = ndimage.distance_transform_edt(~M) * PX < 0.6
    Mt = (h1 & (l1 == FL)).reshape(Hh, W) & near & (np.abs(Tt - T1[idx]) < 1.0)
    J = Mt & (EX > JOIN)
    nbt = cKDTree(np.argwhere(Mt) * PX)
    Mti = np.argwhere(Mt)
    q = nbt.query_ball_point(np.c_[ys, xs] * PX, 0.9)
    jfrac = np.array([J[Mti[i, 0], Mti[i, 1]].mean() if len(i) else 0 for i in q])
    joined = jfrac > 0.25
    skj = np.zeros_like(sk); skj[ys, xs] = joined
    free = sk & ~skj
    lf, nf = ndimage.label(free, structure=np.ones((3, 3)))
    runs = np.sort(ndimage.sum(free, lf, range(1, nf + 1)) * PX)[::-1] if nf else np.array([0.0])
    dept = np.array([np.median(np.minimum(EX[Mti[i, 0], Mti[i, 1]], 8)) if len(i) else np.nan for i in q])
    wt = 2 * ndimage.distance_transform_edt(Mt)[ys, xs] * PX
    fs = (wt * dept)[~joined]
    print(f"   TEST: rim face-on {Mt.sum() * PX * PX:.0f} mm2; pixels solid into the head {J.sum() / max(1, Mt.sum()) * 100:.0f} %; "
          f"centre line joined {joined.mean() * 100:.0f} %; free spans (mm): {np.round(runs[:6], 1).tolist()}")
    if len(fs):
        print(f"   TEST free stretches: width 5%/median {np.percentile(wt[~joined], 5):.2f}/{np.median(wt[~joined]):.2f}, depth "
              f"5%/median {np.nanpercentile(dept[~joined], 5):.2f}/{np.nanmedian(dept[~joined]):.2f}, cross-section "
              f"min/5%/median {np.nanmin(fs):.2f}/{np.nanpercentile(fs, 5):.2f}/{np.nanmedian(fs):.2f} mm2")
    if out:
        im = np.full(M.shape + (3,), 235, np.uint8)
        im[Mt] = (90, 90, 90); im[J] = (60, 160, 60)
        im[ndimage.binary_dilation(free, iterations=2)] = (230, 30, 30)
        y0, y1 = np.nonzero(Mt.any(1))[0][[0, -1]]; x0, x1 = np.nonzero(Mt.any(0))[0][[0, -1]]
        Image.fromarray(im[max(0, y0 - 20):y1 + 20, max(0, x0 - 20):x1 + 20]).save(out)
    return dict(M=M, Mt=Mt, J=J, sk=sk, joined=skj, gx=gx, gy=gy, r=r, up=up, d=d)


if __name__ == "__main__":
    a = sys.argv
    measure(a[1], a[2], a[3], int(a[4]), list(map(float, a[5:8])), list(map(float, a[8:11])), float(a[11]), float(a[12]),
            out=f"fm_{a[1]}.png")
