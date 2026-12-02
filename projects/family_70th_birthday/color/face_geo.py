"""Family 70th: the face design LOCKED TO THE SCULPT (owner 2026-12-01: "lock colors to its object"; leaks circled on
every head: hairlines, brows, eyes, moustache, specs, teeth, collars).

face_design.py traced every feature from the texture labels, so the design inherited the texture's ragged edges, lost
a spec rim the texture painted skin (boy) and drew grandpa's moustache narrower than the sculpted one.  The sculpt
itself is clean: seen from the front (exact embree depth, 40 px/mm) the frames are complete raised rings, the brows,
moustache and lash spikes are raised shapes, the hairline is a step.  So, per head (windows reach down to the collars):
  frame     top-hat(2.5 mm) > 0.8 mm in the glasses box (complete rims), hinge knobs from top-hat(5 mm) beside the lenses
  brows     top-hat(4 mm) > TB in the brow box, the main raised pieces, holes filled, smoothed
  moustache top-hat(5 mm) > 0.3 mm round grandpa's moustache
  lashes    sculpted lash spikes (top-hat(1.2 mm) > 0.12 mm) round the upper lid -> black, closed into one lash
  all edges watershed on the depth gradient from markers 0.5 mm inside every colour region: each boundary moves onto
            the nearest sculpted edge, fingers and specks narrower than 1 mm (texture jaggies) dissolve; features keep
            their cores; the Pixar eye drawing is fixed
  collars   grandpa: no black above the belt but his buttons (art: plain blue shirt)
in:  views/face_cls_tex.npy (face_design.py output, kept), views/face_ids.npy, printable.npz, person.npy, labels_final.npy
out: views/face_cls.npy (whole_model.py votes it), ../renders/face_geo_<name>.png (sculpt + design edges | design)
"""
import sys
from pathlib import Path

import numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from PIL import Image
from scipy import ndimage as ndi
from skimage.filters import apply_hysteresis_threshold
from skimage.segmentation import watershed

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import eyes_pixar as E  # noqa: E402
import face_design as FD  # noqa: E402
import mouth_geo as MG  # noqa: E402

SKIN, BLACK, WHITE, LBLUE, SILVER, BROWN, RED, GOLD, TAN, PINK = range(10)
PPM = FD.PPM
NAMES = FD.NAMES
WIN = {0: (-86.0, -42.0, 78.0, 149.5), 1: (-43.0, -4.0, 70.0, 133.0), 2: (-6.0, 32.0, 90.0, 151.0),
       3: (-6.0, 23.0, 50.0, 83.5), 4: (41.0, 82.0, 88.0, 138.5), 5: (29.0, 61.0, 52.0, 98.5)}
HAIR = {0: SILVER, 1: SILVER, 2: BLACK, 3: BLACK, 4: BLACK, 5: BLACK}
TB = 0.25          # brow relief (top-hat 2.5 mm), mm
R_GEN = 1.0        # mm: general boundaries may move this far onto a sculpted crease
R_SNAP = 0.5       # mm: boundaries may move this far onto a sculpted edge; thinner texture fingers dissolve
PAL = np.array([[222, 164, 133], [20, 20, 20], [244, 244, 242], [127, 178, 229], [160, 160, 160], [59, 34, 22],
                [200, 32, 44], [217, 165, 32], [196, 154, 108], [240, 140, 170]], np.uint8)


def mm(v):
    return max(int(round(v * PPM)), 1)


def disk(r_mm):
    r = mm(r_mm); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return (yy ** 2 + xx ** 2) <= r * r


def dil(m, r_mm):
    return ndi.distance_transform_edt(~m) <= r_mm * PPM


def ero(m, r_mm):
    return ndi.distance_transform_edt(m) > r_mm * PPM


def bclose(m, r_mm):
    return ero(dil(m, r_mm), r_mm)


def bopen(m, r_mm):
    return dil(ero(m, r_mm), r_mm)


def tophat(hgt, size_mm, f=4):
    """height above the surface a round brush of diameter size_mm can reach from behind (grey opening with a disk,
    at PPM/f px/mm on block minima so it stays below the surface, then resampled): no square-window seams."""
    h, w = hgt.shape
    hp = np.pad(hgt, ((0, (-h) % f), (0, (-w) % f)), mode="edge")
    lo = hp.reshape(hp.shape[0] // f, f, hp.shape[1] // f, f).min(axis=(1, 3))
    r = max(int(round(size_mm / 2 * PPM / f)), 1)
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    op = ndi.grey_opening(lo, footprint=(yy ** 2 + xx ** 2) <= r * r)
    up = ndi.zoom(op, f, order=1)[:h, :w]
    return hgt - np.minimum(up, hgt)


def front_depth(scene, x0, x1, z0, z1):
    nr, nc = mm(z1 - z0), mm(x1 - x0)
    xs = x0 + (np.arange(nc) + 0.5) / PPM
    zs = z1 - (np.arange(nr) + 0.5) / PPM
    X, Z = np.meshgrid(xs, zs)
    org = np.stack([X.ravel(), np.full(X.size, -300.0), Z.ravel()], 1).astype(np.float32)
    d = np.tile(np.array([0, 1, 0], np.float32), (len(org), 1))
    r = scene.run(org, d, output=1)
    Y = np.where(r["primID"] >= 0, -300.0 + r["tfar"], np.nan).reshape(nr, nc)
    return Y


def keep_big(m, min_mm2):
    lbl, n = ndi.label(m)
    if not n:
        return m
    s = ndi.sum(m, lbl, range(1, n + 1)) / PPM ** 2
    return np.isin(lbl, 1 + np.flatnonzero(s >= min_mm2))


def refit_brow(brow, XX, ZZ, bb):
    """cap-bust recipe (customer-approved): a brow is one smooth shape - cubic centre line along its main axis,
    quadratic half-thickness, ends tapered over 0.35 mm."""
    px, pz = XX[brow], ZZ[brow]
    if len(px) < 200:
        return brow
    mx, mz = px.mean(), pz.mean()
    ev, evec = np.linalg.eigh(np.cov(np.c_[px - mx, pz - mz].T))
    a = evec[:, 1] * (1 if evec[0, 1] > 0 else -1); nr = np.array([-a[1], a[0]])
    u = (px - mx) * a[0] + (pz - mz) * a[1]; v = (px - mx) * nr[0] + (pz - mz) * nr[1]
    bins = np.round(u / 0.1).astype(int); ub, top, bot = [], [], []
    for k in np.unique(bins):
        sb = bins == k
        if sb.sum() >= 6:
            ub.append(k * 0.1); top.append(np.percentile(v[sb], 96)); bot.append(np.percentile(v[sb], 4))
    if len(ub) < 6:
        return brow
    ub, top, bot = map(np.array, (ub, top, bot)); u0, u1 = ub.min() + 0.1, ub.max() - 0.1
    cc = np.polyfit(ub, (top + bot) / 2, 3); tt = np.polyfit(ub, np.clip((top - bot) / 2, 0.1, None), 2)
    U = (XX - mx) * a[0] + (ZZ - mz) * a[1]; Vv = (XX - mx) * nr[0] + (ZZ - mz) * nr[1]
    th = np.clip(np.polyval(tt, U), 0.12, 1.4) * np.sqrt(np.clip(np.minimum(U - u0, u1 - U) / 0.35, 0, 1))
    return bb & (np.abs(Vv - np.polyval(cc, U)) < th) & (U > u0) & (U < u1)


def snap(cls, R, elev, feat, fixed, r_mm):
    """watershed: markers = pixels > r_mm from any other colour (features: their own eroded core), unknown (-1) and
    the band are flooded; the boundary lands on the highest ridge in the band: a sculpted crease (elev) when there is
    one, else the SMOOTHED old boundary (prior ridge), so texture jaggies never come back."""
    known = R & (cls >= 0)
    if not known.any():
        return cls
    idx = ndi.distance_transform_edt(~known, return_distances=False, return_indices=True)
    cf = cls[idx[0], idx[1]]
    edges = (ndi.maximum_filter(cf, 3) != ndi.minimum_filter(cf, 3)) & R
    dist = ndi.distance_transform_edt(~edges)
    rmap = np.where(dil(feat, 1.5), 0.25, r_mm) * PPM            # next to sculpt features: small band (skin strips)
    mk = known & (dist > rmap)
    lbl, n = ndi.label(feat & known)
    if n:
        mx = ndi.maximum(dist, lbl, np.arange(1, n + 1))
        thr = np.r_[0, np.minimum(r_mm * PPM, 0.45 * mx)]
        mk |= feat & known & (dist >= thr[lbl]) & (lbl > 0)
    mk |= fixed & known
    # prior ridge: where the two strongest smoothed memberships tie
    norm = ndi.gaussian_filter(known.astype(np.float32), 0.35 * PPM)
    m1 = np.zeros(cls.shape, np.float32); m2 = np.zeros(cls.shape, np.float32)
    for k in np.unique(cls[known]):
        f = ndi.gaussian_filter((cls == k).astype(np.float32), 0.35 * PPM) / np.maximum(norm, 1e-6)
        m2 = np.maximum(m2, np.minimum(m1, f)); m1 = np.maximum(m1, f)
    prior = 0.35 * (1.0 - np.clip(m1 - m2, 0, 1)) ** 3
    markers = np.where(mk, cls + 1, 0).astype(np.int32)
    out = watershed(elev + prior, markers, mask=R) - 1
    out[fixed & known] = cls[fixed & known]
    return np.where(R, out, cls).astype(np.int16)


def aa(cls, R, fixed, sigma_mm=0.08):
    """anti-alias: one-hot Gaussian per colour inside R (features and the eye drawing kept)."""
    out = cls.copy()
    best = np.full(cls.shape, -1.0)
    norm = ndi.gaussian_filter(R.astype(np.float32), sigma_mm * PPM)
    for k in np.unique(cls[R & (cls >= 0)]):
        f = ndi.gaussian_filter((R & (cls == k)).astype(np.float32), sigma_mm * PPM) / np.maximum(norm, 1e-6)
        b = R & (f > best)
        best[b] = f[b]; out[b] = k
    out[fixed] = cls[fixed]
    return out


if __name__ == "__main__":
    z = np.load(H / "printable.npz"); V, F = z["v"].astype(float), z["f"].astype(np.int64)
    lab = np.load(H / "labels_final.npy").astype(int)
    person = np.load(H / "person.npy").astype(int)
    src = H / "views" / "face_cls_tex.npy"
    if not src.exists():
        np.save(src, np.load(H / "views" / "face_cls.npy"))
    D0 = np.load(src).astype(np.int16)
    J = np.load(H / "views" / "face_ids.npy")
    D = D0.copy()
    Hh, Ww = J.shape
    eye = np.load(H / "views" / "eye_cls.npy")
    off = int(round((FD.FZ1 - 125.0) * PPM))
    E2 = np.full((Hh, Ww), -1, np.int16)
    E2[off:off + eye.shape[0], :eye.shape[1]] = eye[:Hh - off, :Ww]
    scene = rtcs.EmbreeScene(); TriangleMesh(scene, V[F].astype(np.float32))
    e1 = V[F[:, 1]] - V[F[:, 0]]; e2 = V[F[:, 2]] - V[F[:, 0]]
    nrm = np.cross(e1, e2); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    which = [int(a) for a in sys.argv[1:]] or list(WIN)
    for p in which:
        x0, x1, z0, z1 = WIN[p]
        r0, c0 = int(round((FD.FZ1 - z1) * PPM)), int(round((x0 - FD.FX0) * PPM))
        Y = front_depth(scene, x0, x1, z0, z1)
        nr, nc = Y.shape
        sl = (slice(r0, r0 + nr), slice(c0, c0 + nc))
        Jw = J[sl]; ok = Jw >= 0; Jc = np.maximum(Jw, 0)
        Pw = np.where(ok, person[Jc], -1)
        Lw = np.where(ok, lab[Jc], -1)
        Dw = D0[sl].copy()
        Ew = E2[sl]
        hgt = np.where(np.isnan(Y), np.nan, -Y)
        fill = ndi.distance_transform_edt(np.isnan(hgt), return_distances=False, return_indices=True)
        hgt = hgt[fill[0], fill[1]].astype(np.float32)
        g = ndi.gaussian_filter(hgt, 0.1 * PPM)
        lap = ndi.laplace(g) * PPM ** 2
        okk = ~np.isnan(Y)
        v99 = np.percentile(lap[okk & (lap > 0)], [50, 90, 99])
        elev = np.tanh(np.maximum(lap, 0) / max(v99[1], 1e-6)).astype(np.float32)
        print(f"  crease strength p50/p90/p99 {v99.round(2)} per mm", flush=True)
        T1, T25, T4, T5 = tophat(hgt, 1.2), tophat(hgt, 2.5), tophat(hgt, 4.0), tophat(hgt, 5.0)
        xs = x0 + (np.arange(nc) + 0.5) / PPM
        zs = z1 - (np.arange(nr) + 0.5) / PPM
        XX, ZZ = np.meshgrid(xs, zs)
        out_all = Dw.copy()
        for q in np.unique(Pw[Pw >= 0]):
            Rq = Pw == q
            if q != p:                       # another person's own window wins there (the boy's window covers mom's mouth)
                qx0, qx1, qz0, qz1 = WIN[q]
                Rq &= ~((XX > qx0) & (XX < qx1) & (ZZ > qz0) & (ZZ < qz1))
            if Rq.sum() < 2 * PPM ** 2:
                continue
            # base: the face design where it exists, the smoothed labels elsewhere (collars)
            cls = np.where(Dw >= 0, Dw, -1).astype(np.int16)
            miss = Rq & (cls < 0)
            if miss.any():
                norm = ndi.gaussian_filter(Rq.astype(np.float32), 0.2 * PPM)
                best = np.full(Rq.shape, -1.0)
                for k in np.unique(Lw[Rq]):
                    f = ndi.gaussian_filter((Rq & (Lw == k)).astype(np.float32), 0.2 * PPM) / np.maximum(norm, 1e-6)
                    b = miss & (f > best)
                    best[b] = f[b]; cls[b] = k
            cls = np.where(Rq, cls, -1).astype(np.int16)
            if q in (0, 1):                                    # grandparents: no white above the clothes but the eyes
                cls[Rq & (cls == WHITE) & (Ew < 0)] = -1
            feat = np.zeros(Rq.shape, bool)
            fixed = np.zeros(Rq.shape, bool)
            frame = np.zeros(Rq.shape, bool)
            if q == p:
                eyes = [(nm, ex, ez, hx, hz) for nm, (ex, ez), (hx, hz), _ in E.EYES if nm.startswith(NAMES[p])]
                hair_mass = keep_big(Rq & (cls == HAIR[p]), 60.0)
                browz = np.zeros(Rq.shape, bool)
                for nm, ex, ez, hx, hz in eyes:
                    browz |= (np.abs(XX - ex) < hx + 1.3) & (ZZ > ez + hz - 0.5) & (ZZ < ez + hz + 5.8)
                lens = np.zeros(Rq.shape, bool)
                # ---- specs: the raised frame
                if p in FD.GLASSES:
                    (gx0, gx1, gz0, gz1), fc = FD.GLASSES[p]
                    box = Rq & (XX > gx0) & (XX < gx1) & (ZZ > gz0) & (ZZ < gz1)
                    texfc = box & (cls == fc)
                    strong = box & (T25 > 0.8)
                    weak = box & (T25 > 0.45) & (dil(texfc, 0.6) | strong)   # grow only along the drawn frame
                    ring = bclose(apply_hysteresis_threshold(np.where(weak, T25, 0), 0.45, 0.8), 0.25) & box
                    lbr, nr_ = ndi.label(ring)
                    keep = []
                    for k in range(1, nr_ + 1):                      # rims enclose the lens openings; brows, nose don't
                        ck = lbr == k
                        if (ndi.binary_fill_holes(ck) & ~ck).sum() / PPM ** 2 >= 8.0:
                            keep.append(k)
                    rims = np.isin(lbr, keep)
                    touch = np.unique(lbr[dil(rims, 0.2) & (lbr > 0)])
                    ring = np.isin(lbr, touch[touch > 0]) if len(keep) else ring
                    holes = ndi.binary_fill_holes(ring) & ~ring
                    lbh, nh = ndi.label(holes)
                    trim = np.zeros(Rq.shape, bool)
                    for k in range(1, nh + 1):                        # nothing above / below a lens is frame
                        hk = lbh == k
                        if hk.sum() / PPM ** 2 < 8.0:
                            continue
                        cx = np.flatnonzero(hk.any(0)); zk = ZZ[hk]
                        inx = (XX >= XX[0, cx.min()]) & (XX <= XX[0, cx.max()])
                        trim |= inx & ((ZZ > zk.max() + 2.2) | (ZZ < zk.min() - 2.2))
                    if nh >= 2:                                       # between the lenses only the bridge (upper half)
                        hs = ndi.sum(holes, lbh, range(1, nh + 1))
                        two = 1 + np.argsort(hs)[-2:]
                        ext = []
                        for k in two:
                            cx = np.flatnonzero((lbh == k).any(0)); zk = ZZ[lbh == k]
                            ext.append((XX[0, cx.min()], XX[0, cx.max()], (zk.min() + zk.max()) / 2))
                        ext.sort()
                        zc = (ext[0][2] + ext[1][2]) / 2
                        trim |= (XX > ext[0][1]) & (XX < ext[1][0]) & (ZZ < zc) & ~dil(holes, 1.5)   # nose, not rims
                    ring &= ~trim
                    # hinge knobs: compact raised pieces right at the outer ends of the front frame
                    hc = np.flatnonzero(holes.any(0))
                    hinge = np.zeros(Rq.shape, bool)
                    if len(hc):
                        side = np.zeros(Rq.shape, bool)
                        side[:, :hc.min()] = True; side[:, hc.max():] = True
                        zr = ZZ[ring]
                        hinge = box & side & ~holes & (T5 > 1.2) & dil(ring, 1.2) & ~browz &                             (ZZ > zr.min()) & (ZZ < zr.max())
                        lbh2, nh2 = ndi.label(hinge)
                        if nh2:
                            s2 = ndi.sum(hinge, lbh2, range(1, nh2 + 1)) / PPM ** 2
                            tch = np.unique(lbh2[dil(ring, 0.1) & (lbh2 > 0)])
                            hinge = np.isin(lbh2, np.intersect1d(1 + np.flatnonzero(s2 <= 15.0), tch))
                    frame = FD.smooth_mask(bopen(ring | hinge, 0.3), 0.05) & Rq & ~trim   # no thin danglers (nose pads)
                    frame = keep_big(frame, 1.0)                                         # nor detached bits
                    lens = holes & ~frame
                    rel = box & (cls == fc) & ~frame & ~browz & (Ew < 0)
                    cls[rel] = SKIN                                   # texture-dark at the rims: skin (sculpt decides)
                    cls[frame] = fc
                    feat |= frame
                    print(f"  frame: {nr_} raised pieces, {len(keep)} rim pieces, {nh} openings, frame "
                          f"{frame.sum() / PPM ** 2:.1f} mm2, hinges {hinge.sum() / PPM ** 2:.1f} mm2", flush=True)
                # ---- brows
                for nm, ex, ez, hx, hz in eyes:
                    bb = Rq & (np.abs(XX - ex) < hx + 1.3) & (ZZ > ez + hz - 0.5) & (ZZ < ez + hz + 5.8) & ~frame
                    tex = bb & (cls == BLACK) & ~hair_mass
                    near = dil(tex, 1.5) & bb
                    cand = near & (T25 > TB) & ~hair_mass & (Ew < 0) & ~dil(frame, 0.6)
                    cand = bopen(cand, 0.15)
                    lb, n = ndi.label(cand)
                    if not n and not tex.any():
                        continue
                    keep = np.unique(lb[dil(tex, 0.3) & (lb > 0)]) if n else np.zeros(0, int)
                    brow = np.isin(lb, keep[keep > 0])
                    brow = ndi.binary_fill_holes(bclose(brow, 0.3))
                    brow = FD.smooth_mask(brow, 0.12) & bb
                    if brow.sum() < 0.5 * tex.sum():                  # sculpt brow not found: the drawn one, smoothed
                        brow = FD.smooth_mask(ndi.binary_fill_holes(bclose(keep_big(tex, 1.0), 0.3)), 0.15) & bb
                    else:                                              # the whole sculpted brow, down to its base
                        grow = dil(brow, 0.5) & bb & (T25 > 0.10) & ~hair_mass & (Ew < 0) & ~dil(frame, 0.4)
                        brow = FD.smooth_mask(ndi.binary_fill_holes(brow | grow), 0.1) & bb
                    brow = refit_brow(brow, XX, ZZ, bb & ~hair_mass)              # one smooth designed shape
                    old = bb & (cls == BLACK) & ~hair_mass & ~brow
                    cls[old] = SKIN
                    cls[brow] = BLACK
                    feat |= brow
                    print(f"  {nm}: brow {brow.sum() / PPM ** 2:.1f} mm2 (texture brow pixels released "
                          f"{old.sum() / PPM ** 2:.1f} mm2)", flush=True)
                # ---- moustache (grandpa)
                if p == 0:
                    mo = Rq & (cls == SILVER) & ~hair_mass & (ZZ < 112)
                    mo = keep_big(mo, 5.0)
                    if mo.any():
                        topz = np.where(mo, ZZ, -1e9).max(0)
                        topz = ndi.maximum_filter1d(topz, mm(1.0))
                        zone = dil(mo, 3.0) & Rq & (ZZ < topz[None, :] + 0.4)
                        cand = keep_big(zone & (T5 > 0.3), 5.0)
                        lb, n = ndi.label(cand)
                        keep = np.unique(lb[mo & (lb > 0)])
                        must = np.isin(lb, keep[keep > 0])
                        must = ndi.binary_fill_holes(bclose(must, 0.3))
                        must = FD.smooth_mask(must | mo, 0.12) & zone              # the sculpt only adds
                        cls[zone & (cls == SILVER) & ~must] = SKIN
                        cls[must] = SILVER
                        feat |= must
                        print(f"  moustache {must.sum() / PPM ** 2:.1f} mm2 (texture {mo.sum() / PPM ** 2:.1f})")
                # ---- lash spikes: sculpted lashes round the upper lid -> black
                for nm, ex, ez, hx, hz in eyes:
                    outer = (XX < ex - 0.5 * hx) if nm.endswith("_R") else (XX > ex + 0.5 * hx)
                    eb = Rq & (np.abs(XX - ex) < hx + 2.0) & (ZZ < ez + hz + 0.8) & ~frame & ~browz &                         ((ZZ > ez - 0.55 * hz) | (outer & (ZZ > ez - 0.6 * hz)))
                    if lens.any():
                        eb &= lens                                     # spec wearers: lashes live inside the lens
                    inner = (np.abs(XX - ex) / (hx * 0.92)) ** 2 + (np.abs(ZZ - ez) / (hz * 0.92)) ** 2 < 1
                    # sculpted lash spikes and the raised upper-lid ridge (the Pixar upper lash sits on it)
                    sp = eb & (Ew == BLACK) & ~inner          # only the drawn lash (sculpted spikes read as clumps)
                    sp = keep_big(bclose(sp, 0.15), 0.12)
                    lash = ndi.binary_fill_holes(bclose(sp | (eb & (Ew == BLACK)), 0.6))
                    lash = FD.smooth_mask(lash, 0.12) & eb & (Ew != WHITE)      # one solid lash, never on the white
                    lbl_, nl_ = ndi.label(lash)                                   # loose spikes away from the lash -> skin
                    if nl_:
                        sl_ = ndi.sum(lash, lbl_, range(1, nl_ + 1)) / PPM ** 2
                        tch = np.unique(lbl_[dil(eb & (Ew == BLACK), 0.3) & (lbl_ > 0)])
                        lash = np.isin(lbl_, np.union1d(tch[tch > 0], 1 + np.flatnonzero(sl_ >= 1.0)))
                    cls[eb & ~lash & ~inner & (cls == BLACK) & (Ew != BLACK)] = SKIN
                    lash &= ~(inner & (Ew >= 0) & (Ew != BLACK))
                    cls[lash] = BLACK
                    feat |= lash
                # ---- mouths from the sculpt: whole teeth rows (dad, mom), black smile lines (grandma, girl, boy)
                B15 = tophat(-hgt, 1.5)
                if p in MG.MOUTHBOX:
                    tt0 = Rq & (cls == WHITE) & (Ew < 0)
                    teeth_s, line_s = MG.mouth(p, XX, ZZ, B15, Rq, tt0)
                    if teeth_s is not None:
                        mb = Rq & (XX > MG.MOUTHBOX[p][0]) & (XX < MG.MOUTHBOX[p][1]) & (ZZ > MG.MOUTHBOX[p][2])                             & (ZZ < MG.MOUTHBOX[p][3])
                        cls[mb & (cls == WHITE) & ~teeth_s & (Ew < 0)] = SKIN
                        cls[teeth_s] = WHITE
                        feat |= teeth_s
                        print(f"  teeth from the sculpt {teeth_s.sum() / PPM ** 2:.1f} mm2 (texture {tt0.sum() / PPM ** 2:.1f})")
                    if p not in MG.OPEN:                       # never black in a closed mouth (no smile creases)
                        mbx = MG.MOUTHBOX[p]
                        cls[Rq & (cls == BLACK) & (XX > mbx[0]) & (XX < mbx[1]) & (ZZ > mbx[2]) & (ZZ < mbx[3])
                            & (Ew < 0) & ~dil(frame, 0.4)] = SKIN      # grandma's lower lens rim sits in her mouth box
                    if line_s is not None:
                        cls[line_s] = BLACK
                        feat |= line_s
                        print(f"  smile line {line_s.sum() / PPM ** 2:.1f} mm2")
                # ---- teeth: smooth solid shapes
                if p in FD.MOUTH and not (p in MG.MOUTHBOX and p in MG.OPEN):
                    t = Rq & (cls == WHITE) & (Ew < 0)
                    t = keep_big(ndi.binary_fill_holes(bclose(t, 0.3)), 0.5)
                    t = FD.smooth_mask(t, 0.15) & Rq
                    cls[Rq & (cls == WHITE) & (Ew < 0) & ~t] = SKIN
                    cls[t] = WHITE
                    feat |= t
                # ---- grandpa's shirt: no black above the belt but the buttons
                if p == 0:
                    blk = Rq & (cls == BLACK) & (ZZ < 104) & ~frame & ~feat
                    lb, n = ndi.label(blk)
                    if n:
                        s = ndi.sum(blk, lb, range(1, n + 1)) / PPM ** 2
                        btn = np.isin(lb, 1 + np.flatnonzero(s < 2.5)) & (ZZ < 92)
                        cls[blk & ~btn] = -1
                        feat |= btn
                        print(f"  grandpa collar: black released {(blk & ~btn).sum() / PPM ** 2:.1f} mm2, "
                              f"buttons kept {btn.sum() / PPM ** 2:.1f} mm2")
                # the Pixar eye drawing is fixed (never over a rim, never over a lash)
                draw = Rq & (Ew >= 0) & ~frame
                if lens.any():                                         # spec wearers: the eye stays inside the lens
                    out_l = draw & ~lens
                    cls[out_l & (cls == Ew)] = -1
                    draw &= lens
                fixed = draw & ~(cls == BLACK) | (draw & (Ew == BLACK))
                if lens.any():                                         # a lash touching a rim reads as a blob: keep 0.3 mm clear
                    nearrim = dil(frame, 0.3) & ~frame & (Ew == BLACK) & ~((np.abs(XX) < 1e9) & False)
                    for nm, ex, ez, hx, hz in eyes:
                        iris = ((XX - ex) / (hx * 0.75)) ** 2 + ((ZZ - ez) / (hz * 0.9)) ** 2 < 1
                        nearrim &= ~iris
                    cls[nearrim] = SKIN
                    fixed &= ~nearrim
                cls[fixed] = Ew[fixed]
            for k in np.unique(cls[Rq & (cls >= 0)]):                  # loose specks (not sculpt features) -> refilled
                m_ = Rq & (cls == k) & ~feat & ~fixed
                lb_, n_ = ndi.label(m_)
                if n_:
                    s_ = ndi.sum(m_, lb_, range(1, n_ + 1)) / PPM ** 2
                    cls[np.isin(lb_, 1 + np.flatnonzero(s_ < 0.8))] = -1
            cls = snap(cls, Rq, elev, feat, fixed, R_GEN)
            if q == p:                                           # sculpted LOCK TIPS: raised ribbons hanging from the hair
                hm0 = Rq & (cls == HAIR[p])
                ztop = max(ez for _n, _x, ez, _h, _z in eyes) + 2.5
                rib = Rq & (cls == SKIN) & (T25 > 0.30) & ~browz & (Ew < 0) & ~feat & (ZZ > ztop) & dil(hm0, 3.0)
                lbr_, nr2 = ndi.label(rib)
                if nr2:
                    tch = np.unique(lbr_[dil(hm0, 0.15) & (lbr_ > 0)])
                    sz2 = ndi.sum(rib, lbr_, range(1, nr2 + 1)) / PPM ** 2
                    ok2 = [k for k in tch if k > 0 and sz2[k - 1] < 12.0]
                    tips = FD.smooth_mask(np.isin(lbr_, ok2), 0.08) & Rq & (cls == SKIN)
                    cls[tips] = HAIR[p]
                    if tips.any():
                        print(f"  sculpted lock tips -> hair {tips.sum() / PPM ** 2:.1f} mm2 ({len(ok2)} pieces)")
            if q == p:                                           # hairline: narrow skin notches between locks -> hair
                hm = Rq & (cls == HAIR[p])
                notch = bclose(hm, 1.6 if p == 5 else 0.6) & Rq & (cls == SKIN) & ~browz & (Ew < 0) & ~feat                     & (ZZ > max(ez for _n, _x, ez, _h, _z in eyes) + 2.0)      # the boy's fringe: gaps between locks
                cls[notch] = HAIR[p]
                if notch.any():
                    print(f"  hairline notches filled {notch.sum() / PPM ** 2:.1f} mm2")
            if q == p and p in FD.MOUTH and p not in MG.OPEN:                       # teeth: one band (a sculpted gap must not split it)
                mx0, mx1, mz0, mz1 = FD.MOUTH[p]
                mb = Rq & (XX > mx0) & (XX < mx1) & (ZZ > mz0) & (ZZ < mz1)
                tw = ndi.binary_fill_holes(bclose(mb & (cls == WHITE), 0.5)) & mb
                cls[tw] = WHITE
            cls = aa(cls, Rq, fixed | (feat & (cls >= 0) & ndi.binary_erosion(feat, iterations=1)))
            out_all = np.where(Rq, cls, out_all)
        D[sl] = np.where(Pw >= 0, out_all, D[sl])
        # check sheet: shaded sculpt with the new design's edges | new design
        nn = nrm[Jc]
        light = np.array([-0.35, -0.8, 0.5]); light /= np.linalg.norm(light)
        sh = (np.clip(nn @ light, 0, 1) * 0.85 + 0.15) * 255
        a = np.where(ok, sh, 255).astype(np.uint8)
        img1 = np.stack([a, a, a], -1)
        dd = D[sl]
        ed = (ndi.maximum_filter(dd, 3) != ndi.minimum_filter(dd, 3)) & ok
        img1[ed] = [230, 30, 30]
        img2 = np.full(dd.shape + (3,), 255, np.uint8); img2[dd >= 0] = PAL[dd[dd >= 0]]
        im = Image.fromarray(np.concatenate([img1, img2], 1))
        im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
        im.save(H.parent / "renders" / f"face_geo_{NAMES[p]}.png")
        print(f"{NAMES[p]}: done", flush=True)
    np.save(H / "views" / "face_cls.npy", D)
    print("wrote views/face_cls.npy")
