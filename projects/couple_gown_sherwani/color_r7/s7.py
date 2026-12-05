"""Round 7 chain (owner 2026-12-05 "Hairs looks jagged", 8 circles): r6 out -> r7 out.
usage: python s7.py IN_DIR OUT_DIR [bride|groom ...]      (run from color_r7, PYTHONPATH=../../..:../../../scripts)

Order per part: spot fixes first (they move edges onto the sculpt or replace them), then the global designed smoothing
of every hair / beard edge (csmooth: chain Gaussian along arc length, cut along the smoothed curve), then specks.
Every step works on a crop and is spliced back (crop.on_crop refuses if the crop border changed).

bride
  b1  her left temple hairline beside the eye (circle bride-1): snapview snap on the sculpt crease (views 0 / +35)
      + region vote, specks, then csmooth sigma 0.25 in a 2.8 mm ball
  b2  her right upper lash, inner end (bride-2): taper.py rounds the blunt cut-off end into a taper (designed eye:
      the changed faces are marked protected); black / skin specks along the inner corner (incl. protected black
      dots between the white and the skin) -> neighbour label
  b3  her right ear (bride-3): earring outline on the crease holes round the ring + pendant (relief.paint_h); the
      sculpted hair lock hanging in front of the ear painted black on its crease outline with its side walls down to
      0.05 mm above the cheek (thin-plate base); gold / black specks < 0.7 mm2 round the ear -> neighbour label
  b4  her left armhole seam (bride-4): csmooth sigma 0.35 along the visible part of the seam (a 0.8 mm tube from the
      armpit front to just above the fold under the arm); no snap (the seam is on the crease already)
  b5  her right gown flank under the cape (bride-5): the 219 mm2 skin patch (texture bleed, borders only gold) -> gold
  bh  every black|skin edge of the head z 70..125 (hairline, temples, neck, lock): specks 0.3 mm2, csmooth sigma 0.35;
      her two brows (designed in r6) + 0.4 mm round them stay fixed; pieces < 1 mm2 the cut pinched off -> neighbour
  bj  her left jaw underside (hair|skin edge across a smooth dome, no crease): csmooth sigma 0.8 in a 3 mm ball
groom
  gh  hairline z 99.5..125 (groom-1: whole forehead hairline): specks 0.3, csmooth sigma 0.5 (brows excluded)
  gb  beard z 84..99.5 (groom-2, groom-3: cheek / jaw / sideburn / moustache edges): specks 0.3, csmooth sigma 0.4
  ge  ears: black specks < 0.1 mm2 in his right ear's crease, black blots < 0.6 mm2 behind his left ear (no sculpt)
  design faces (protected non-skin + protected within 1.5 mm of them) never change; the big r5u eye windows' cheek
  skin may (they are skin, not design).
"""
import sys, os, json, time
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
import cv2
import r6, crop, csmooth, taper, hmap, relief

BLACK, SKIN, WHITE, GOLD = r6.BLACK, r6.SKIN, r6.WHITE, r6.GOLD


def ball(sub, c, r):
    return r6.ball(sub["v"], sub["f"], c, r)


def specks(sub, c, r, labels, mm2, keep, log):
    V, F = sub["v"], sub["f"]
    reg = np.linalg.norm(V[F].mean(1) - np.asarray(c, float), axis=1) < r
    s = dict(sub); s["l"] = r6.clean_specks(V, F, sub["l"], reg, labels, mm2, keep=keep, log=log)
    return s


# ---------------------------------------------------------------- bride
def b1(sub, log):
    from s_hair import run as run_spot
    sp = dict(c=(4.0, -10.3, 96.2), half=2.6, ppm=80, yaws=(0, 35), elev=0, er=(0.3, 0.2), sm=0.1, vote=0.65, speck=0.5)
    sub, rep = run_spot(sub, "b1", sp, None, log=log)
    cen = sub["v"][sub["f"]].mean(1)
    reg = r6.ball(sub["v"], sub["f"], (4.0, -10.3, 96.2), 2.8, cen)
    fixed = r6.design_fixed(sub["v"], sub["f"], sub["protect"], grow=0.15, cen=cen)
    sub, info = csmooth.smooth_line(sub, reg, BLACK, SKIN, sigma=0.25, select=lambda ch: ch["length"] > 1.0, name="b1",
                                    fixed=fixed, speck=0.1, log=log)
    return sub


def b2(sub, log):
    C = np.array([-8.36, -14.96, 92.58])
    sub, info = taper.taper(sub, C, r_win=0.9, sigma=0.3, name="b2 lash end", log=log)
    return specks(sub, (-8.6, -14.6, 92.3), 2.2, [BLACK, SKIN], 0.05, sub["cap"], log)


def b3_earring(sub, log):
    V, F, L = sub["v"], sub["f"], sub["l"]; cen = V[F].mean(1)
    near = r6.ball(V, F, (-21.0, -10.5, 87.0), 4.5, cen)
    g = near & (L == GOLD)
    comp, n = r6.components(F, g); idx = np.flatnonzero(g); _, ar = r6.normals(V, F)
    big = np.argmax(np.bincount(comp[idx], ar[idx], n)); seedf = np.zeros(len(F), bool); seedf[idx[comp[idx] == big]] = True
    nrm = relief.frame_normal(V, F, seedf); cc = cen[seedf].mean(0); ppm = 80
    sel = r6.ball(V, F, cc, 7, cen)
    pr = hmap.Proj(V, F, cc, nrm, [0, 0, 1], 4.0, ppm, sel)
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0); lab = np.where(ok, L[fid], -1)
    seed = ok & seedf[fid]
    B0, rel, peak = relief.trace(pr.H, seed, np.zeros_like(ok), ppm, dil=0.8, frac=0.2)
    cr = hmap.crease(pr.H, ppm, 0.03); cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 20).astype(np.float32), (0, 0), 1.0)
    lb, k = ndi.label(~(cr > 3.0))
    ids = sorted(set(int(lb[y, x]) for x, y in [(302, 150), (250, 150), (370, 150)]) - {0})
    Bm = ndi.binary_fill_holes(ndi.binary_closing(np.isin(lb, ids), iterations=6)) & ok
    Bm = ndi.gaussian_filter(Bm.astype(np.float32), 1.5) > 0.5
    other = ok & (lab != GOLD) & (lab >= 0)
    _, (iy, ix) = ndi.distance_transform_edt(~other, return_indices=True)
    lab_out = np.where(ok, lab[iy, ix], -1).astype(np.int16)
    may = sel & ~sub["protect"] & ~sub["cap"]
    s2, added = relief.paint_h(sub, pr, Bm, pr.H - rel, GOLD, lab_out, may, ppm, t0=0.06, m_out=0.03, m_in=0.12,
                               ring_mm=0.6, deep=1.0, out_faces=seedf | (near & (L == GOLD)), log=log)
    log(f"    b3 earring: outline {Bm.sum() / ppm**2:.2f} mm2, +{added} faces")
    return s2


def b3_lock(sub, log, C=(-20.3, -11.7, 89.6), THR=3.0, T0=0.05):
    C = np.asarray(C, float)
    V, F, L = sub["v"], sub["f"], sub["l"]; cen = V[F].mean(1)
    near = r6.ball(V, F, C, 2.0, cen)
    nrm = relief.frame_normal(V, F, near); ppm = 100
    sel = r6.ball(V, F, C, 5, cen)
    pr = hmap.Proj(V, F, C, nrm, [0, 0, 1], 2.4, ppm, sel)
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0); lab = np.where(ok, L[fid], -1)
    cr = hmap.crease(pr.H, ppm, 0.03); cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 20).astype(np.float32), (0, 0), 1.0)
    lb, k = ndi.label(~(cr > THR) & ok)
    lid = int(lb[250, 210])
    Bm = ndi.binary_fill_holes(ndi.binary_closing(lb == lid, iterations=6)) & ok
    Bm = ndi.gaussian_filter(Bm.astype(np.float32), 1.5) > 0.5
    blk = ok & (lab == BLACK)
    blk_h = blk & ~ndi.binary_dilation(lb == lid, iterations=int(0.05 * ppm))
    bl, nb = ndi.label(blk_h); szb = ndi.sum(blk_h, bl, range(1, nb + 1))
    hair = np.isin(bl, 1 + np.flatnonzero(szb > 0.5 * ppm**2))
    Bm = Bm | (ndi.binary_dilation(Bm, iterations=int(0.3 * ppm)) & hair)
    Bm = (ndi.binary_closing(Bm | hair, iterations=int(0.15 * ppm)) & ndi.binary_dilation(Bm, iterations=int(0.4 * ppm)) & ok) | Bm
    Bm = ndi.gaussian_filter(Bm.astype(np.float32), 1.0) > 0.5
    lab_out = np.where(ok & blk & ~hair & ~Bm, SKIN, -1).astype(np.int16)
    may = sel & ~sub["protect"] & ~sub["cap"] & np.isin(L, [BLACK, SKIN])
    Mk = ndi.binary_dilation(Bm, iterations=int(0.3 * ppm)) & ~hair
    base = hmap.biharm(pr.H, Mk)
    s2, added = relief.paint_h(sub, pr, Bm, base, BLACK, lab_out, may, ppm, t0=T0, m_out=0.2, m_in=0.1,
                               ring_mm=0.5, deep=1.2, log=log)
    log(f"    b3 lock: outline {Bm.sum() / ppm**2:.2f} mm2 (crease component {(lb == lid).sum() / ppm**2:.2f}), +{added} faces")
    return s2


def b4(sub, log, C=(3.0, 4.0, 66.0), R=7.0, sig=0.35, tube=0.8,
       A0=(1.74, 2.22, 68.08), A1=(4.40, 3.19, 64.64)):
    """her left armhole seam (circle bride-4): one designed smooth line along the VISIBLE part of the gold|skin seam
    only (a tube round the seam chain from the armpit front A0 down to A1, just above the fold under the arm, where the
    normals turn ~120 deg in 0.4 mm and a smoothed curve breaks into teeth). No snap: the r6 seam already sits on the
    crease (a snapview snap moved it < 0.1 mm and left gold specks at its window edges, run s7c)."""
    import audit
    V, F, L = sub["v"], sub["f"], sub["l"]; cen = V[F].mean(1); C = np.asarray(C, float)
    box = np.r_[C - R, C + R][[0, 3, 1, 4, 2, 5]]
    chs = [c for c in audit.chains(V, F, L, GOLD, SKIN, box) if c["length"] > 10]
    P = max(chs, key=lambda c: c["length"])["P"]
    i0 = int(np.argmin(np.linalg.norm(P - np.asarray(A0), axis=1))); i1 = int(np.argmin(np.linalg.norm(P - np.asarray(A1), axis=1)))
    seg = P[min(i0, i1):max(i0, i1) + 1]
    dd, _ = cKDTree(seg).query(cen, distance_upper_bound=tube)
    fixed = r6.design_fixed(V, F, sub["protect"], grow=0.15, cen=cen)
    sub, info = csmooth.smooth_line(sub, np.isfinite(dd), GOLD, SKIN, sigma=sig, select=lambda ch: ch["length"] > 2.0,
                                    name="b4 seam", fixed=fixed, speck=0.1, log=log)
    V, F = sub["v"], sub["f"]; cen = V[F].mean(1)
    dd, _ = cKDTree(seg).query(cen, distance_upper_bound=tube + 0.3)
    sub = dict(sub); sub["l"] = r6.clean_specks(V, F, sub["l"], np.isfinite(dd), [GOLD, SKIN], 0.1, keep=sub["cap"], log=log)
    return sub


def b5(d, log, seed=(-18.19, -4.05, 55.71)):
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1); _, ar = r6.normals(V, F)
    fa, fb = r6.adjacency(F); same = (L[fa] == L[fb]) & (L[fa] == SKIN)
    g = coo_matrix((np.ones(same.sum(), bool), (fa[same], fb[same])), shape=(len(F), len(F)))
    n, comp = connected_components(g, directed=False)
    j = np.flatnonzero(L == SKIN); k = j[np.argmin(np.linalg.norm(cen[j] - np.array(seed), axis=1))]
    m = comp == comp[k]
    e = m[fa] ^ m[fb]; other = np.where(m[fa[e]], fb[e], fa[e])
    nbl = np.unique(L[other]); area = float(ar[m].sum())
    if not (100 < area < 300) or set(nbl.tolist()) != {GOLD} or (d["protect"][m] | d["cap"][m]).any():
        log(f"    b5 flank: SKIPPED (area {area:.1f}, neighbours {nbl})"); return d, 0.0
    L = L.copy(); L[m] = GOLD; d = dict(d); d["l"] = L
    log(f"    b5 flank: {m.sum()} faces, {area:.1f} mm2 skin -> gold (z {cen[m, 2].min():.1f}..{cen[m, 2].max():.1f})")
    return d, area


BRIDE_BROWS = ((-7.4, -18.0, 99.9), (0.4, -14.5, 98.5))     # her right, left brow (designed in r6: s_brows*.py)


def brow_mask(sub, cen, grow=0.4, max_mm2=30.0, log=print):
    """the bride's two brows (black islands in the skin, designed in r6) + every face within `grow` mm of them: fixed
    in bh (run s7d smoothed their outlines with the hair: a black sliver under her right brow, a notched left brow end)"""
    V, F, L = sub["v"], sub["f"], sub["l"]; _, ar = r6.normals(V, F)
    blk = L == BLACK
    near = np.zeros(len(F), bool)
    for c in BRIDE_BROWS:
        near |= r6.ball(V, F, c, 4.0, cen)
    comp, n = r6.components(F, blk & near)
    idx = np.flatnonzero(blk & near); area = np.bincount(comp[idx], ar[idx], n)
    out = np.zeros(len(F), bool)
    for c in BRIDE_BROWS:
        j = idx[np.argmin(np.linalg.norm(cen[idx] - np.asarray(c), axis=1))]
        k = comp[j]
        if area[k] > max_mm2:
            raise RuntimeError(f"brow at {c}: black piece {area[k]:.1f} mm2 (joined to the hair?)")
        out[idx[comp[idx] == k]] = True
        log(f"    brow at {c}: {area[k]:.2f} mm2 fixed")
    pi = np.flatnonzero(out)
    dd, _ = cKDTree(cen[pi]).query(cen, distance_upper_bound=grow)
    return np.isfinite(dd)


def bh(sub, log, sig=0.35):
    cen = sub["v"][sub["f"]].mean(1)
    reg = (cen[:, 2] > 70) & (cen[:, 2] < 125)
    fixed = r6.design_fixed(sub["v"], sub["f"], sub["protect"], grow=0.15, cen=cen) | brow_mask(sub, cen, log=log)
    L = r6.clean_specks(sub["v"], sub["f"], sub["l"], reg, [BLACK, SKIN], 0.3, keep=fixed | sub["cap"], log=log)
    sub = dict(sub); sub["l"] = L
    s2, info = csmooth.smooth_line(sub, reg, BLACK, SKIN, sigma=sig, select=lambda c: c["length"] > 2.0,
                                   name="bh bride hair", fixed=fixed, artefact=1.0, log=log)
    return s2, info


def bj(sub, log, c=(-0.4, -2.4, 82.0)):
    """her left jaw underside: the hair|skin edge crosses a smooth dome (no crease): one long designed curve"""
    cen = sub["v"][sub["f"]].mean(1)
    reg = r6.ball(sub["v"], sub["f"], c, 3.0, cen)
    fixed = r6.design_fixed(sub["v"], sub["f"], sub["protect"], grow=0.15, cen=cen)
    s2, info = csmooth.smooth_line(sub, reg, BLACK, SKIN, sigma=0.8, ramp=0.8, select=lambda ch: ch["length"] > 1.5,
                                   name="bj jaw", fixed=fixed, speck=0.1, log=log)
    return s2


def bride_chain(d, log=print):
    rep = {}; T = {}
    t = time.time(); d, _ = crop.on_crop(d, (4.0, -10.3, 96.2), 1.6 * 2.6 + 3, lambda s: b1(s, log), log=log); T["b1"] = time.time() - t
    t = time.time(); d, _ = crop.on_crop(d, (-8.36, -14.96, 92.58), 4.0, lambda s: b2(s, log), log=log); T["b2"] = time.time() - t
    t = time.time(); d, _ = crop.on_crop(d, (-22.18, -9.33, 85.8), 8.0, lambda s: b3_earring(s, log), log=log)
    d, _ = crop.on_crop(d, (-20.3, -11.7, 89.6), 6.0, lambda s: b3_lock(s, log), log=log)
    keep = lambda s: s["protect"] | s["cap"]
    d, _ = crop.on_crop(d, (-21.3, -9.5, 87.8), 6.5, lambda s: specks(s, (-21.3, -9.5, 87.8), 4.6, [GOLD, BLACK], 0.7, keep(s), log), log=log)
    T["b3"] = time.time() - t
    t = time.time(); d, _ = crop.on_crop(d, (3.0, 4.0, 66.0), 8.5, lambda s: b4(s, log), log=log); T["b4"] = time.time() - t
    t = time.time(); d, rep["b5_mm2"] = b5(d, log); T["b5"] = time.time() - t
    t = time.time(); box = {}
    def fh(s):
        s2, info = bh(s, log); box["info"] = info; return s2
    d, _ = crop.on_crop(d, (-8, -4, 92), 25.0, fh, log=log); T["bh"] = time.time() - t
    rep["bh"] = box.get("info")
    t = time.time(); d, _ = crop.on_crop(d, (-0.4, -2.4, 82.0), 6.0, lambda s: bj(s, log), log=log); T["bj"] = time.time() - t
    rep["seconds"] = {k: round(v, 1) for k, v in T.items()}
    return d, rep


# ---------------------------------------------------------------- groom
BROWS = np.array([[18.5, -14.0, 106.5], [31.0, -16.5, 108.5]])


def design_prot(sub, grow=1.5):
    """protected faces that belong to the eye design: protected non-skin faces + protected faces within grow mm of them
    (the r5u eye windows also protect a lot of plain cheek skin: that may change)"""
    V, F, L, P = sub["v"], sub["f"], sub["l"], sub["protect"]
    cen = V[F].mean(1)
    core = P & (L != SKIN)
    out = core.copy()
    pi = np.flatnonzero(P & ~core)
    if len(pi) and core.any():
        dd, _ = cKDTree(cen[core]).query(cen[pi], distance_upper_bound=grow)
        out[pi[np.isfinite(dd)]] = True
    return out


def g_run(sub, zlo, zhi, sig, name, log, excl_brows=True, speck=0.3):
    cen = sub["v"][sub["f"]].mean(1)
    dp = design_prot(sub)
    reg = (cen[:, 2] > zlo) & (cen[:, 2] < zhi)
    L = r6.clean_specks(sub["v"], sub["f"], sub["l"], reg, [BLACK, SKIN], speck, keep=dp | sub["cap"], log=log)
    sub = dict(sub); sub["l"] = L
    def sel(c):
        if c["length"] < 3:
            return False
        if excl_brows:
            dd = np.min(np.linalg.norm(c["P"][:, None] - BROWS[None], axis=2), 1)
            if (dd < 6.0).all():
                return False
        return True
    s2, info = csmooth.smooth_line(sub, reg, BLACK, SKIN, sigma=sig, select=sel, name=name, fixed=dp, artefact=1.0, log=log)
    # after the cut: islands the smoothed curve left on the wrong side (G1 fixture found 3, 0.02-0.24 mm2)
    cen = s2["v"][s2["f"]].mean(1)
    reg = (cen[:, 2] > zlo) & (cen[:, 2] < zhi)
    s2 = dict(s2)
    s2["l"] = r6.clean_specks(s2["v"], s2["f"], s2["l"], reg, [BLACK, SKIN], speck, keep=design_prot(s2) | s2["cap"], log=log)
    return s2, info


def groom_chain(d, log=print):
    rep = {}; T = {}; box = {}
    def fh(s):
        s2, info = g_run(s, 99.5, 125, 0.5, "gh hairline", log); box["gh"] = info; return s2
    def fb(s):
        s2, info = g_run(s, 84, 99.5, 0.4, "gb beard", log, excl_brows=False); box["gb"] = info; return s2
    t = time.time(); d, _ = crop.on_crop(d, (29, -3, 107), 20.0, fh, log=log); T["gh"] = time.time() - t
    t = time.time(); d, _ = crop.on_crop(d, (27, -6, 92), 15.0, fb, log=log); T["gb"] = time.time() - t
    t = time.time()
    for c, r, mm2 in (((14.6, 4.5, 99.5), 3.5, 0.1), ((41.4, -3.6, 98.9), 3.5, 0.6)):
        d, _ = crop.on_crop(d, c, r + 1.5, lambda s: specks(s, c, r, [BLACK], mm2, design_prot(s) | s["cap"], log), log=log)
    T["ge"] = time.time() - t
    rep.update(box); rep["seconds"] = {k: round(v, 1) for k, v in T.items()}
    return d, rep


if __name__ == "__main__":
    ind, outd = sys.argv[1], sys.argv[2]
    parts = sys.argv[3:] or ["bride", "groom"]
    os.makedirs(outd, exist_ok=True); os.makedirs("work", exist_ok=True)
    for p in parts:
        t0 = time.time()
        d = r6.load(f"{ind}/{p}.npz")
        nf0 = len(d["f"])
        d, rep = (bride_chain if p == "bride" else groom_chain)(d)
        r6.save(f"{outd}/{p}.npz", d)
        rep["faces"] = [nf0, len(d["f"])]; rep["total_s"] = round(time.time() - t0, 1)
        rep["edge_stats"] = r6.edge_stats(d["f"])
        json.dump(rep, open(f"work/s7_{p}.json", "w"), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
        print(p, "done", rep["total_s"], "s", rep["faces"], rep["edge_stats"])
    for p in ["bride", "groom"]:
        if p not in parts and not os.path.exists(f"{outd}/{p}.npz"):
            import shutil; shutil.copy(f"{ind}/{p}.npz", f"{outd}/{p}.npz")
