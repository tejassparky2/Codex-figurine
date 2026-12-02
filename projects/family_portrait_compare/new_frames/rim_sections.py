"""True rim cross-sections of a glasses build: along the centre line of the designed face-on outline (Mw), cut across
the rim (perpendicular to the centre line, through the full depth) and sum the solid there.  Skips 2.5 mm at the outer
ends (the arm stub is behind them) and skeleton spurs.  usage: python rim_sections.py vox_<name>.npz masks2_<name>.npz
"""
import sys
import numpy as np
from scipy import ndimage
from skimage.morphology import skeletonize


def sections(vox, masks):
    q = np.load(vox); m = np.load(masks)
    keep, gx, gy = q["keep"], q["gx"], q["gy"]
    VX = float(gx[1] - gx[0])
    PX, HW, HH = float(m["px"]), float(m["hw"]), float(m["hh"])
    Mw = q["Mw"]
    th = keep.sum(2) * VX                                  # solid depth per column (x, y)
    Hh, W = Mw.shape
    fx = (np.arange(W) + 0.5) * PX - HW
    fy = HH - (np.arange(Hh) + 0.5) * PX
    # column depth on the image grid
    ci = np.clip(np.round((fx - gx[0]) / VX).astype(int), 0, len(gx) - 1)
    ri = np.clip(np.round((fy - gy[0]) / VX).astype(int), 0, len(gy) - 1)
    TH = th[ci[None, :], ri[:, None]]
    TH = np.minimum(TH, 8.0)
    xs = fx[Mw.any(0)]
    inner = Mw & (np.abs(fx[None, :] - 0.5 * (xs.min() + xs.max())) < 0.5 * (xs.max() - xs.min()) - 2.5)
    sk = skeletonize(Mw) & inner
    nb = ndimage.convolve(sk.astype(int), np.ones((3, 3)), mode="constant") - 1
    ends = sk & (nb <= 1)
    dend = ndimage.distance_transform_edt(~ends) * PX
    pts = np.argwhere(sk & (dend > 1.0))
    allsk = np.argwhere(sk)
    out = []
    for (r0, c0) in pts:
        near = allsk[np.abs(allsk - [r0, c0]).max(1) <= int(0.6 / PX)]
        if len(near) < 3:
            continue
        cov = np.cov((near - near.mean(0)).T)
        w, v = np.linalg.eigh(cov)
        tan = v[:, 1]; nrm = np.array([-tan[1], tan[0]])
        s = np.arange(-4.0, 4.0 + 1e-9, PX / 2) / PX
        rr = np.round(r0 + s * nrm[0]).astype(int); cc = np.round(c0 + s * nrm[1]).astype(int)
        ok = (rr >= 0) & (rr < Hh) & (cc >= 0) & (cc < W)
        inside = np.zeros(len(s), bool); inside[ok] = Mw[rr[ok], cc[ok]]
        mid = len(s) // 2
        if not inside[mid]:
            continue
        a = mid
        while a > 0 and inside[a - 1]:
            a -= 1
        b = mid
        while b < len(s) - 1 and inside[b + 1]:
            b += 1
        seg = TH[rr[a:b + 1], cc[a:b + 1]]
        width = (b - a + 1) * PX / 2
        out.append((fx[c0], fy[r0], width, float(seg.min()), float(seg.sum() * PX / 2)))
    return np.array(out)


if __name__ == "__main__":
    S = sections(sys.argv[1], sys.argv[2])
    k = np.argsort(S[:, 4])
    print(f"{sys.argv[1]}: section min {S[k[0], 4]:.2f} mm2, 5 % {np.percentile(S[:, 4], 5):.2f}, median "
          f"{np.median(S[:, 4]):.2f}; width 5 % {np.percentile(S[:, 2], 5):.2f}; depth min {S[:, 3].min():.2f}, "
          f"5 % {np.percentile(S[:, 3], 5):.2f}, median {np.median(S[:, 3]):.2f} mm")
    for i in k[:4]:
        print("   at x %.1f y %.1f: width %.2f, depth min %.2f, section %.2f mm2" % tuple(S[i]))
