"""B1 experiments on a crop: designed planar line for the black wedge edge at her right temple.
usage: exp.py VARIANT [render]"""
import sys, json, time
from pathlib import Path
import numpy as np, cv2
H = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2])); sys.path.insert(0, str(H.parents[2] / "scripts"))
import r6, cut, speed
import turn
from pipeline import fixtures as FX
from pipeline.model import Model
from look import Look, label

CIRC = json.load(open(H.parent / "circles.json"))
FXB1 = [f for f in CIRC["fixtures"] if f["id"].startswith("r6.B1")][0]
C = np.asarray(FXB1["at"])
HEX = list(CIRC["palette"].values())


def crop(d, r=5.0):
    cen = speed.face_geometry(d["v"], d["f"])[0]
    Vs, Fs, fid, vid = speed.crop(d["v"], d["f"], C, r, cen)
    sub = {"v": Vs.astype(np.float64), "f": Fs.astype(np.int64)}
    for k in ("l", "cap", "src", "protect"):
        sub[k] = d[k][fid]
    return sub


def check(sub, ids=("r6.B1",)):
    m = Model(sub["v"].astype(np.float32), sub["f"].astype(np.int32), sub["l"].astype(np.int16), HEX, source="crop")
    out = []
    for fx in CIRC["fixtures"]:
        if any(fx["id"].startswith(i) for i in ids):
            r = FX.check_one(m, fx, CIRC["palette"]); out.append(r)
            print(f"  {r['status']:5s} {fx['id']}: {r['detail']}")
    return out


def chain(sub):
    r, chs, ids = turn.analyse(sub["v"], sub["f"], sub["l"].astype(np.int64), FXB1)
    c = [c for c in chs if not c["frag"]]
    return r, c


def plane_cut(sub, S, E, n, band=0.45, t_lo=-0.2, t_hi=0.2, poly=None, log=print, black_side=None):
    """faces within `band` of the old polyline `poly` (and t in [t_lo, |SE| + t_hi] along S->E): black on one side of the
    plane through S, E containing n, skin on the other; conforming cut along the plane."""
    V, F, L = sub["v"], sub["f"], sub["l"]
    u = (E - S) / np.linalg.norm(E - S); w = np.cross(n, u); w /= np.linalg.norm(w)
    cen = V[F].mean(1)
    from scipy.spatial import cKDTree
    Q, _ = __import__("pipeline.boundary", fromlist=["x"])._resample(poly, False)
    dpoly, _ = cKDTree(Q).query(cen)
    t = (cen - S) @ u
    reg = (dpoly < band) & (t > t_lo) & (t < np.linalg.norm(E - S) + t_hi) & np.isin(L, [r6.SKIN, r6.BLACK]) \
        & ~sub["protect"] & ~sub["cap"]
    s = (V - S) @ w
    # which side is black: majority of old black faces in the region
    sf = (cen - S) @ w
    sgn = np.sign(np.mean(sf[reg & (L == r6.BLACK)]) - np.mean(sf[reg & (L == r6.SKIN)])) if black_side is None else black_side
    s = s * sgn
    sv = np.full(len(V), np.nan); vm = np.zeros(len(V), bool); vm[F[reg].ravel()] = True; sv[vm] = s[vm]
    nf0 = len(F)
    V2, F2, arrs, ncut = cut.split(V, F, sv, [L, sub["cap"], sub["src"], sub["protect"], reg])
    L2, cap2, src2, prot2, reg2 = arrs
    s2 = np.full(len(V2), np.nan); s2[:len(V)] = sv; s2[len(V):] = 0.0
    m = np.nanmean(np.where(np.isfinite(s2[F2]), s2[F2], np.nan), 1)
    L2 = L2.copy(); old = L2.copy()
    L2[reg2 & (m > 0)] = r6.BLACK; L2[reg2 & (m < 0)] = r6.SKIN
    _, ar = r6.normals(V2, F2)
    info = dict(region=int(reg.sum()), cut=int(ncut), added=len(F2) - nf0,
                to_black_mm2=round(float(ar[(old == r6.SKIN) & (L2 == r6.BLACK)].sum()), 4),
                to_skin_mm2=round(float(ar[(old == r6.BLACK) & (L2 == r6.SKIN)].sum()), 4))
    log(f"    plane cut: {info}")
    out = dict(sub); out.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    return out, info


def render(sub_list, names, out, p=None, half=2.8, yaws=(0, 35, -35, -60), elev=0, W=360):
    p = C if p is None else p
    rows = []
    lk0 = Look(sub_list[0]["v"], sub_list[0]["f"], sub_list[0]["l"])
    rows.append(np.concatenate([label(lk0.shot(p, half, y, elev, W, "grey")[0], f"grey y{y}") for y in yaws], 1))
    for s, nm in zip(sub_list, names):
        lk = Look(s["v"], s["f"], s["l"])
        rows.append(np.concatenate([label(lk.shot(p, half, y, elev, W, "flat")[0], f"{nm} y{y}") for y in yaws], 1))
    cv2.imwrite(out, np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == "__main__":
    t0 = time.time()
    d = r6.load(H / "out" / "bride.npz"); sub = crop(d)
    print(f"crop {len(sub['f'])} faces, {time.time() - t0:.1f} s")
    check(sub)
    r, cs = chain(sub); c = cs[0]
    S, E, n = c["P"][0], c["P"][-1], c["n"]
    var = sys.argv[1] if len(sys.argv) > 1 else "a"
    if var == "a":
        s2, info = plane_cut(sub, S, E, n, poly=c["P"])
    check(s2)
    r2, cs2 = chain(s2)
    for cc in cs2:
        print(f"  chain {cc['len']:.2f} mm turn {cc['turn']:.3f} net {cc['net']:.3f}")
    print("edges", r6.edge_stats(s2["f"]), "vs", r6.edge_stats(sub["f"]))
    if len(sys.argv) > 2:
        render([sub, s2], ["before", "after"], str(H / "work" / "b1k" / f"exp_{var}.jpg"))
        render([sub, s2], ["before", "after"], str(H / "work" / "b1k" / f"exp_{var}_low.jpg"), elev=-45)
    print(f"{time.time() - t0:.1f} s")


def envelope(sub, c, n, rad=0.55, half=0.9, ppm=300, r_close=0.05, r_open=0.07, blur=0.04, log=print, dbg=None):
    """view-based clean-up of the black|skin edge in a small window (along -n): skin slivers between black pieces filled
    (closing), black teeth removed (opening), mask blurred; protected faces and white never change."""
    import hmap, relief
    from scipy import ndimage as ndi
    V, F, L = sub["v"], sub["f"], sub["l"]; cen = V[F].mean(1)
    sel = r6.ball(V, F, c, 1.6 * half, cen)
    pr = hmap.Proj(V, F, c, n, [0, 0, 1], half, ppm, sel)
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0)
    lab = np.where(ok, L[fid], -1); prot = ok & sub["protect"][fid]
    blk = lab == r6.BLACK; wht = lab == r6.WHITE; other = ok & ~np.isin(lab, [r6.SKIN, r6.BLACK])
    disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r * ppm) + 1,) * 2)
    A = cv2.morphologyEx(blk.astype(np.uint8), cv2.MORPH_CLOSE, disc(r_close)) > 0
    if r_open > 0:
        A = cv2.morphologyEx(A.astype(np.uint8), cv2.MORPH_OPEN, disc(r_open)) > 0
    A = A | (blk & prot)
    A = (ndi.gaussian_filter(A.astype(np.float32), blur * ppm) > 0.5)
    A = (A & ~other) | (blk & prot)
    yy, xx = np.mgrid[0:pr.W, 0:pr.W]
    win = (xx - pr.W / 2) ** 2 + (yy - pr.W / 2) ** 2 < (rad * ppm) ** 2
    A = np.where(win, A, blk)
    may = sel & np.isin(L, [r6.SKIN, r6.BLACK]) & ~sub["protect"] & ~sub["cap"] & r6.ball(V, F, c, rad, cen)
    if dbg:
        im = np.zeros((pr.W, pr.W, 3), np.uint8); im[lab == r6.SKIN] = (170, 190, 230); im[blk] = (30, 30, 30)
        im[wht] = (255, 255, 255); im[blk & prot] = (130, 70, 130)
        im[A & ~blk] = (0, 0, 255); im[~A & blk & ok] = (255, 200, 0)
        cv2.circle(im, (pr.W // 2, pr.W // 2), int(rad * ppm), (0, 200, 0), 1)
        cv2.imwrite(dbg, im)
    chg = float(((A != blk) & ok & win).sum()) / ppm ** 2
    s2, added = relief.paint_h(sub, pr, A, pr.H, r6.BLACK, r6.SKIN, may, ppm, t0=-10.0, m_out=0.01, m_in=0.0, deep=0.3,
                               ring_mm=0.2, out_faces=may & (L == r6.BLACK), log=log)
    log(f"    envelope: {chg:.4f} mm2 changed in view, +{added} faces")
    return s2, dict(changed_mm2=round(chg, 4), faces_added=added)


def boundary_from(sub, S, E, back_mm, R=3.5):
    """walk the skin|black boundary from S away from E by back_mm of arc length -> (point, the polyline walked)."""
    from pipeline import boundary as B
    V, F, L = sub["v"], sub["f"], sub["l"]
    cen = V[F].mean(1); ids = np.flatnonzero(np.linalg.norm(cen - C, axis=1) < R)
    topo = B.Topo(V, F, ids)
    eid = B.pair_edges(topo, L[ids].astype(np.int64), r6.SKIN, r6.BLACK)
    best = None
    for ch in B._chains(topo.ev[eid], topo.V):
        P = topo.V[ch]; dS = np.linalg.norm(P - S, axis=1)
        if dS.min() < 1e-3 and (best is None or len(P) > len(best)):
            best = P
    P = best; i = int(np.argmin(np.linalg.norm(P - S, axis=1))); j = int(np.argmin(np.linalg.norm(P - E, axis=1)))
    step = -1 if j > i else 1
    acc = 0.0; k = i; walked = [P[i]]
    while 0 <= k + step < len(P) and acc < back_mm:
        acc += np.linalg.norm(P[k + step] - P[k]); k += step; walked.append(P[k])
    return P[k], np.array(walked)


def plane_cut2(sub, S, E, n, polys, band=0.45, t_lo=-0.05, t_hi=0.2, log=print):
    """like plane_cut, region = faces within band of any of the polylines (old boundary pieces) and of the new chord."""
    from scipy.spatial import cKDTree
    from pipeline import boundary as B
    V, F, L = sub["v"], sub["f"], sub["l"]
    u = (E - S) / np.linalg.norm(E - S); w = np.cross(n, u); w /= np.linalg.norm(w)
    cen = V[F].mean(1)
    Q = np.concatenate([B._resample(p, False)[0] for p in polys] + [B._resample(np.stack([S, E]), False)[0]])
    dpoly, _ = cKDTree(Q).query(cen)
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
    with np.errstate(all="ignore"):
        m = np.nanmean(np.where(np.isfinite(s2[F2]), s2[F2], np.nan), 1)
    L2 = L2.copy(); old = L2.copy()
    L2[reg2 & (m > 0)] = r6.BLACK; L2[reg2 & (m < 0)] = r6.SKIN
    _, ar = r6.normals(V2, F2)
    info = dict(region=int(reg.sum()), cut=int(ncut), added=len(F2) - nf0,
                to_black_mm2=round(float(ar[(old == r6.SKIN) & (L2 == r6.BLACK)].sum()), 4),
                to_skin_mm2=round(float(ar[(old == r6.BLACK) & (L2 == r6.SKIN)].sum()), 4))
    log(f"    plane cut2: {info}")
    out = dict(sub); out.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    return out, info
