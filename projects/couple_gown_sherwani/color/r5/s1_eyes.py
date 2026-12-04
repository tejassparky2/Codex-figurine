"""Stage 1: eyes redrawn from the sculpt. Opening = eyeball exposed between the lids (sphere fit), black iris =
circle centred on the sculpted pupil, radius = half the mean opening height of the two eyes (same both sides),
white catchlight upper right, even lash stroke along the upper lid. Cut into the mesh along the exact outlines."""
import json, sys, numpy as np
from scipy import ndimage as ndi
import geo, cut
PPM = 40; HALF = 8.0
S, K, Wh = geo.SKIN, geo.BLACK, geo.WHITE
ZONE = 2.8
IRIS_K = getattr(geo, "IRIS_K", 0.46)   # iris radius / opening height (family r15 0.46; couple art: iris diameter ~ opening height)
INNER_GAP = 0.55       # white left between the iris and the inner corner, mm (round 14: none)
OUTER_GAP = 0.25


def samp(img, a, b):
    x = (a + HALF) * PPM - 0.5; y = (HALF - b) * PPM - 0.5
    return ndi.map_coordinates(img, [y, x], order=1, mode="nearest")


def _sd(nm):
    O = np.load(f"maps/trace_{nm}.npz")["O"]
    rc = getattr(geo, "O_CLOSE", 0.0)       # couple: the iris-rim lip of the sculpt notches the traced opening -> close notches
    if rc > 0:
        r_ = int(rc * PPM); yk, xk = np.mgrid[-r_:r_ + 1, -r_:r_ + 1]
        O = ndi.binary_closing(np.pad(O, r_ + 1), structure=(yk ** 2 + xk ** 2) <= r_ * r_)[r_ + 1:-r_ - 1, r_ + 1:-r_ - 1]
    if getattr(geo, "O_HULL", False):       # couple: a wide lid bump under the bride L iris survives the closing -> convex hull
        from skimage.morphology import convex_hull_image
        O = convex_hull_image(O)
    sd = ndi.distance_transform_edt(~O) - ndi.distance_transform_edt(O)
    return ndi.gaussian_filter(sd.astype(np.float32), 2.0), np.array(ndi.center_of_mass(O))


def design(nm):
    """opening = mean of this eye's traced outline and the mirrored outline of the other eye (same size both sides)."""
    z = np.load(f"maps/trace_{nm}.npz")
    other = nm[:-1] + ("L" if nm.endswith("R") else "R")
    sd, cm = _sd(nm); sd2, cm2 = _sd(other)
    sd2 = sd2[:, ::-1]; cm2 = np.array([cm2[0], sd.shape[1] - 1 - cm2[1]])
    sd2 = ndi.shift(sd2, cm - cm2, order=1, mode="nearest")
    if not getattr(geo, "MIRROR", True):     # couple: turned heads, the two eyes differ in this view -> own outline only
        sd2 = sd
    dev = np.abs(sd - sd2)[np.abs(sd) < 1].max() / PPM / 2
    sd = (sd + sd2) / 2 / PPM                                           # mm, + outside
    O = sd < 0
    ys, xs = np.nonzero(O)
    iL, iR = xs.argmin(), xs.argmax()
    cl = ((xs[iL] + .5) / PPM - HALF, HALF - (ys[xs == xs[iL]].mean() + .5) / PPM)
    cr = ((xs[iR] + .5) / PPM - HALF, HALF - (ys[xs == xs[iR]].mean() + .5) / PPM)
    oh = (ys.max() - ys.min() + 1) / PPM; ow = (xs.max() - xs.min() + 1) / PPM
    return dict(sd=sd, Hm=z["Hm"], cl=cl, cr=cr, oh=oh, ow=ow, O=O, dev=float(dev), area=float(O.sum() / PPM ** 2))


def lash_sd(D, lw, side):
    """lash = even band along the upper lid + the sculpted lash teeth that grow out of it (thin ridges, top-hat)."""
    import cv2
    W = D["O"].shape[0]; yy, xx = np.mgrid[0:W, 0:W]; a = (xx + .5) / PPM - HALF; b = HALF - (yy + .5) / PPM
    d = D["sd"]; (a0, b0), (a1, b1) = D["cl"], D["cr"]
    line = b - (b0 + (b1 - b0) * (a - a0) / (a1 - a0))
    tap = np.clip(np.minimum(a - a0, a1 - a) / 1.0, 0, 1) ** 0.6
    band = (d > -0.05) & (lw * tap - d > 0) & (line > 0)
    Hm = D["Hm"].astype(np.float32); k = int(0.8 * PPM) | 1
    th = cv2.morphologyEx(Hm, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    amid = (a0 + a1) / 2; outer = side * (a - amid) > -0.2 * (a1 - a0)
    comb = (th > 0.05) & (d > 0.3) & (d < 2.4) & (line > -0.6) & outer
    comb = ndi.binary_opening(comb, iterations=2)
    lb, n = ndi.label(comb | band); keep = np.unique(lb[band]); L = np.isin(lb, keep[keep > 0])
    # one clean stroke: the teeth are joined into a solid wing (closing 0.45 mm), thin spikes dropped, edge smoothed
    rr = int(0.45 * PPM); yk, xk = np.mgrid[-rr:rr + 1, -rr:rr + 1]; disk = (yk ** 2 + xk ** 2) <= rr * rr
    L = ndi.binary_closing(L, structure=disk) & (d > -0.05)
    r2 = int(0.22 * PPM); yk, xk = np.mgrid[-r2:r2 + 1, -r2:r2 + 1]; disk2 = (yk ** 2 + xk ** 2) <= r2 * r2
    L = ndi.binary_opening(L, structure=disk2) | band
    L = (ndi.gaussian_filter(L.astype(np.float32), 0.15 * PPM) > 0.5) & (d > -0.05)
    sd = ndi.distance_transform_edt(~L) - ndi.distance_transform_edt(L)
    return ndi.gaussian_filter(sd.astype(np.float32), 0.8) / PPM, float((L & ~band).sum() / PPM ** 2)


def classify(D, a, b, R, ic, lw):
    d = samp(D["sd"], a, b)
    (a0, b0), (a1, b1) = D["cl"], D["cr"]
    line = b - (b0 + (b1 - b0) * (a - a0) / (a1 - a0))
    tap = np.clip(np.minimum(a - a0, a1 - a) / 1.0, 0, 1) ** 0.6
    g = -samp(D["lash"], a, b)
    fi = np.hypot(a - ic[0], b - ic[1]) - R
    dc = (ic[0] + getattr(geo, "CATCH_X", 1) * 0.40 * R, ic[1] + 0.40 * R)     # couple: CATCH_X -1 = upper LEFT like the art
    fd = np.hypot(a - dc[0], b - dc[1]) - 0.30 * R
    cls = np.full(len(a), S, np.int16)
    cls[(d > 0) & (g > 0)] = K
    cls[d <= 0] = Wh
    cls[(d <= 0) & (fi < 0)] = K
    cls[(d <= 0) & (fi < 0) & (fd < 0)] = Wh
    return [d, g, fi, fd], cls


def run(V, F, L, par, per, prot, keep):
    fr = json.load(open("eye_frames.json")); pup = json.load(open("pupil.json"))
    Ds = {nm: design(nm) for nm, _ in geo.EYES}
    rep = {}
    for i in range(0, len(geo.EYES), 2):
        pair = [geo.EYES[i][0], geo.EYES[i + 1][0]]; p = geo.NAMES.index(pair[0].split("_")[0])
        kid = geo.NAMES[p] in ("girl", "boy")
        R = IRIS_K * float(np.mean([Ds[n]["oh"] for n in pair])); lw = 0.85 if kid else 1.0
        lw = getattr(geo, "LASH", {}).get(geo.NAMES[p], lw)
        for nm in pair:
            e = fr[nm]; D = Ds[nm]; c = np.array(e["c"]); r_, u_, n_ = np.array(e["r"]), np.array(e["u"]), np.array(e["n"])
            ia = pup[nm]["ia"]
            if hasattr(geo, "GAZE"):          # couple: iris x from the art (fraction of the opening width, + = screen right)
                ia = (D["cl"][0] + D["cr"][0]) / 2 + geo.GAZE[geo.NAMES[p]] * D["ow"]
            col = int((ia + HALF) * PPM); rows = np.nonzero(D["O"][:, col])[0]
            ib = HALF - (rows.mean() + .5) / PPM
            # white must wrap the iris: keep INNER_GAP of white to the inner corner (nose side), OUTER_GAP to the outer
            right = nm.endswith("R"); cin = D["cr"] if right else D["cl"]; cout = D["cl"] if right else D["cr"]
            gap = (INNER_GAP if not kid else INNER_GAP * 0.8)
            for _ in range(200):
                if np.hypot(cin[0] - ia, cin[1] - ib) - R >= gap: break
                ia += -0.02 if right else 0.02
            for _ in range(200):
                if np.hypot(cout[0] - ia, cout[1] - ib) - R >= OUTER_GAP: break
                ia += 0.02 if right else -0.02
            rows = np.nonzero(D["O"][:, int((ia + HALF) * PPM)])[0]; ib = HALF - (rows.mean() + .5) / PPM
            ic = (ia, ib)
            D["lash"], comb_mm2 = lash_sd(D, lw, -1 if nm.endswith("R") else 1)

            def ev(P):
                d = P - c; a = d @ r_; b = d @ u_; h = d @ n_
                inb = (np.abs(a) < HALF - 0.3) & (np.abs(b) < HALF - 0.3)
                dd = np.full(len(a), 9.0); top = np.full(len(a), -9.0)
                dd[inb] = samp(D["sd"], a[inb], b[inb]); top[inb] = samp(D["Hm"], a[inb], b[inb])
                ok = inb & (dd < ZONE) & (h - top < 0.6) & (h - top > -2.0)
                fs, cls = classify(D, a, b, R, ic, lw)
                return ok, fs, cls
            for k in range(4):
                vper = np.zeros(len(V), bool); vper[F[per == p].ravel()] = True
                vper[F[keep > 0].ravel()] = False
                vm = np.flatnonzero((np.linalg.norm(V - c, axis=1) < 8.0) & vper)
                ok, fs, _ = ev(V[vm])
                s = np.full(len(V), np.nan); s[vm[ok]] = fs[k][ok]
                V, F, (L, par, per, prot, keep), n = cut.split(V, F, s, [L, par, per, prot, keep])
            cen = V[F].mean(1); fsel = np.flatnonzero((np.linalg.norm(cen - c, axis=1) < 8.0) & (per == p) & (keep == 0))
            ok, _, cls = ev(cen[fsel])
            L[fsel[ok]] = cls[ok]; prot[fsel[ok]] = True
            if getattr(geo, "LASH_CLEAN", False):   # couple: old white flecks in the lash flicks / lids outside the opening
                fs_ = ev(cen[fsel])[1]; dd = cen[fsel] - c; a_ = dd @ r_; b_ = dd @ u_
                (a0, b0), (a1, b1) = D["cl"], D["cr"]; line = b_ - (b0 + (b1 - b0) * (a_ - a0) / (a1 - a0))
                stray = (L[fsel] == Wh) & (fs_[0] > 0.05) & (np.abs(a_) < HALF - 0.3) & (np.abs(b_) < HALF - 0.3)
                L[fsel[stray & (line > -0.6)]] = K; L[fsel[stray & (line <= -0.6)]] = S
                print("  %s: %d stray white faces outside the opening -> lash/skin" % (nm, stray.sum()))
            rep[nm] = dict(open_w=float(D["ow"]), open_h=float(D["oh"]), iris_r=R, lash_w=lw, dot_r=0.3 * R, iris_c=[float(ia), float(ib)], area=D["area"], sculpt_dev_max=D["dev"])
            print(nm, {k: np.round(v, 2).tolist() for k, v in rep[nm].items()}, "faces", len(F), flush=True)
    json.dump(rep, open("eyes_report.json", "w"), indent=1)
    return V, F, L, par, per, prot, keep


keep_frm = [None]


def run_wrap(V, F, L, par, per, prot, keep, frm0):
    # carry the frame-only mask through the cuts by packing it into keep as bit 2
    k2 = keep.astype(np.int8) + 2 * frm0.astype(np.int8)
    global _K2
    V, F, L, par, per, prot, k2 = run(V, F, L, par, per, prot, k2)
    keep_frm[0] = k2 >= 2
    return V, F, L, par, per, prot, k2 > 0


if __name__ == "__main__":
    src = (sys.argv[1] or None) if len(sys.argv) > 1 else None; dst = sys.argv[2] if len(sys.argv) > 2 else "out/s1.npz"
    V, F, L, par = geo.load(src); per = geo.person_of(par); prot = np.zeros(len(F), bool)
    frm = np.zeros(len(F), bool)                     # couple: no glasses
    N, A = geo.normals(V, F); hair = np.zeros(len(F), bool)
    for p in range(len(geo.NAMES)):
        hc = geo.BLACK
        comp, n = geo.components(F, (per == p) & (L == hc) & ~frm)
        ar = np.bincount(comp[comp >= 0], weights=A[comp >= 0], minlength=n)
        hair |= np.isin(comp, np.flatnonzero(ar > 150.0))
    keep = frm | hair; frm0 = frm.copy()
    V, F, L, par, per, prot, keep = run_wrap(V, F, L, par, per, prot, keep, frm0)
    frm0 = keep_frm[0]
    np.savez(dst, v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par, prot=prot, frm=keep, frm0=frm0)
