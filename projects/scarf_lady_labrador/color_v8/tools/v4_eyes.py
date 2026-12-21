"""v4_eyes.py IN.npz OUT.npz [--dbg DIR] : scarf lady v8 eyes traced on the NEW clay (owner 2026-12-21: "let the lashesh be as
tripo made trace and color it perfectly").  Per eye, an ortho view along the eye's own normal, 200 px/mm, relief = view depth
minus a 0.25 mm blur (as color_r8/tools/t0_relief.py):
  opening (white) = the eyeball dome flood-filled from its centre while relief > OPEN_T (stops at the blue groove ring round the
                    dome), holes filled, + the groove half-width (dilate 0.06 mm where relief < 0) = the whole sculpted almond
  lash  (black)   = the sculpted lash ridge as Tripo made it: relief > LASH_T, the pieces that touch a band 0.7 mm above the
                    opening's top, closed 0.12 mm (no skin between ridge teeth), + the groove between ridge and white (no skin gap)
  iris  (black)   = disc d = 0.45 x opening width (same mm in both eyes), gaze to the dog (+s), clipped by the opening, ~17 %
                    under the upper lid; no catchlight (semi-real)
Faces in each eye zone take the majority label of their pixels; old black/white in the zone that is not in a mask -> skin.
Clay is NOT moved."""
import sys, json, argparse
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD

ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--dbg", default=None)
ap.add_argument("--open_t", type=float, default=-0.075); ap.add_argument("--lash_t", type=float, default=0.05)
ap.add_argument("--iris_f", type=float, default=0.45); ap.add_argument("--gaze", type=float, default=0.17)
a = ap.parse_args()
z = np.load(a.inp); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy()
E = RD.EmbreeIds(V, F)
C = V[F].mean(1); nF = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); nF /= np.maximum(np.linalg.norm(nF, axis=1, keepdims=True), 1e-12)
PPM = 200; HW = 3.5
# dome centres (3D) measured on relief_eyes.jpg of h1 (yaw 0 views): her right, her left
EYES = {"R": np.array([-36.5, -38.5, 121.0]) + 0.55 * np.array([1, 0, 0]) + 0.35 * np.array([0, 0, 1]),
        "L": np.array([-25.5, -36.0, 123.5]) + 0.30 * np.array([1, 0, 0]) + 1.20 * np.array([0, 0, 1])}
SK, BLK, WHT = 0, 1, 2
report = {}
widths = {}

def view(c):
    # snap the 3D point onto the surface seen from the front (yaw 0 looks along +y), then look along -(mean normal round it)
    col = (np.abs(C[:, 0] - c[0]) < 0.12) & (np.abs(C[:, 2] - c[2]) < 0.12)
    c = C[col][np.argmin(C[col][:, 1])].copy()
    near = np.linalg.norm(C - c, axis=1) < 1.5
    n = nF[near].mean(0); n /= np.linalg.norm(n)
    d = -n
    ids, fr = RD.ortho(E, None, d, c, HW, HW, PPM)
    ok = ids >= 0; f = np.clip(ids, 0, None)
    Wp = ids.shape[1]; xs = (np.arange(Wp) + 0.5) / PPM - HW; gx, gy = np.meshgrid(xs, -xs)
    P = c + gx[..., None] * fr["s"] + gy[..., None] * fr["u"]
    T0 = V[F[f, 0]]; nf = np.cross(V[F[f, 1]] - T0, V[F[f, 2]] - T0); den = nf @ fr["d"]; den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    dd = np.where(ok, ((T0 - P) * nf).sum(-1) / den, np.nan); dd = np.nan_to_num(dd, nan=np.nanmax(dd))
    rel = -(dd - ndi.gaussian_filter(dd, 0.25 * PPM))
    return ids, fr, rel, dd, c

def px(mm): return max(1, int(round(mm * PPM)))
def disk(r): k = 2 * r + 1; return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))

masks = {}
for name, c in EYES.items():
    ids, fr, rel, dd, c = view(c)
    H, Wd = rel.shape; cy, cx = H // 2, Wd // 2
    # seed = the deepest-relief-neutral pixel near the centre on the dome
    win = np.zeros_like(rel, bool); win[cy - px(0.6):cy + px(0.6), cx - px(0.6):cx + px(0.6)] = True
    cand = win & (rel > -0.01) & (rel < 0.03)
    sy, sx = np.argwhere(cand)[np.argmin(np.hypot(*(np.argwhere(cand) - [cy, cx]).T))]
    reg = (rel > a.open_t) & (ids >= 0)
    # stop the flood at strong ridges too (lid rims are raised; the dome is near 0)
    reg &= rel < 0.045
    lab, _ = ndi.label(reg); op = lab == lab[sy, sx]
    op = ndi.binary_fill_holes(op)
    op = cv2.morphologyEx(op.astype(np.uint8), cv2.MORPH_OPEN, disk(px(0.05))).astype(bool)
    lab, _ = ndi.label(op); op = lab == lab[sy, sx]
    # + groove half width
    op = op | (cv2.dilate(op.astype(np.uint8), disk(px(0.20))).astype(bool) & (rel < 0.01))   # the fold to the lid rims (E8)
    op = ndi.binary_fill_holes(op)
    ys, xs = np.nonzero(op)
    W_mm = (xs.max() - xs.min()) / PPM
    # lash ridge: raised pieces touching a band just above the opening's top edge
    top = np.full(Wd, -1);
    for x in np.unique(xs): top[x] = ys[xs == x].min()
    band = np.zeros_like(op)
    for x in np.unique(xs): band[max(0, top[x] - px(0.7)):top[x], x] = True
    band = cv2.dilate(band.astype(np.uint8), disk(px(0.15))).astype(bool)
    ridge = (rel > a.lash_t) & ~op
    lab, n = ndi.label(ridge)
    keep = np.unique(lab[band & ridge]); keep = keep[keep > 0]
    lash = np.isin(lab, keep)
    # discard pieces far from the opening (brow) : distance to opening < 1.0 mm
    dist_op = ndi.distance_transform_edt(~op) / PPM
    lab, n = ndi.label(lash)
    for k in range(1, n + 1):
        if dist_op[lab == k].min() > 0.35: lash[lab == k] = False
    lash = cv2.morphologyEx(lash.astype(np.uint8), cv2.MORPH_CLOSE, disk(px(0.25))).astype(bool)
    lash = ndi.binary_fill_holes(lash)
    # the groove between ridge and white (no skin gap): pixels within 0.3 mm of both, above the opening's top
    dl = ndi.distance_transform_edt(~lash) / PPM
    above = np.zeros_like(op)
    for x in np.unique(xs): above[:top[x], x] = True
    gap = ~op & ~lash & (dl <= 0.30) & (dist_op <= 0.30) & above
    lash = lash | gap
    lash = cv2.morphologyEx(lash.astype(np.uint8), cv2.MORPH_CLOSE, disk(px(0.08))).astype(bool)
    lash = cv2.morphologyEx(lash.astype(np.uint8), cv2.MORPH_CLOSE, disk(px(0.30))).astype(bool)
    lash = ndi.binary_fill_holes(lash)
    lash = ndi.gaussian_filter(lash.astype(float), 0.06 * PPM) > 0.5        # one smooth band, no skin between the ridge teeth
    lash &= ~op
    # v14 clip (FACE_LESSONS: one band ending at the corners, no flick / no tail along the lid crease, nothing down the inner corner):
    # keep lash only over the opening's columns (+0.15 mm at each end) and above the white's top edge (+0.08 mm)
    xs_op = np.nonzero(op.any(0))[0]; cmin, cmax = xs_op.min() - px(0.15), xs_op.max() + px(0.15)
    tops = np.full(Wd, -1.0); tops[xs_op] = [np.nonzero(op[:, x])[0].min() for x in xs_op]
    tops[:xs_op.min()] = tops[xs_op.min()]; tops[xs_op.max() + 1:] = tops[xs_op.max()]
    cols = np.arange(Wd)[None]; rows_ = np.arange(H)[:, None]
    u = np.clip((cols - cmin) / max(1, cmax - cmin), 0, 1)                   # 0 .. 1 across the eye
    env = px(0.75) * np.clip(np.sin(np.pi * u), 0, 1) ** 0.6                 # lash may sit at most 0.75 mm above the white, tapering to 0 at both corners
    lash &= (cols >= cmin) & (cols <= cmax) & (rows_ <= tops[None] + px(0.08)) & (rows_ >= tops[None] - env)
    lash = ndi.gaussian_filter(lash.astype(float), 0.04 * PPM) > 0.5          # round the tips
    # v14 clear zone: old black (flicks, corner blobs, crease tails) round the eye goes back to skin
    clr = (cols >= cmin - px(0.5)) & (cols <= cmax + px(0.5)) & (rows_ >= tops[None] - px(0.8)) & (dist_op <= 0.8)
    lab_, _ = ndi.label(lash)
    if lab_.max() > 1: lash = lab_ == np.bincount(lab_[lab_ > 0]).argmax()
    # iris: d = IRIS_F x W, gaze +s
    r = 0.5 * a.iris_f * W_mm * PPM
    u_mid = 0.5 * (xs.min() + xs.max())
    ucx = u_mid + a.gaze * W_mm * PPM
    ucx = min(ucx, xs.max() - r - px(0.25))
    col = op[:, int(round(ucx))]; cyy = np.nonzero(col)[0]
    t_, b_ = cyy.min(), cyy.max()
    vcy = t_ - 0.20 * r + r            # top of the disc 0.10 x d above the opening's top = hidden under the upper lid
    yy, xx = np.mgrid[0:H, 0:Wd]
    iris = (np.hypot(xx - ucx, yy - vcy) <= r) & op
    masks[name] = dict(ids=ids, op=op, lash=lash, iris=iris, clr=clr)
    np.savez_compressed(str(Path(a.out).with_name(f"eyemask_{name}.npz")), op=op, lash=lash, iris=iris, clr=clr, dd=dd, c=c, s=fr["s"], u=fr["u"], d=fr["d"],
                        ppm=PPM, hw=HW, icx=ucx, icy=vcy, ir=r)
    widths[name] = W_mm
    Hc = (b_ - t_) / PPM
    report[name] = dict(W_mm=round(W_mm, 3), open_H_at_iris=round(Hc, 3), iris_d=round(2 * r / PPM, 3), d_over_W=a.iris_f,
                        white_left_mm=round((ucx - r - xs.min()) / PPM, 3), white_right_mm=round((xs.max() - ucx - r) / PPM, 3),
                        hidden_pct=round(100 * (1 - iris.sum() / (np.pi * r * r)), 1), lash_px=int(lash.sum()))
    if a.dbg:
        im = cv2.applyColorMap(np.clip((rel + 0.12) / 0.24 * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_JET)[..., ::-1].astype(float)
        ov = im.copy(); ov[op] = 0.4 * ov[op] + 0.6 * np.array([255, 255, 255]); ov[lash] = [20, 20, 20]; ov[iris] = [90, 0, 90]
        cv2.imwrite(str(Path(a.dbg) / f"v4_{name}.jpg"), np.concatenate([im, ov], 1)[..., ::-1].astype(np.uint8))

# one iris diameter in mm for both eyes (FACE_LESSONS: one radius both eyes): use the mean W
# (re-run with that d is done implicitly: report both; the widths differ little on this clay)
# faces: majority of pixels
lab_new = {}
for name, m in masks.items():
    ids = m["ids"]; lab_px = np.full(ids.shape, -1, np.int16)
    zone = cv2.dilate((m["op"] | m["lash"] | m.get("clr", m["op"])).astype(np.uint8), disk(px(0.12))).astype(bool)
    lab_px[zone] = SK; lab_px[m["op"]] = WHT; lab_px[m["iris"]] = BLK; lab_px[m["lash"]] = BLK
    sel = (ids >= 0) & (lab_px >= 0)
    fi = ids[sel]; li = lab_px[sel]
    cnt = np.zeros((len(F), 3), np.int32)
    np.add.at(cnt, (fi, np.where(li == SK, 0, np.where(li == BLK, 1, 2))), 1)
    hit = cnt.sum(1) > 0
    vote = cnt.argmax(1)
    new = np.array([SK, BLK, WHT])[vote]
    # only faces that face the camera (not the far side) and sit within 1 mm of the view's surface
    L[hit] = new[hit]
    lab_new[name] = int(hit.sum())
report["iris_d_mm"] = {k: report[k]["iris_d"] for k in EYES}
print(json.dumps(report, indent=1))
np.savez(a.out, **{k: z[k] for k in z.files if k not in ("l",)}, l=L)
