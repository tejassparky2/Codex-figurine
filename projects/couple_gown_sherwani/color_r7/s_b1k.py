"""(k) r6.B1, her right temple / outer eye corner: the edge of the black wedge (hair-black joining the hair strand to the
outer lash wing) as ONE designed straight line, plus the end of that line at the lower-lid flick.

What was left after (f2): the judged chain (4.4 mm, crossing the fixture's 2 mm circle from the hair-strand corner S
to the lower-lid flick base E) was a gentle S: +0.44 rad (hidden under the big lock, a W notch at S), -0.49 rad along
the visible temple, +0.32 rad at the flick: excess turning 0.99 rad = 0.22 rad/mm (limit 0.12).  Seen along the chain's
mean surface normal n (the temple faces Look yaw ~+31) it deviates from the straight chord S->E by at most 0.20 mm.

  L1  line: plane through S and E that CONTAINS n (so the curve has no turning about n, seen from n it is straight);
      faces within 0.45 mm of the old S..E chain (t along S->E in [-0.2, |SE| + 0.2]), unprotected skin / black:
      black on the eye side of the plane, skin on the other; conforming cut along the plane.  S is the sculpt's corner
      where the hanging strand's edge meets the big lock (top of the temple skin), E the flick base.
  L2  flick end, seen along n (window r 0.55 mm round the flick base): black teeth (< 0.14 mm) under the protected lash
      end opened away, skin slivers (< 0.1 mm) closed, mask blurred 0.04 mm, cut along it (relief.paint_h).
  L3  one 0.03 x 0.3 mm skin sliver between the lash end and the black lower-lid strip by the white (a steep wall
      facing +x, seen from the front only): closed from the front (window r 0.3 mm, no opening).
  L4  crumbs the L2 / L3 projected cuts leave on faces their view does not see (3 pieces < 1e-4 mm2) -> neighbour label.
Protected faces (designed eye) and white never change.
usage: s_b1k.py in_dir out_dir   (bride only; groom copied byte-identical)"""
import sys, json, time, shutil, warnings
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import r6, crop, cut, hmap, relief
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline import boundary as B
from pipeline import fixtures as FX

FXID = "r6.B1"
CROP_R = 5.0
FLICK = np.array([-15.62, -15.76, 92.76])          # L2 window centre (flick base)
SLIVER = np.array([-15.376, -15.421, 92.985])      # L3 window centre (front view)


def fixture():
    circ = json.load(open(r6.J / "circles.json"))
    return [f for f in circ["fixtures"] if f["id"].startswith(FXID)][0]


def judged_chain(sub, fx):
    """the skin|black chain the fixture judges -> points, mean normal (pipeline.boundary.raggedness's own normal)."""
    V, F, L = sub["v"], sub["f"], sub["l"].astype(np.int64)
    class M: pass
    m = M(); m.V, m.F, m.L = V, F, L
    ids = FX._judged(m, fx); topo = B.Topo(V, F, ids)
    eid = B.pair_edges(topo, L[ids], r6.SKIN, r6.BLACK)
    ev = topo.ev[eid]
    nrm = topo.normal[topo.fa[eid]] + topo.normal[topo.fb[eid]]
    vn = np.zeros((len(topo.V), 3)); np.add.at(vn, ev[:, 0], nrm); np.add.at(vn, ev[:, 1], nrm)
    best = None
    for ch in B._chains(ev, topo.V):
        P = topo.V[ch]; ln = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
        if best is None or ln > best[2]:
            n = vn[ch].sum(0); best = (P, n / np.linalg.norm(n), ln)
    return best


def plane_line(sub, S, E, n, poly, band=0.45, t_lo=-0.2, t_hi=0.2, log=print):
    V, F, L = sub["v"], sub["f"], sub["l"]
    u = (E - S) / np.linalg.norm(E - S); w = np.cross(n, u); w /= np.linalg.norm(w)
    cen = V[F].mean(1)
    dpoly, _ = cKDTree(B._resample(poly, False)[0]).query(cen)
    t = (cen - S) @ u
    reg = (dpoly < band) & (t > t_lo) & (t < np.linalg.norm(E - S) + t_hi) & np.isin(L, [r6.SKIN, r6.BLACK]) \
        & ~sub["protect"] & ~sub["cap"]
    sf = (cen - S) @ w
    sgn = np.sign(np.mean(sf[reg & (L == r6.BLACK)]) - np.mean(sf[reg & (L == r6.SKIN)]))
    s = ((V - S) @ w) * sgn
    sv = np.full(len(V), np.nan); vm = np.zeros(len(V), bool); vm[F[reg].ravel()] = True; sv[vm] = s[vm]
    nf0 = len(F)
    V2, F2, arrs, ncut = cut.split(V, F, sv, [L, sub["cap"], sub["src"], sub["protect"], reg])
    L2, cap2, src2, prot2, reg2 = arrs
    s2 = np.full(len(V2), np.nan); s2[:len(V)] = sv; s2[len(V):] = 0.0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        m = np.nanmean(np.where(np.isfinite(s2[F2]), s2[F2], np.nan), 1)
    L2 = L2.copy(); old = L2.copy()
    L2[reg2 & (m > 0)] = r6.BLACK; L2[reg2 & (m < 0)] = r6.SKIN
    _, ar = r6.normals(V2, F2)
    info = dict(region=int(reg.sum()), cut_faces=int(ncut), faces_added=len(F2) - nf0,
                to_black_mm2=round(float(ar[(old == r6.SKIN) & (L2 == r6.BLACK)].sum()), 4),
                to_skin_mm2=round(float(ar[(old == r6.BLACK) & (L2 == r6.SKIN)].sum()), 4),
                max_shift_mm=round(float(np.abs(((poly - S) @ w)).max()), 3))
    log(f"    L1 line: {info}")
    out = dict(sub); out.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    return out, info


def envelope(sub, c, n, rad, r_close, r_open, blur=0.04, half=0.9, ppm=300, name="", log=print):
    V, F, L = sub["v"], sub["f"], sub["l"]; cen = V[F].mean(1)
    sel = r6.ball(V, F, c, 1.6 * half, cen)
    pr = hmap.Proj(V, F, c, n, [0, 0, 1], half, ppm, sel)
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0)
    lab = np.where(ok, L[fid], -1); prot = ok & sub["protect"][fid]
    blk = lab == r6.BLACK; other = ok & ~np.isin(lab, [r6.SKIN, r6.BLACK])
    disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r * ppm) + 1,) * 2)
    A = cv2.morphologyEx(blk.astype(np.uint8), cv2.MORPH_CLOSE, disc(r_close)) > 0
    if r_open > 0:
        A = cv2.morphologyEx(A.astype(np.uint8), cv2.MORPH_OPEN, disc(r_open)) > 0
    A = A | (blk & prot)
    A = ndi.gaussian_filter(A.astype(np.float32), blur * ppm) > 0.5
    A = (A & ~other) | (blk & prot)
    yy, xx = np.mgrid[0:pr.W, 0:pr.W]
    win = (xx - pr.W / 2) ** 2 + (yy - pr.W / 2) ** 2 < (rad * ppm) ** 2
    A = np.where(win, A, blk)
    may = sel & np.isin(L, [r6.SKIN, r6.BLACK]) & ~sub["protect"] & ~sub["cap"] & r6.ball(V, F, c, rad, cen)
    chg = float(((A != blk) & ok & win).sum()) / ppm ** 2
    s2, added = relief.paint_h(sub, pr, A, pr.H, r6.BLACK, r6.SKIN, may, ppm, t0=-10.0, m_out=0.01, m_in=0.0, deep=0.3,
                               ring_mm=0.2, out_faces=may & (L == r6.BLACK), log=log)
    info = dict(changed_mm2_in_view=round(chg, 4), faces_added=added)
    log(f"    {name}: {info}")
    return s2, info


def specks(sub, centres, rad=0.9, max_mm2=0.001, log=print):
    """L4: same-label skin / black pieces under max_mm2 (unprotected, wholly within rad of a window centre) -> the
    skin / black label most of their edge neighbours carry.  The L2 / L3 projected cuts leave a few such crumbs on faces
    hidden from their view (the gate counted 3 more specks: 1.8e-5 .. 8.2e-5 mm2)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    V, F, L = sub["v"], sub["f"], sub["l"].copy(); cen = V[F].mean(1)
    near = np.min([np.linalg.norm(cen - c, axis=1) for c in centres], 0) < rad
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e.sort(1); fi = np.tile(np.arange(len(F)), 3)
    key = e[:, 0].astype(np.int64) * (len(V) + 1) + e[:, 1]; o = np.argsort(key, kind="stable"); k, f = key[o], fi[o]
    j = np.flatnonzero(k[1:] == k[:-1]); A, Bf = f[j], f[j + 1]
    same = L[A] == L[Bf]
    g = coo_matrix((np.ones(same.sum()), (A[same], Bf[same])), shape=(len(F),) * 2)
    _, lab = connected_components(g, directed=False)
    _, ar = r6.normals(V, F)
    area = np.bincount(lab, ar); allnear = np.bincount(lab, ~near) == 0
    ok = np.bincount(lab, sub["protect"] | sub["cap"] | ~np.isin(L, [r6.SKIN, r6.BLACK])) == 0
    out = []
    for c in np.flatnonzero((area < max_mm2) & allnear & ok):
        ff = lab == c
        nb = np.concatenate([Bf[ff[A] & ~ff[Bf]], A[ff[Bf] & ~ff[A]]])
        cnt = [np.sum(L[nb] == r6.SKIN), np.sum(L[nb] == r6.BLACK)]
        new = r6.SKIN if cnt[0] > cnt[1] else r6.BLACK
        if new != L[ff][0] and max(cnt) > 0:
            out.append(dict(at=np.round(cen[ff].mean(0), 3).tolist(), area_mm2=float(area[c]), to=int(new)))
            L[ff] = new
    log(f"    L4 specks: {len(out)} flipped {out}")
    s2 = dict(sub); s2["l"] = L
    return s2, dict(flipped=out)


def run(d, log=print):
    fx = fixture(); rep = {}

    def fn(sub):
        P, n, ln = judged_chain(sub, fx)
        S, E = P[0], P[-1]
        rep["chain_before"] = dict(S=np.round(S, 3).tolist(), E=np.round(E, 3).tolist(), n=np.round(n, 3).tolist(),
                                   length_mm=round(float(ln), 2))
        s1, rep["L1"] = plane_line(sub, S, E, n, P, log=log)
        s2, rep["L2"] = envelope(s1, FLICK, n, 0.55, 0.05, 0.07, name="L2 flick end", log=log)
        s3, rep["L3"] = envelope(s2, SLIVER, np.array([0, -1.0, 0]), 0.3, 0.04, 0.0, name="L3 sliver", log=log)
        s4, rep["L4"] = specks(s3, [FLICK, SLIVER], log=log)
        return s4
    t = time.time()
    d, _ = crop.on_crop(d, fx["at"], CROP_R, fn, log=log)
    rep["seconds"] = round(time.time() - t, 1)
    return d, rep


if __name__ == "__main__":
    a = sys.argv; ind, outd = Path(a[1]), Path(a[2]); outd.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    shutil.copy(ind / "groom.npz", outd / "groom.npz")
    d = r6.load(ind / "bride.npz"); nf = len(d["f"])
    d, rep = run(d)
    rep["faces"] = [nf, len(d["f"])]; rep["edges"] = r6.edge_stats(d["f"])
    print("bride edges", rep["edges"], "faces", nf, "->", len(d["f"]))
    r6.save(outd / "bride.npz", d)
    rep["seconds_total"] = round(time.time() - t0, 1)
    print(f"b1k: {rep['seconds_total']} s")
    json.dump(rep, open(outd / "b1k.json", "w"), indent=1, default=float)
