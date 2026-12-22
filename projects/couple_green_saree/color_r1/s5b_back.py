"""color_r1b stage 5b: HER BACK AND SIDES traced on the sculpt (coordinator r1b item 1).

The texture painted her back as red blouse / a brownish band (labelled skin) / green, in horizontal bands that ignore
the sculpt.  The sculpt has: the pallu hanging from her left shoulder as a smooth panel across the back; its top edge
is a raised band (a wide strip + a rolled lip, split by a clean concave crease) running diagonally from her left
shoulder down to a tip at the lower right of the back; a second raised band from her right shoulder meets it there (a
V); the blouse fills the V; on her right flank the saree drapery starts at a crease z ~127-133 that continues to the
front boundary under her right arm.

Design (everything on her torso layer = first hit from her body axis, see back/chart.py):
  S  = S1 (the band's middle crease, traced) + S2 (the drapery-top crease round her right flank, traced), both found
       by least-cost paths on the relief chart inside a narrow corridor round measured anchors (back/anchors.json),
       smoothed along the arc (sigma 0.5 / 0.7 mm), then a conforming cut along S (face_trace.cut_split);
  above S, theta 52..200 (V, right band, flank up to the sleeve) -> RED (blouse + the band = the red border);
  below S, theta 28..200 (the pallu panel, the drapery) -> GREEN;
  S0 = the inner foot of the pallu's thick edge on her left back (the concave corner where the edge wall meets the
       torso inside the arch, traced on the first-hit chart; slices at z 127/132/140/148 in back/slices_left.png show
       the edge as a wall 4-7 mm tall with a gentle outer slope and no crease on the panel side);
  E  = the edge's crown (farthest point from the axis per horizontal slice near S0, tracked over the shoulder top up
       to his hand, smoothed sigma 0.6 mm);
  red border = the wall (up to 0.5 mm past S0) + the outer face within 2.5 mm of E (a designed line parallel to the
       crown, conforming cut); the panel beyond -> GREEN (up to his hand left of S1's start); the torso side inside
       the arch (behind her arm, below the sleeve hem): gold / skin smears -> red (first-hit faces no farther out than
       the edge's foot + 1 mm, so her arm never changes); skin on the edge wall -> red; islands < 2.5 mm2 left in the
       window take their neighbours' label;
  changed only: red / green, torso-layer skin below z 150 (the texture's brownish band), gold fragments at z 125..150
  (texture smears on the flank and the left side), and the blouse's hanging tie (latkan) -> red.  Arms, hands (his
  hand on her shoulder: skin above z 150), bangles, necklaces, the neck and protected faces never change.
usage: s5b_back.py in.npz out.npz [--report back/s5b.json]"""
import sys, json, time
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H / "back")); sys.path.insert(0, str(H / "work"))
sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np
import job, chart, trace, meshops
from relief import relief
from face_trace import cut_split
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

AX = np.array([18.0, -1.0])
TH0, TH_UP, TH1 = 28.0, 52.0, 200.0
Z0, Z1 = 119.0, 157.5
DELTA, W_BORDER = 0.5, 2.5      # the red border on the rim: the wall (to 0.5 mm past its foot S0) + 2.5 mm of outer face from the crown
IN_Z1 = 146.0                   # inside the arch (torso side behind the arm): gold smears -> red below this
SKIN_Z1 = 150.0                 # skin above this (his hand on her shoulder) never changes
IN_SKIN_Z1 = 138.0              # ... and skin below the sleeve hem
RIB_TOL = 0.8                   # skin within this of the rim wall ribbon (S0 -> crown) -> red
ISLAND = 2.5                    # islands under this (mm2) in the back window take their neighbours' label
NEAR_L = 8.0                    # left back: the rim's height over the panel (measured up to 7.3 mm)
NEAR = 2.5                      # non-layer faces this close outside the layer (fold undersides, tie) may change
GOLD_Z = (125.0, 150.0)
TIE = (-3.0, 0.5, 143.0)        # the blouse tie (latkan) on her right back, gold in the texture
DBG = None


def main(a_in, a_out, rep_path):
    t0 = time.time()
    z = dict(np.load(a_in))
    V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    P = z["person"].astype(np.int8); prot = z["protect"].astype(bool)
    sel = P == 1
    c = V[F].mean(1)
    ch = trace.roll(chart.chart(V, F, sel, axis=tuple(AX)))
    m = sel & (c[:, 2] > 100) & (c[:, 2] < 168)
    rv_ = relief(V, F, m, 15)
    with np.errstate(all="ignore"):
        rf = np.nanmean(rv_[F], 1)
    rf[~m] = 0
    J = json.load(open(H / "back/anchors.json"))
    curves = {}
    for nm in ("S1", "S2", "S0"):
        A = J[nm]
        G, path, dev = trace.trace(ch, rf, A["pts"], A.get("corridor", 0.8), A.get("sigma", 0.4))
        curves[nm] = (G, dev)
        print(f"  {nm}: {0.02 * len(G):.1f} mm, smoothing max dev {dev:.3f} mm")
    S = np.concatenate([curves["S1"][0], curves["S2"][0]])
    sth = np.degrees(np.arctan2(S[:, 1] - AX[1], S[:, 0] - AX[0])) % 360
    sth = np.maximum.accumulate(sth)                      # monotone in theta for the interpolation
    sz = S[:, 2]

    def side(P3):
        th = np.degrees(np.arctan2(P3[:, 1] - AX[1], P3[:, 0] - AX[0])) % 360
        r = np.hypot(P3[:, 0] - AX[0], P3[:, 1] - AX[1])
        zS = np.interp(th, sth, sz, left=sz[0], right=sz[-1])
        zS = np.where(th < sth[0], Z1 + 1.0, zS)          # left of S1's start (under his hand): the panel goes up to the hand
        slope = np.gradient(sz, np.radians(sth) * 15.0 + 1e-9 * np.arange(len(sth)))
        sl = np.interp(th, sth, slope)
        return (P3[:, 2] - zS) / np.sqrt(1 + sl * sl), th, r

    # S0 as theta(z)
    S0 = curves["S0"][0]
    s0th = np.degrees(np.arctan2(S0[:, 1] - AX[1], S0[:, 0] - AX[0])) % 360
    o = np.argsort(S0[:, 2]); s0z = S0[o, 2]; s0th = s0th[o]
    Z0L, Z1L = float(s0z[0]), float(s0z[-1])

    def crown_line():
        """the rim's crown (its outer top edge) per z: the farthest point from the axis in a slice, near S0"""
        th_all = np.degrees(np.arctan2(c[:, 1] - AX[1], c[:, 0] - AX[0])) % 360
        Fz = V[F][:, :, 2]
        pre = sel & (Fz.max(1) > Z0L) & (Fz.min(1) < Z1L) & (th_all > 10) & (th_all < 50)
        pre = sel & (Fz.max(1) > Z0L) & (Fz.min(1) < Z1) & (th_all > 0) & (th_all < 50)
        fi = np.nonzero(pre)[0]
        T = V[F[fi]]; LT = L[fi]
        out = []

        def slice_at(zz):
            k = np.nonzero((T[:, :, 2].min(1) < zz) & (T[:, :, 2].max(1) > zz))[0]
            pts, lab = [], []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                za, zb = T[k, a, 2], T[k, b, 2]
                m_ = (za - zz) * (zb - zz) < 0
                t = ((zz - za[m_]) / (zb[m_] - za[m_]))[:, None]
                pts.append(T[k[m_], a] + t * (T[k[m_], b] - T[k[m_], a])); lab.append(LT[k[m_]])
            Q = np.concatenate(pts)
            return Q, np.concatenate(lab), np.degrees(np.arctan2(Q[:, 1] - AX[1], Q[:, 0] - AX[0])) % 360,                 np.hypot(Q[:, 0] - AX[0], Q[:, 1] - AX[1])
        zz = Z0L + 0.3
        while zz < Z1L - 0.3:
            Q, lab, qth, qr = slice_at(zz)
            t0 = np.interp(zz, s0z, s0th)
            w = (qth > t0 - 5) & (qth < t0 + 4)
            if w.sum() >= 3:
                out.append(Q[w][np.argmax(qr[w])])
            zz += 0.2
        # over the shoulder top the arch turns (its crown moves to smaller theta): track it up to his hand
        while zz < Z1 and out:
            Q, lab, qth, qr = slice_at(zz)
            tp = np.degrees(np.arctan2(out[-1][1] - AX[1], out[-1][0] - AX[0])) % 360
            w = (qth > tp - 3) & (qth < tp + 3)
            if w.sum() < 3:
                break
            k_ = np.argmax(qr[w])
            if lab[w][k_] == job.SKIN:
                break
            out.append(Q[w][k_])
            zz += 0.2
        E = np.array(out)
        # smooth along the arc (pins the ends), then resample at 0.02 mm
        from scipy.ndimage import gaussian_filter1d
        Es = np.stack([gaussian_filter1d(E[:, q], 3.0, mode="nearest") for q in range(3)], 1)
        dev = float(np.linalg.norm(Es - E, axis=1).max())
        seg = np.linalg.norm(np.diff(Es, axis=0), axis=1); sarc = np.r_[0, np.cumsum(seg)]
        u = np.arange(0, sarc[-1], 0.02)
        return np.stack([np.interp(u, sarc, Es[:, q]) for q in range(3)], 1), dev

    def side0(P3):
        th = np.degrees(np.arctan2(P3[:, 1] - AX[1], P3[:, 0] - AX[0])) % 360
        r = np.hypot(P3[:, 0] - AX[0], P3[:, 1] - AX[1])
        return np.radians(th - np.interp(P3[:, 2], s0z, s0th)) * r, th

    E, devE = crown_line()
    from scipy.spatial import cKDTree
    tE = cKDTree(E)
    print(f"  crown line E: {0.02 * len(E):.1f} mm, smoothing max dev {devE:.3f} mm")

    def sideB(P3):
        """<= 0 on the red border: the wall up to DELTA past S0, and the outer face within W_BORDER of the crown"""
        d0_, _ = side0(P3)
        return np.minimum(d0_ - DELTA, tE.query(P3)[0] - W_BORDER)

    # region R
    s_f, th_f, r_f = side(c)
    i = np.clip(np.round((165 - c[:, 2]) / 0.12).astype(int), 0, ch["ids"].shape[0] - 1)
    j = np.clip((th_f / 0.4).astype(int), 0, ch["ids"].shape[1] - 1)
    rc = ch["r"][i, j]
    win = sel & (th_f >= TH0) & (th_f <= TH1) & (c[:, 2] > Z0) & (c[:, 2] < Z1) & np.isfinite(rc) & ~prot
    layer = win & (r_f < rc + 0.6)
    near = win & ~layer & (r_f < rc + NEAR)
    goldok = (L == job.GOLD) & (c[:, 2] > GOLD_Z[0]) & (c[:, 2] < GOLD_Z[1])
    okl = np.isin(L, [job.RED, job.GREEN]) | goldok
    skin_ok = (L == job.SKIN) & (c[:, 2] < SKIN_Z1)          # his hand on her shoulder (skin, z > 150) never changes
    R = (layer & (okl | skin_ok)) | (near & okl)
    # her left back: the rim strip and the panel next to it (theta 12..40, z along S0)
    d0, th0_ = side0(c)
    wl = sel & (c[:, 2] > Z0L) & (c[:, 2] < Z1) & (th_f > 12) & (th_f < 42) & np.isfinite(rc) & ~prot
    layL = wl & (r_f < rc + 0.6); nearL = wl & ~layL & (r_f < rc + NEAR_L)
    # the rolled rim stands up to ~7 mm off the first-hit layer and leans over the panel, so here the layer test only
    # gates skin (the arm is skin and never changes); red / green / gold(z) faces up to NEAR_L out are decided by S0
    RL = ((layL & (okl | skin_ok)) | (nearL & okl)) & (d0 > -np.radians(4.0) * r_f)
    R &= ~(wl & (d0 <= 0))                          # the rim side of S0 is decided by RL / goldL only
    # gold smears inside the arch (torso side behind her arm; no jewellery there) -> red
    wa = sel & (c[:, 2] > Z0L) & (th_f > 0.5) & (th_f < 42) & ~prot     # wl without the theta >= 12 limit
    goldL = wa & (L == job.GOLD) & (c[:, 2] < IN_Z1) & (d0 <= -np.radians(4.0) * r_f)
    # skin on the torso side inside the arch (below the sleeve): first-hit faces no farther out than the rim's foot
    # (+1 mm); the arm's outer side is the first hit at theta < the arm junction but sits 5+ mm farther out
    rS0 = np.interp(c[:, 2], s0z, np.hypot(S0[o, 0] - AX[0], S0[o, 1] - AX[1]))
    tskin = (wa & (L == job.SKIN) & (c[:, 2] < IN_SKIN_Z1) & (d0 <= -np.radians(4.0) * r_f) & np.isfinite(rc)
             & (r_f < rc + 0.6) & (r_f < rS0 + 1.0))
    goldL |= tskin
    # skin on the rim's wall (the texture's skin bits on the pallu edge): faces close to the ribbon S0 (foot) -> E (crown)
    zk = np.arange(max(Z0L, E[:, 2].min()), min(Z1L, E[:, 2].max()), 0.1)
    oE = np.argsort(E[:, 2])
    s0x = np.interp(zk, s0z, S0[o, 0]); s0y = np.interp(zk, s0z, S0[o, 1])
    ex = np.interp(zk, E[oE, 2], E[oE, 0]); ey = np.interp(zk, E[oE, 2], E[oE, 1]); ez = np.interp(zk, E[oE, 2], E[oE, 2])
    tt = np.linspace(0, 1, 30)[:, None]
    rib = np.stack([(s0x + tt * (ex - s0x)).ravel(), (s0y + tt * (ey - s0y)).ravel(), (zk + tt * (ez - zk)).ravel()], 1)
    drib = cKDTree(rib).query(c, distance_upper_bound=RIB_TOL)[0]
    wallskin = wl & (L == job.SKIN) & np.isfinite(drib)
    goldL |= wallskin
    inarch = goldL
    # the tie: the gold piece nearest TIE
    _, area = meshops.face_normals_areas(V, F)
    fa, fb, _ = meshops.face_adjacency(F, len(V))
    g = (L == job.GOLD) & sel
    k = g[fa] & g[fb]
    n, cl = connected_components(coo_matrix((np.ones(k.sum()), (fa[k], fb[k])), shape=(len(F),) * 2), directed=False)
    cl[~g] = -1
    dt = np.linalg.norm(c - np.asarray(TIE), axis=1); dt[~g] = np.inf
    tie = (cl == cl[np.argmin(dt)]) if np.isfinite(dt.min()) and dt.min() < 3 else np.zeros(len(F), bool)
    print(f"  region: {R.sum()} faces ({area[R].sum():.0f} mm2; layer {layer.sum()}, near {(near & okl).sum()}), "
          f"tie {area[tie].sum():.1f} mm2")
    # conforming cut along S on the vertices of R
    s = np.full(len(V), np.nan)
    vR = np.unique(F[R & ~RL])
    s[vR] = side(V[vR])[0]
    nf0 = len(F)
    extra = [k for k in z if k not in ("v", "f", "l", "person", "protect") and np.asarray(z[k]).shape[:1] == (nf0,)]
    V, F, (L, P, prot, R, RL, goldL, tie, *rest), ncut = cut_split(V, F, s, [L, P, prot, R, RL, goldL, tie] + [z[k] for k in extra] + [layer | layL, near | nearL, wl])
    # second cut: S0 on the left back
    s0 = np.full(len(V), np.nan)
    vL = np.unique(F[RL])
    s0[vL] = sideB(V[vL])
    nf1 = len(F)
    V, F, (L, P, prot, R, RL, goldL, tie, *rest), ncut0 = cut_split(V, F, s0, [L, P, prot, R, RL, goldL, tie] + list(rest))
    lay_d, near_d, wl_d = rest[-3:]; rest = rest[:-3]
    c = V[F].mean(1)
    sf = side(c)[0]
    d0f = sideB(c)
    th = np.degrees(np.arctan2(c[:, 1] - AX[1], c[:, 0] - AX[0])) % 360
    old = L.copy()
    up = R & ~RL & (sf > 0) & (th >= TH_UP)
    dn = R & ~RL & (sf <= 0)
    L[up] = job.RED; L[dn] = job.GREEN; L[tie] = job.RED
    L[RL & (d0f > 0) & (sf <= 0)] = job.GREEN
    L[RL & (d0f <= 0)] = job.RED
    L[goldL] = job.RED
    _, area = meshops.face_normals_areas(V, F)
    # small islands left in the back window (texture specks) take the label of their neighbours
    th2 = np.degrees(np.arctan2(c[:, 1] - AX[1], c[:, 0] - AX[0])) % 360
    winB = (P == 1) & (th2 >= 12) & (th2 <= TH1) & (c[:, 2] > Z0) & (c[:, 2] < Z1) & ~prot
    fa, fb, _ = meshops.face_adjacency(F, len(V))
    n_isl = 0
    for _ in range(3):
        same = L[fa] == L[fb]
        n, cl = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F),) * 2), directed=False)
        ca = np.bincount(cl, weights=area, minlength=n)
        inwin = np.bincount(cl, weights=winB.astype(float), minlength=n) == np.bincount(cl, minlength=n)
        small = (ca < ISLAND) & inwin
        if not small.any():
            break
        cut_ = ~same & (small[cl[fa]] ^ small[cl[fb]])
        a_ = np.where(small[cl[fa[cut_]]], fa[cut_], fb[cut_]); b_ = np.where(small[cl[fa[cut_]]], fb[cut_], fa[cut_])
        votes = coo_matrix((np.ones(len(a_)), (cl[a_], L[b_])), shape=(n, 8)).toarray()
        newlab = votes.argmax(1)
        ok = small & (votes.sum(1) > 0)
        hit = ok[cl]
        L[hit] = newlab[cl[hit]]
        n_isl += int(ok.sum())
    ch_ = old != L
    info = {"S1_mm": round(0.02 * len(curves["S1"][0]), 1), "S2_mm": round(0.02 * len(curves["S2"][0]), 1),
            "S1_smooth_dev": round(curves["S1"][1], 3), "S2_smooth_dev": round(curves["S2"][1], 3),
            "S0_mm": round(0.02 * len(curves["S0"][0]), 1), "S0_smooth_dev": round(curves["S0"][1], 3), "E_mm": round(0.02 * len(E), 1), "E_smooth_dev": round(devE, 3), "gold_skin_to_red_faces": int(inarch.sum()), "islands_merged": n_isl, "torso_skin_faces": int(tskin.sum()),
            "cut_faces": int(ncut), "cut_faces_S0": int(ncut0), "faces_added": int(len(F) - nf0),
            "changed_mm2": {f"{job.NAMES[a]}->{job.NAMES[b]}": round(float(area[ch_ & (old == a) & (L == b)].sum()), 1)
                            for a in range(6) for b in range(6) if a != b and (ch_ & (old == a) & (L == b)).any()},
            "seconds": round(time.time() - t0, 1)}
    print("  " + json.dumps(info))
    z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=P, protect=prot)
    for k_, arr in zip(extra, rest):
        z[k_] = arr
    np.savez(a_out, **z)
    if rep_path:
        json.dump(info, open(rep_path, "w"), indent=1)
    if DBG:
        np.savez(DBG, R=R, RL=RL, d0=d0f, sf=sf, th=th, layer=lay_d, near=near_d, wl=wl_d, old=old)


if __name__ == "__main__":
    rp = sys.argv[sys.argv.index("--report") + 1] if "--report" in sys.argv else None
    DBG = sys.argv[sys.argv.index("--debug") + 1] if "--debug" in sys.argv else None
    main(sys.argv[1], sys.argv[2], rp)
