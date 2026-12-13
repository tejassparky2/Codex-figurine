"""r1k2: the r1k brow + eye designs CUT into the mesh (pipeline/conforming_cut.split, weld-safe, watertight), so every
new edge lies exactly on its designed curve.  Only brow-pad faces and eye-zone faces (+ the faces sharing a cut edge
with them) are split; verts of glasses-frame / gold / green / red faces never move or split.
BROWS (local plane of each pad, s along face-frame right): groom = pad below t_hi (brow meets the frame at its foot),
bride = pad between t_lo and t_hi; band width clip(f * w, WMIN, w - MARGIN), f F_HEAD -> F_TAIL head -> tail.
EYES (face frame a, b): upper lid Un = U - DROP*bump, lower lid Dn = D + RAISE*bump + CT*corner (corner pinch),
U / D = polynomial fits of the r1j opening; iris = circle (mean radius per person, fitted centre, groom bottom set on
the lower lid) clipped by the lids; lash = band [Un, Un + LASH] from corner to corner (square ends, no wing).
Eye zone faces (old white, old eye black, skin round the eye) get the design label; nothing else changes.
-> work/<who>_k.npz (v f l cap), work/<who>_k_parent.npy, work/cut_<who>.json"""
import sys, json, os
import numpy as np
from numpy.polynomial import polynomial as P
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import k_common as kc
from k_common import hc
sys.path.insert(0, str(kc.JOBD.parents[1]))
from pipeline import conforming_cut as CC  # noqa: E402

E = lambda k, d: float(os.environ.get(k, d))  # noqa
BROW = {"groom": dict(mode="top", F_HEAD=0.72, F_TAIL=0.58), "bride": dict(mode="band", F_HEAD=0.72, F_TAIL=0.56)}
EYE = {"groom": dict(DROP=E("G_DROP", 0.13), RAISE=0.0, CT=E("G_CT", 0.06), LIN=0.40, LOUT=0.40, IRIS_ON_LID=True, CENTRE=True),
       "bride": dict(DROP=0.16, RAISE=0.06, CT=E("B_CT", 0.10), LIN=0.38, LOUT=0.42, IRIS_ON_LID=False, CENTRE=False)}
WMIN, MARGIN, BIN, SIG = 0.42, 0.12, 0.04, 0.30
TAPER_IN, TAPER_OUT = 0.45, 0.30
PINCH = E("PINCH", 0.12)              # decay (mm) of the corner lift: only the last ~0.25 mm of each corner


def comps(F, sel):
    idx = np.flatnonzero(sel); Fs = F[idx]
    r = np.repeat(np.arange(len(idx)), 3)
    A = coo_matrix((np.ones(len(r)), (r, Fs.ravel())), shape=(len(idx), F.max() + 1)).tocsr()
    return idx, *connected_components(A @ A.T, directed=False)


def brow_designs(who, V, F, L, a, b, h, m, ar):
    sel = (L == kc.BLACK) & ~m["frame"] & ~m["eye"] & (np.abs(a) < 9) & (b > 0.5) & (b < 5.0) & (h > -5)
    idx, n, lab = comps(F, sel)
    brows = {}
    for k in range(n):
        fi = idx[lab == k]; A = ar[fi].sum(); bb = b[fi]
        if A < 1.0 or A > 25 or bb.max() - bb.min() > 3.5:
            continue
        side = "R" if a[fi].mean() < 0 else "L"
        if side not in brows or brows[side]["A"] < A:
            brows[side] = dict(fi=fi, A=A)
    o, eu, ev, en, _ = hc.frame(who); cfg = BROW[who]
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    out = {}
    for side, d in sorted(brows.items()):
        fi = d["fi"]; n_ = N[fi].sum(0); n_ /= np.linalg.norm(n_)
        c = (V[F[fi]].mean(1) * ar[fi, None]).sum(0) / ar[fi].sum()
        u = eu - (eu @ n_) * n_; u /= np.linalg.norm(u); v = np.cross(n_, u)
        if v @ ev < 0:
            v = -v
        vi = np.unique(F[fi]); s_ = (V[vi] - c) @ u; t_ = (V[vi] - c) @ v
        sb = np.arange(s_.min(), s_.max() + BIN, BIN)
        k = np.clip(((s_ - sb[0]) / BIN).astype(int), 0, len(sb) - 1)
        lo = np.full(len(sb), np.nan); hi = np.full(len(sb), np.nan)
        np.fmin.at(lo, k, t_); np.fmax.at(hi, k, t_)
        g = ~np.isnan(lo); nsig = SIG / BIN
        lo_s = gaussian_filter1d(np.interp(sb, sb[g], lo[g]), nsig, mode="nearest")
        hi_s = gaussian_filter1d(np.interp(sb, sb[g], hi[g]), nsig, mode="nearest")
        w = np.maximum(hi_s - lo_s, 0)
        head_first = abs((c + sb[0] * u - o) @ eu) < abs((c + sb[-1] * u - o) @ eu)
        q = (sb - sb[0]) / (sb[-1] - sb[0]); q = q if head_first else 1 - q
        f = cfg["F_HEAD"] + (cfg["F_TAIL"] - cfg["F_HEAD"]) * q
        wn = np.minimum(np.clip(f * w, WMIN, None), w - MARGIN)
        if cfg["mode"] == "top":
            t_lo = np.full(len(sb), -50.0); t_hi = lo_s + wn
        else:
            t_lo = lo_s + 0.5 * (w - wn); t_hi = t_lo + wn
        t_lo = gaussian_filter1d(t_lo, nsig, mode="nearest") if cfg["mode"] != "top" else t_lo
        t_hi = gaussian_filter1d(t_hi, nsig, mode="nearest")
        out[side] = dict(fi=fi, c=c, u=u, v=v, sb=sb, t_lo=t_lo, t_hi=t_hi, w=w, wn=wn)
    return out


def eye_designs(who, V, F, L, a, b, h, m, brow_faces):
    cfg = EYE[who]; out = {}
    for side, sgn in (("R", -1), ("L", 1)):
        ws = (L == kc.WHITE) & (np.sign(a) == sgn) & (np.abs(a) < 9) & (b > -3) & (b < 1.5) & (np.abs(h) < 3)
        aw = a[ws]; lo_a, hi_a = aw.min(), aw.max()
        bw = b[ws]
        box = (a > lo_a - 0.9) & (a < hi_a + 0.9) & (b > bw.min() - 0.6) & (b < bw.max() + 1.1) & (np.abs(h) < 3)
        blk = box & (L == kc.BLACK) & ~m["frame"] & ~brow_faces
        ab = np.arange(lo_a, hi_a + BIN, BIN); k = np.clip(((a - lo_a) / BIN).astype(int), 0, len(ab) - 1)
        wt = np.full(len(ab), np.nan); wb = np.full(len(ab), np.nan)
        np.fmax.at(wt, k[ws], b[ws]); np.fmin.at(wb, k[ws], b[ws])
        # iris rows (black between white on both sides) -> circle
        RB = 0.03; bmin, bmax = float(np.nanmin(wb)), float(np.nanmax(wt)); rows = []
        bi = np.flatnonzero(blk); wi = np.flatnonzero(ws)
        rk_b = ((b[bi] - bmin) / RB).astype(int); rk_w = ((b[wi] - bmin) / RB).astype(int)
        for r in range(int((bmax - bmin) / RB) + 1):
            wa = np.sort(a[wi[rk_w == r]])
            if len(wa) < 4:
                continue
            gaps = np.diff(wa); g = int(np.argmax(gaps))
            if gaps[g] < 0.25:
                continue
            bb = bi[rk_b == r]
            if ((a[bb] > wa[g]) & (a[bb] < wa[g + 1])).any():
                rows.append((bmin + (r + 0.5) * RB, (wa[g + 1] - wa[g]) / 2, (wa[g + 1] + wa[g]) / 2))
        hw = np.array(rows)
        c0, c1 = np.linalg.lstsq(np.stack([np.ones(len(hw)), hw[:, 0]], 1), hw[:, 1] ** 2 + hw[:, 0] ** 2, rcond=None)[0]
        icb = c1 / 2; ir = float(np.sqrt(c0 + icb ** 2)); ica = float(np.median(hw[:, 2]))
        good = ~np.isnan(wt); notiris = good & (np.abs(ab - ica) > ir + 0.08)
        cu = P.polyfit(ab[notiris], wt[notiris], 3)
        ik = np.clip(((a[blk] - lo_a) / BIN).astype(int), 0, len(ab) - 1)
        bot = wb.copy()
        inc = ((a[blk] - ica) ** 2 + (b[blk] - icb) ** 2) < (ir + 0.1) ** 2
        np.fmin.at(bot, ik[inc], b[blk][inc])
        gb = ~np.isnan(bot); cd = P.polyfit(ab[gb], bot[gb], 4)
        out[side] = dict(lo_a=float(lo_a), hi_a=float(hi_a), cu=cu, cd=cd, ica=ica, icb=float(icb), ir=ir, sgn=sgn,
                         box=box, bmin=float(bw.min()))
    # one iris radius per person (same size both eyes); groom: iris bottom on the lower lid
    rr = float(np.mean([d["ir"] for d in out.values()]))
    for d in out.values():
        d["ir_fit"] = d["ir"]; d["ir"] = rr; d["ica_fit"] = d["ica"]
        if cfg["CENTRE"]:     # C3 same gaze: the groom looks at the camera in the art -> both irises centred
            d["ica"] = 0.5 * (d["lo_a"] + d["hi_a"])
        if cfg["IRIS_ON_LID"]:
            d["icb"] = float(P.polyval(d["ica"], d["cd"]) + rr - 0.03)
    return out


def eye_funcs(d, cfg):
    lo_a, hi_a = d["lo_a"], d["hi_a"]; mid = 0.5 * (lo_a + hi_a); half = 0.5 * (hi_a - lo_a)
    bump = lambda x: np.sqrt(np.clip(1 - ((x - mid) / half) ** 2, 0, 1))  # noqa
    U = lambda x: P.polyval(x, d["cu"]); D = lambda x: P.polyval(x, d["cd"])  # noqa
    Un = lambda x: U(x) - cfg["DROP"] * bump(x)  # noqa
    # corner pinch: lower lid lifted near each end so the lids MEET (pointed almond corners, no blunt white end)
    op0 = lambda x: Un(x) - D(x) - cfg["RAISE"] * bump(x)  # noqa
    ct_lo = max(cfg["CT"], float(op0(lo_a + 0.05)) + 0.03); ct_hi = max(cfg["CT"], float(op0(hi_a - 0.05)) + 0.03)
    d["ct"] = [ct_lo, ct_hi]
    corner = lambda x: ct_lo * np.exp(-np.clip(x - lo_a, 0, None) / PINCH) + ct_hi * np.exp(-np.clip(hi_a - x, 0, None) / PINCH)  # noqa
    Dn = lambda x: D(x) + cfg["RAISE"] * bump(x) + corner(x)  # noqa
    inner_hi = d["sgn"] < 0                      # R eye: inner corner at hi_a
    def lw(x):
        q = np.clip((x - lo_a) / (hi_a - lo_a), 0, 1); q = 1 - q if inner_hi else q
        w = cfg["LIN"] + (cfg["LOUT"] - cfg["LIN"]) * q
        d_in = np.abs(x - (hi_a if inner_hi else lo_a)); d_out = np.abs(x - (lo_a if inner_hi else hi_a))
        t_in = np.clip(d_in / TAPER_IN, 0, 1); t_out = np.clip(d_out / TAPER_OUT, 0, 1)
        # taper the ends (inner to ~0.20 mm over 0.45 mm, outer to ~0.30 mm over 0.30 mm): no tall block ends
        return w * (1 - (1 - 0.5) * (1 - t_in) ** 2) * (1 - (1 - 0.72) * (1 - t_out) ** 2)
    # new corners: where Un - Dn changes sign, searched from the middle out
    xs = np.linspace(lo_a, hi_a, 2001); op = Un(xs) - Dn(xs); im = int(np.argmin(np.abs(xs - mid)))
    l_ = im
    while l_ > 0 and op[l_ - 1] > 0:
        l_ -= 1
    r_ = im
    while r_ < len(xs) - 1 and op[r_ + 1] > 0:
        r_ += 1
    return dict(Un=Un, Dn=Dn, lw=lw, c_lo=float(xs[l_]), c_hi=float(xs[r_]), U=U, D=D)


ISLAND = E("ISLAND", 0.06)


def clean_islands(V, F, L, zone, it=3):
    F = F.astype(np.int64); ar = hc.r1e.areas(V, F); nv = len(V)
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(F)), 3)
    key = e[:, 0] * nv + e[:, 1]; o = np.argsort(key, kind="stable"); ks = key[o]; sm = ks[1:] == ks[:-1]
    f1, f2 = fid[o][:-1][sm], fid[o][1:][sm]
    el = np.linalg.norm(V[e[o][:-1][sm][:, 0]] - V[e[o][:-1][sm][:, 1]], axis=1)
    near = zone[f1] | zone[f2]; f1, f2, el = f1[near], f2[near], el[near]
    L = L.copy(); log = []
    for _ in range(it):
        same = L[f1] == L[f2]
        n = len(F)
        G = coo_matrix((np.ones(int(same.sum())), (f1[same], f2[same])), shape=(n, n))
        nc, comp = connected_components(G, directed=False)
        sub = np.flatnonzero(zone | np.isin(np.arange(n), np.concatenate([f1, f2])))
        ca = np.bincount(comp[sub], ar[sub], nc)
        inzone = np.bincount(comp, zone.astype(float), nc) == np.bincount(comp, minlength=nc)
        small = (ca < ISLAND) & inzone & (np.bincount(comp, minlength=nc) > 0)
        cand = np.flatnonzero(small[comp] & zone)
        if not len(cand):
            break
        ch = 0
        for c_ in np.unique(comp[cand]):
            fs = np.flatnonzero(comp == c_) if False else None
        # border votes: for each small component, the neighbour label with the longest shared edge
        diff = ~same
        bf = np.concatenate([f1[diff], f2[diff]]); bo = np.concatenate([f2[diff], f1[diff]]); bl = np.concatenate([el[diff], el[diff]])
        keep = small[comp[bf]] & zone[bf]
        bf, bo, bl = bf[keep], bo[keep], bl[keep]
        votes = {}
        for cf, lab_o, w in zip(comp[bf], L[bo], bl):
            votes.setdefault(cf, {}); votes[cf][lab_o] = votes[cf].get(lab_o, 0) + w
        for cf, vd in votes.items():
            newl = max(vd, key=vd.get); fs = np.flatnonzero((comp == cf) & zone)
            if len(fs) and newl != L[fs[0]]:
                log.append((int(L[fs[0]]), int(newl), float(ar[fs].sum()))); L[fs] = newl; ch += 1
        if ch == 0:
            break
    return L, log


def run(who):
    z = kc.load_final(who); m = kc.masks(who, z)
    V, F, L = z["V"].copy(), z["f"].astype(np.int64), z["l"].astype(np.int16)
    cap = z["cap"]; ar = hc.r1e.areas(V, F)
    a, b, h = kc.fabh(who, z)
    o, eu, ev, en, _ = hc.frame(who)
    brows = brow_designs(who, V, F, L, a, b, h, m, ar)
    bf = np.zeros(len(F), bool)
    for d in brows.values():
        bf[d["fi"]] = True
    eyes = eye_designs(who, V, F, L, a, b, h, m, bf)
    ecfg = EYE[who]
    # zones: kind 1/2 = brow R/L pad faces, 3/4 = eye R/L zone faces
    kind = np.zeros(len(F), np.int8)
    for i, (side, d) in enumerate(sorted(brows.items())):
        kind[d["fi"]] = 1 if side == "R" else 2
    EF = {}
    for side, d in eyes.items():
        ef = eye_funcs(d, ecfg); EF[side] = ef
        x = a; y = b
        zone = d["box"] & ~m["frame"] & ~bf & (kind == 0) & (x > d["lo_a"] - 0.6) & (x < d["hi_a"] + 0.6) & \
            (y > ef["D"](np.clip(x, d["lo_a"], d["hi_a"])) - 0.35) & (y < ef["U"](np.clip(x, d["lo_a"], d["hi_a"])) + 0.9) & \
            np.isin(L, [kc.SKIN, kc.WHITE, kc.BLACK])
        kind[zone] = 3 if side == "R" else 4
    # vertices that must never move / split: on frame, gold, green, red faces, and every face outside the zones' 1-ring
    frozen = np.zeros(len(V), bool)
    frozen[F[m["frame"] | np.isin(L, [kc.GOLD, kc.GREEN, kc.RED])].ravel()] = True
    parent = np.arange(len(F)); arrays = [L, cap, kind, parent]
    ncut = {}

    def field_brow(Vc, side):
        d = brows[side]; s_ = (Vc - d["c"]) @ d["u"]; t_ = (Vc - d["c"]) @ d["v"]
        return s_, t_, np.interp(s_, d["sb"], d["t_lo"]), np.interp(s_, d["sb"], d["t_hi"])

    def field_eye(Vc):
        q = Vc - o
        return q @ eu, q @ ev

    def cut(name, fn, kinds):
        nonlocal V, F, arrays
        valid_v = np.zeros(len(V), bool)
        valid_v[F[np.isin(arrays[2], kinds)].ravel()] = True
        fz = np.zeros(len(V), bool); fz[:len(frozen)] = frozen
        valid_v &= ~fz
        s = np.full(len(V), np.nan)
        s[valid_v] = fn(V[valid_v])
        s[np.abs(s) < 1e-6] = np.nan      # vertices already ON this line (earlier pass / cut): no new sliver vertex
        V2, F2, arr2, nc, info = CC.split(V, F, s, arrays, tmin=0.03, return_info=True)
        V, F, arrays = V2, F2, arr2; ncut[name] = dict(faces_cut=int(nc), **{k: int(v) for k, v in info.items()})

    for PASS in (1,):         # one pass (a 2nd pass only re-cut tmin-clipped crossings into slivers: tried, dropped)
        for side in brows:
            kk = 1 if side == "R" else 2
            cut(f"p{PASS}_brow{side}_top", lambda P_, s_=side: (lambda r: r[1] - r[3])(field_brow(P_, s_)), [kk])
            if BROW[who]["mode"] == "band":
                cut(f"p{PASS}_brow{side}_bot", lambda P_, s_=side: (lambda r: r[1] - r[2])(field_brow(P_, s_)), [kk])
        for side, d in eyes.items():
            kk = 3 if side == "R" else 4; ef = EF[side]
            cut(f"p{PASS}_eye{side}_Un", lambda P_, ef=ef: (lambda xy: xy[1] - ef["Un"](xy[0]))(field_eye(P_)), [kk])
            cut(f"p{PASS}_eye{side}_lashtop", lambda P_, ef=ef: (lambda xy: xy[1] - ef["Un"](xy[0]) - ef["lw"](xy[0]))(field_eye(P_)), [kk])
            cut(f"p{PASS}_eye{side}_Dn", lambda P_, ef=ef: (lambda xy: xy[1] - ef["Dn"](xy[0]))(field_eye(P_)), [kk])
            cut(f"p{PASS}_eye{side}_iris", lambda P_, d=d: (lambda xy: np.hypot(xy[0] - d["ica"], xy[1] - d["icb"]) - d["ir"])(field_eye(P_)), [kk])
            # lash ends (square): only near the lash band
            for nm, x0, sg in (("lo", ef["c_lo"] - 0.04, 1), ("hi", ef["c_hi"] + 0.04, -1)):
                def fe(P_, ef=ef, x0=x0, sg=sg):
                    x, y = field_eye(P_); r = sg * (x - x0)
                    near = (y > ef["Un"](x) - 0.15) & (y < ef["Un"](x) + ef["lw"](x) + 0.15)
                    return np.where(near, r, np.nan)
                cut(f"p{PASS}_eye{side}_end_{nm}", fe, [kk])

    L2, cap2, kind2, par2 = arrays
    L2 = L2.copy()
    C = V[F].mean(1)
    for side in brows:
        kk = 1 if side == "R" else 2; sel = kind2 == kk
        _, t_, tl, th = field_brow(C[sel], side)
        L2[sel] = np.where((t_ > tl) & (t_ < th), kc.BLACK, kc.SKIN)
    for side, d in eyes.items():
        kk = 3 if side == "R" else 4; sel = np.flatnonzero(kind2 == kk); ef = EF[side]
        x, y = field_eye(C[sel])
        op = (y < ef["Un"](x)) & (y > ef["Dn"](x)) & (x > ef["c_lo"] - 0.04) & (x < ef["c_hi"] + 0.04)
        iris = np.hypot(x - d["ica"], y - d["icb"]) < d["ir"]
        lash = (y >= ef["Un"](x)) & (y < ef["Un"](x) + ef["lw"](x)) & (x > ef["c_lo"] - 0.04) & (x < ef["c_hi"] + 0.04)
        new = np.full(len(sel), kc.SKIN, np.int16)
        new[op] = kc.WHITE; new[op & iris] = kc.BLACK; new[lash] = kc.BLACK
        L2[sel] = new
    # lid-fold faces HIDDEN from the front (under the serrated lid overhang) whose projection falls in the lash band
    # -> skin: the band is designed for the front view; on the hidden fold it made a detached black sliver + skin crack
    # at yaw +-30 (bride R outer corner).  Hidden = deeper than the front surface at its pixel by > 0.04 mm.
    from k_common import ffcam, rv
    lk = rv.Look(V, F, L2)
    hid_n = 0
    for side, d in eyes.items():
        kk = 3 if side == "R" else 4; ef = EF[side]
        cam = ffcam.cam(o, eu, ev, en, (0.5 * (d["lo_a"] + d["hi_a"]), float(ef["U"](0.5 * (d["lo_a"] + d["hi_a"])))), 2.6, 1040, fov_deg=4.0)
        ids = ffcam.ids(lk, cam)
        depth_f = cam.project(C)[:, 2]
        front = np.where(ids >= 0, depth_f[np.maximum(ids, 0)], np.inf)
        from scipy.ndimage import minimum_filter
        seen = np.zeros(len(F), bool); seen[ids[ids >= 0]] = True
        sel = np.flatnonzero(kind2 == kk)
        px = cam.project(C[sel]); ix = np.clip(np.round(px[:, 0]).astype(int), 0, 1039); iy = np.clip(np.round(px[:, 1]).astype(int), 0, 1039)
        hidden = ~seen[sel] & (px[:, 2] > front[iy, ix] + 0.06)
        x, y = field_eye(C[sel])
        band = (y >= ef["Un"](x)) & (y < ef["Un"](x) + ef["lw"](x) + 0.02)
        flip = hidden & band & (L2[sel] == kc.BLACK)
        hid_n += int(flip.sum()); L2[sel[flip]] = kc.SKIN
    del lk
    # island cleanup in the zones (C9 specks with the zones as the only may-set): a black / white / skin piece
    # smaller than ISLAND mm2 made by the design on the lid-fold sculpt -> the label of its longest shared border
    L2, isl = clean_islands(V, F, L2, kind2 > 0)
    nv0 = len(z["v"])        # old vertices bit-exact (no frame round trip), new cut vertices appended
    v_out = np.concatenate([z["v"], hc.r1e.to_part(V[nv0:], who).astype(z["v"].dtype)])
    np.savez(kc.WORK / f"{who}_k.npz", v=v_out, f=F.astype(z["f"].dtype), l=L2.astype(z["l"].dtype), cap=cap2)
    np.save(kc.WORK / f"{who}_k_parent.npy", par2); np.save(kc.WORK / f"{who}_k_kind.npy", kind2)
    info = dict(cuts=ncut, faces=[int(len(z["f"])), int(len(F))], verts=[int(len(z["V"])), int(len(V))],
                eyes={s: dict(lo_a=d["lo_a"], hi_a=d["hi_a"], ica=d["ica"], icb=d["icb"], ir=d["ir"], ir_fit=d["ir_fit"], ica_fit=d["ica_fit"],
                              corners_new=[EF[s]["c_lo"], EF[s]["c_hi"]], corner_lift=d["ct"]) for s, d in eyes.items()},
                hidden_fold_lash_to_skin=hid_n, islands=isl, brows={s: dict(w_mean=float(d["w"].mean()), wn_mean=float(d["wn"].mean())) for s, d in brows.items()})
    json.dump(info, open(kc.WORK / f"cut_{who}.json", "w"), indent=1)
    print(who, json.dumps(info), flush=True)


if __name__ == "__main__":
    for who in (sys.argv[1:] or ["groom", "bride"]):
        run(who)
