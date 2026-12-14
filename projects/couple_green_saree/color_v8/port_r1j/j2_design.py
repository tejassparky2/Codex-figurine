"""r1j step 2: the brow outline in each brow's height map (work/maps_<name>.npz), C1/C5:
  1. inner marker = the pad core (relief > CORE_FRAC x plateau, inside the r1h brow grown GROW mm, largest piece);
  2. outer marker = beyond the core + OUTER mm, hair, eye protect, the glasses frame (groom), background;
  3. min-cut on the crease = watershed of the crease map between the two markers: the outline runs on the crease
     ridge at the pad's foot (the closed foot ring), not on a height threshold;
  4. the outline smoothed along its arc length (Gaussian SIG mm, closed contour) = the designed line where the crease
     is weak; pixels of the eye protect / frame are never inside.
Writes work/B_<name>.npy (bool, map pixels), work/design_<name>.png (height | relief | crease: r1h red, r1j cyan) and
work/design.json (length / mean / max width / area per brow, r1h vs r1j).  usage: j2_design.py [name ...]"""
import sys, json
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import j_common as jc
from j_common import hmap, h1

P = jc.PPM
# per brow knobs (mm / fractions); defaults first
DEF = dict(core=0.45, grow=0.30, outer=0.45, sig=0.40, frame_pad=0.0, ridge=1.0, core_er=0.06)
KN = {"groom_R": {}, "groom_L": {}, "bride_R": {}, "bride_L": {}}
import os as _os, json as _js   # PORT: v8 groom old brow = a thin strip on the frame bar -> per-brow knobs from env
for _k, _v in _js.loads(_os.environ.get("PORT_KN", "{}")).items(): KN[_k].update(_v)


def smooth_mask(B, sig_mm):
    cn, _ = cv2.findContours(B.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cn, key=len)[:, 0, :].astype(float)
    k = sig_mm * P
    cs = np.stack([ndi.gaussian_filter1d(c[:, i], k, mode="wrap") for i in range(2)], 1)
    out = np.zeros(B.shape, np.uint8)
    cv2.fillPoly(out, [np.round(cs * 8).astype(np.int32)], 1, shift=3)
    return out.astype(bool)


def design(name, kn):
    d = np.load(jc.WORK / f"maps_{name}.npz")
    H, rel, cr, brow, prot, hair, frame = d["H"], d["rel"], d["cr"], d["brow"], d["prot"], d["hair"], d["frame"]
    pl = float(d["pl"])
    ok = np.isfinite(H)
    allow = ndi.binary_dilation(brow, iterations=max(1, int(kn["grow"] * P))) & ok & ~prot & ~hair & ~frame
    core = (np.nan_to_num(rel, nan=-9) > kn["core"] * pl) & allow
    lb, k = ndi.label(core)
    core = lb == 1 + int(np.argmax(ndi.sum(brow, lb, range(1, k + 1))))
    # the core must stay INSIDE the foot crease: a core that crosses the ridge floods down its outer slope (groom L
    # top lump: core at 0.45 x plateau reached the crease on the steep wall)
    core &= cr < kn["ridge"]
    core = ndi.binary_opening(core, iterations=int(0.08 * P))
    core = ndi.binary_erosion(core, iterations=max(1, int(kn["core_er"] * P)))
    lb, k = ndi.label(core); core = lb == 1 + int(np.argmax(ndi.sum(core, lb, range(1, k + 1))))
    mk = np.zeros(H.shape, np.int32)
    out = ~ndi.binary_dilation(core, iterations=int(kn["outer"] * P)) | ~ok | prot | hair
    if frame.any():
        out |= ndi.binary_dilation(frame, iterations=max(0, int(kn["frame_pad"] * P))) if kn["frame_pad"] > 0 else frame
    mk[out] = 1; mk[core & ~out] = 2
    W = watershed(cr, mk) == 2
    W = ndi.binary_fill_holes(W)
    lb, k = ndi.label(W); W = lb == 1 + int(np.argmax(ndi.sum(W, lb, range(1, k + 1))))
    B = smooth_mask(W, kn["sig"]) & ok & ~prot & ~frame
    lb, k = ndi.label(B); B = lb == 1 + int(np.argmax(ndi.sum(B, lb, range(1, k + 1))))
    return B, W, core, d


def stats(B):
    ys, xs = np.nonzero(B)
    Pt = np.c_[xs, ys].astype(float); mu = Pt.mean(0); U = np.linalg.svd(Pt - mu, full_matrices=False)[2]
    t = (Pt - mu) @ U[0]; ln = (t.max() - t.min()) / P
    perp = (Pt - mu) @ U[1]
    nb = max(4, int(ln / 0.25)); s = (t - t.min()) / max(t.max() - t.min(), 1e-9); bins = np.minimum((s * nb).astype(int), nb - 1)
    wp = [float((perp[bins == i].max() - perp[bins == i].min()) / P) if (bins == i).sum() > 3 else 0.0 for i in range(nb)]
    area = B.sum() / P ** 2
    return dict(length_mm=round(float(ln), 2), area_mm2=round(float(area), 3), mean_width_mm=round(float(area / ln), 3),
                max_width_mm=round(max(wp), 3), width_profile=[round(w, 2) for w in wp])


if __name__ == "__main__":
    names = sys.argv[1:] or list(KN)
    js = jc.WORK / "design.json"
    rep = json.load(open(js)) if js.exists() else {}
    for name in names:
        kn = dict(DEF, **KN[name])
        B, W, core, d = design(name, kn)
        np.save(jc.WORK / f"B_{name}.npy", B)
        rep[name] = dict(knobs=kn, r1h=stats(d["brow"]), r1j=stats(B),
                         r1h_minus_r1j_mm2=round(float((d["brow"] & ~B).sum()) / P ** 2, 3),
                         r1j_minus_r1h_mm2=round(float((B & ~d["brow"]).sum()) / P ** 2, 3))
        print(name, {k: rep[name][k] for k in ("r1h", "r1j")}, flush=True)
        pl = float(d["pl"])
        ims = [hmap.vis(d["H"]), hmap.vis(d["rel"], -0.1, max(pl, 0.3) * 1.3), hmap.vis(d["cr"], 0, 4)]
        for im in ims:
            hmap.contour(im, d["brow"], (0, 0, 255)); hmap.contour(im, core, (0, 160, 0)); hmap.contour(im, B, (255, 255, 0))
            hmap.contour(im, d["frame"], (0, 200, 200)); hmap.contour(im, d["prot"], (255, 120, 0))
        # crop to the brow +- 1.5 mm and upscale x2 for reading
        ys, xs = np.nonzero(d["brow"] | B); m = int(1.5 * P)
        y0, y1, x0, x1 = max(ys.min() - m, 0), ys.max() + m, max(xs.min() - m, 0), xs.max() + m
        cv2.imwrite(str(jc.WORK / f"design_{name}.png"),
                    cv2.resize(np.concatenate([im[y0:y1, x0:x1] for im in ims], 0), None, fx=1.5, fy=1.5))
    json.dump(rep, open(js, "w"), indent=1)
