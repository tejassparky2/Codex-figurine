"""r1k brows (labels only): each brow = a thinner band INSIDE the r1j sculpted-pad paint (black -> skin only).
Per brow a local plane (area-weighted normal of the pad paint, s along the face frame 'right', t 'up'); per s-bin the
pad's bottom / top (vertex extremes), Gaussian-smoothed along s; new band width wn = clip(f(s) * w, WMIN, w), f from
F_HEAD at the inner end to F_TAIL at the tail; band placed at bot + ALPHA * (w - wn) (ALPHA 0 = on the pad foot,
0.5 = centred).  A face stays black when its centroid lies in the band.  Writes work/<who>_brows.npy (new labels),
work/brows_<who>.json (numbers), work/brow_design_<who>.png (design over the faces)."""
import sys, json, os
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image, ImageDraw
import k_common as kc
from k_common import hc

E = lambda k, d: float(os.environ.get(k, d))  # noqa
CFG = {"groom": dict(ALPHA=E("G_ALPHA", 0.0), F_HEAD=E("G_FH", 0.72), F_TAIL=E("G_FT", 0.58)),
       "bride": dict(ALPHA=E("B_ALPHA", 0.5), F_HEAD=E("B_FH", 0.72), F_TAIL=E("B_FT", 0.56))}
WMIN, BIN, SIG = 0.42, 0.04, 0.30


def comps(F, sel):
    idx = np.flatnonzero(sel); Fs = F[idx]
    r = np.repeat(np.arange(len(idx)), 3); c = Fs.ravel()
    A = coo_matrix((np.ones(len(r)), (r, c)), shape=(len(idx), F.max() + 1)).tocsr()
    G = A @ A.T
    n, lab = connected_components(G, directed=False)
    return idx, n, lab


def brow_measure(Cst, Vst, s_bins):
    """per s bin: bottom / top of the vertex cloud (t), None where empty."""
    s, t = Vst[:, 0], Vst[:, 1]
    k = np.floor((s - s_bins[0]) / BIN).astype(int)
    nb = len(s_bins)
    lo = np.full(nb, np.nan); hi = np.full(nb, np.nan)
    ok = (k >= 0) & (k < nb)
    np.fmin.at(lo, k[ok], t[ok]); np.fmax.at(hi, k[ok], t[ok])
    return lo, hi


def run(who):
    z = kc.load_final(who); m = kc.masks(who, z)
    V, F, L = z["V"], z["f"], z["l"]
    a, b, h = kc.fabh(who, z)
    ar = hc.r1e.areas(V, F)
    sel = (L == kc.BLACK) & ~m["frame"] & ~m["eye"] & (np.abs(a) < 9) & (b > 0.5) & (b < 5.0) & (h > -5)
    idx, n, lab = comps(F, sel)
    brows = {}
    for k in range(n):
        fi = idx[lab == k]; A = ar[fi].sum()
        if A < 1.0:
            continue
        bb = b[fi]
        if A > 25 or bb.max() - bb.min() > 3.5:
            continue
        side = "R" if a[fi].mean() < 0 else "L"
        if side in brows and brows[side]["A"] > A:
            continue
        brows[side] = dict(fi=fi, A=A)
    print(who, {s: round(v["A"], 2) for s, v in brows.items()}, flush=True)
    o, eu, ev, en, _ = hc.frame(who)
    newL = L.copy(); info = {}; cfg = CFG[who]
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for side, d in sorted(brows.items()):
        fi = d["fi"]
        n_ = N[fi].sum(0); n_ /= np.linalg.norm(n_)
        c = (V[F[fi]].mean(1) * ar[fi, None]).sum(0) / ar[fi].sum()
        u = eu - (eu @ n_) * n_; u /= np.linalg.norm(u)
        v = np.cross(n_, u)
        if v @ ev < 0:
            v = -v
        vi = np.unique(F[fi])
        Vst = np.stack([(V[vi] - c) @ u, (V[vi] - c) @ v], 1)
        Cst = np.stack([(V[F[fi]].mean(1) - c) @ u, (V[F[fi]].mean(1) - c) @ v], 1)
        s0, s1 = Vst[:, 0].min(), Vst[:, 0].max()
        sb = np.arange(s0, s1 + BIN, BIN)
        lo, hi = brow_measure(Cst, Vst, sb)
        good = ~np.isnan(lo)
        # fill + smooth along s
        lo_f = np.interp(sb, sb[good], lo[good]); hi_f = np.interp(sb, sb[good], hi[good])
        nsig = SIG / BIN
        lo_s = gaussian_filter1d(lo_f, nsig, mode="nearest"); hi_s = gaussian_filter1d(hi_f, nsig, mode="nearest")
        w = np.maximum(hi_s - lo_s, 0)
        # head = end nearer the face centre line (a ~ 0)
        a_end0 = ((c + sb[0] * u - o) @ eu); a_end1 = ((c + sb[-1] * u - o) @ eu)
        head_first = abs(a_end0) < abs(a_end1)
        q = (sb - sb[0]) / (sb[-1] - sb[0])
        if not head_first:
            q = 1 - q                       # q = 0 head, 1 tail
        f = cfg["F_HEAD"] + (cfg["F_TAIL"] - cfg["F_HEAD"]) * q
        wn = np.clip(f * w, WMIN, None); wn = np.minimum(wn, w)
        t_lo = lo_s + cfg["ALPHA"] * (w - wn); t_hi = t_lo + wn
        t_lo = gaussian_filter1d(t_lo, nsig, mode="nearest"); t_hi = gaussian_filter1d(t_hi, nsig, mode="nearest")
        if cfg["ALPHA"] == 0.0:
            t_lo = lo_s - 0.05          # keep the pad foot exactly (faces below the smoothed foot stay black)
        kb = np.clip(np.floor((Cst[:, 0] - sb[0]) / BIN).astype(int), 0, len(sb) - 1)
        keep = (Cst[:, 1] >= t_lo[kb]) & (Cst[:, 1] <= t_hi[kb])
        newL[fi[~keep]] = kc.SKIN
        # measure before / after: length (s extent of the paint), mean / max width (t extent per bin), area
        def meas(fs):
            vi2 = np.unique(F[fs]); P = np.stack([(V[vi2] - c) @ u, (V[vi2] - c) @ v], 1)
            l2, h2 = brow_measure(None, P, sb); ww = h2 - l2; ww = ww[~np.isnan(ww)]
            return dict(length=float(P[:, 0].max() - P[:, 0].min()), mean_w=float(ww.mean()),
                        max_w=float(ww.max()), area=float(ar[fs].sum()))
        info[side] = dict(before=meas(fi), after=meas(fi[keep]), faces=int(len(fi)), to_skin=int((~keep).sum()),
                          to_skin_mm2=float(ar[fi[~keep]].sum()))
        # edge deviation: new boundary vertices vs the design line (staircase size)
        kept = np.zeros(len(F), bool); kept[fi[keep]] = True
        gone = np.zeros(len(F), bool); gone[fi[~keep]] = True
        ek = set(map(tuple, np.sort(np.concatenate([F[kept][:, [0, 1]], F[kept][:, [1, 2]], F[kept][:, [2, 0]]]), 1)))
        eg = np.sort(np.concatenate([F[gone][:, [0, 1]], F[gone][:, [1, 2]], F[gone][:, [2, 0]]]), 1)
        bnd = np.array([e for e in map(tuple, eg) if e in ek])
        if len(bnd):
            bv = np.unique(bnd.ravel()); P = np.stack([(V[bv] - c) @ u, (V[bv] - c) @ v], 1)
            kk = np.clip(np.floor((P[:, 0] - sb[0]) / BIN).astype(int), 0, len(sb) - 1)
            dev = np.minimum(np.abs(P[:, 1] - t_lo[kk]), np.abs(P[:, 1] - t_hi[kk]))
            info[side]["new_edge_dev_mm"] = dict(p50=float(np.median(dev)), p95=float(np.percentile(dev, 95)),
                                                 max=float(dev.max()), n=int(len(bv)))
        E2 = kc.edge_len(V, F[fi]); info[side]["pad_edge_median"] = float(np.median(E2))
        info[side]["pad_edge_p90"] = float(np.percentile(E2, 90))
        # design picture
        S = 100; W_ = int((s1 - s0 + 1) * S); tmin = lo_s.min() - 0.5; tmax = hi_s.max() + 0.5; H_ = int((tmax - tmin) * S)
        img = Image.new("RGB", (W_, H_), (235, 200, 180)); dr = ImageDraw.Draw(img)
        X = lambda s_: (s_ - s0 + 0.5) * S; Y = lambda t_: (tmax - t_) * S  # noqa
        for j, fj in enumerate(fi):
            P3 = np.stack([(V[F[fj]] - c) @ u, (V[F[fj]] - c) @ v], 1)
            dr.polygon([(X(p[0]), Y(p[1])) for p in P3], fill=(20, 20, 20) if keep[j] else (150, 150, 150),
                       outline=(90, 90, 90))
        for arr, col in ((t_lo, (0, 200, 255)), (t_hi, (0, 200, 255)), (lo_s, (255, 0, 0)), (hi_s, (255, 0, 0))):
            dr.line([(X(s_), Y(t_)) for s_, t_ in zip(sb, arr)], fill=col, width=1)
        img.save(kc.WORK / f"brow_design_{who}_{side}.png")
    np.save(kc.WORK / f"{who}_brows.npy", newL)
    may = np.zeros(len(F), bool)
    for d in brows.values():
        may[d['fi']] = True
    np.save(kc.WORK / f"{who}_brow_may.npy", may)
    json.dump(info, open(kc.WORK / f"brows_{who}.json", "w"), indent=1)
    print(json.dumps(info, indent=1))


for who in (sys.argv[1:] or ["groom", "bride"]):
    run(who)
