"""color_v8 l1 (stage 3, row 1, owner priority): planar-lash ENDS that taper cleanly into the lid corners.
The adopted planar lash (color_v8x m5 --planar, band 0.425 mm above the locked lid line) stops abruptly at the white's
u-extent and leaves the old sculpt/paint black beyond its ends (her right outer corner: flicks at yaw 45-60; his
lash-end teeth).  Per eye, in the head frame of color_v8x (xlib common.lid_envelope: lid line v_top(u), u0..u1):
  width w(u*) = W x (1 - (1 - x)^2), x = distance (along u) to the nearer end / T (T = 0.80 mm outer, 0.35 mm inner),
  so the band runs W wide and tapers to a point exactly at the lid corner;
  field s = w(u*) - D (D = in-plane distance to the lid curve, u* = its closest curve point), conforming cut at s = 0;
  region = faces within 2.6 mm of the iris, skin or black, NOT fixed (glasses), ABOVE the lid line or beyond the
  lid corners (u < u0, u > u1), and within 0.9 mm of the lid curve (brows lie further up): inside -> black, else skin.
White (the opening) and every face below the lid line are never changed.
usage: l1_lashends.py in.npz out.npz   [env L1_ENV = mesh for the lid line, default work/frozen_g1out.npz]  -> work/l1.json"""
import sys, json, os
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts")); sys.path.insert(0, str(H / "xlib/lib"))
import numpy as np, v8, meshops
import common as C
from scipy.spatial import cKDTree
from face_trace import cut_split

W = float(os.environ.get("L1_W", "0.425")); TOUT = float(os.environ.get("L1_TOUT", "0.80"))
TIN = float(os.environ.get("L1_TIN", "0.35")); DMAX = 0.9
DMAX_END = 1.3; ISL = 0.35
ENV = os.environ.get("L1_ENV", str(H / "work/frozen_g1out.npz"))
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
akeys = [k for k in ("parent",) if k in z]
rep = {}
for who, pid in (("groom", 0), ("bride", 1)):

    # the lid line the planar lash was built on (adopt.sh ran lid_envelope on frozen_g1out; on the painted result the
    # iris RANSAC of her right eye locks onto a wrong circle: u range 0.54 mm, valid 0.18)
    eyes = C.lid_envelope(C.crop(ENV, who), who)
    # fixed = C.fixed_mask rebuilt on the CURRENT mesh (a crop of the input file has stale face ids once the groom's
    # cuts have re-indexed the faces: that made the bride's first runs skip random faces)
    cen0 = V[F].mean(1)
    fixed = ~np.isin(L, [v8.SKIN, v8.BLACK, v8.WHITE])
    if who == "groom":
        il, ir = C.iris_centres(who)
        far = (np.linalg.norm(cen0 - il, axis=1) > 2.3) & (np.linalg.norm(cen0 - ir, axis=1) > 2.3)
        fixed |= prot & (L == v8.BLACK) & far & (per == pid)
    o = np.asarray(v8.heads()[who]["origin"], float)
    for e in eyes:
        c0, r_, u_ = e["c0"], e["r"], e["u"]
        gu = np.linspace(e["u0"], e["u1"], 3000); gv = np.interp(gu, e["grid"], e["vtop"])
        # outer end = the end farther from the face midline
        endu = [(c0 + r_ * e["u0"] - o) @ r_, (c0 + r_ * e["u1"] - o) @ r_]
        outer_is_u1 = abs(endu[1]) > abs(endu[0])
        t0 = gu - e["u0"]; t1 = e["u1"] - gu
        T0, T1 = (TIN, TOUT) if outer_is_u1 else (TOUT, TIN)
        x = np.minimum(np.clip(t0 / T0, 0, 1), np.clip(t1 / T1, 0, 1))
        wg = W * (1 - (1 - x) ** 2)
        tree = cKDTree(np.c_[gu, gv])
        cen = V[F].mean(1); qc = cen - c0; fu, fv = qc @ r_, qc @ u_
        Df, _ = tree.query(np.c_[fu, fv])
        # beyond the lid corners every skin/black face near the curve end is free (the old lash paint ran past the
        # white's extent: those pieces are the flicks); inside the u range only faces above the lid line
        # taper zones: the old end blobs also sit below the lid line (outside the white).  Free them, but NEVER the
        # painted iris (an earlier try without the iris guard cut skin into the iris): faces within iris r + 0.08 mm
        # of the iris centre (lid_envelope RANSAC circle, eye frame) stay as they are.
        icu, icv, icr = e["iris"][0], e["iris"][1], e["iris"][2]
        not_iris = np.hypot(fu - icu, fv - icv) > icr + 0.08
        taper = (fu < e["u0"] + T0) | (fu > e["u1"] - T1)
        above = ((fv > np.interp(fu, e["grid"], e["vtop"]) - 0.01) | (fu < e["u0"]) | (fu > e["u1"])
                 | (taper & not_iris))
        if fixed.any():                                                   # never open a skin gap against the frame
            dfx, _ = cKDTree(cen[fixed & (per == pid)]).query(cen, distance_upper_bound=0.35)
            above &= ~np.isfinite(dfx)
        beyond = (fu < e["u0"]) | (fu > e["u1"])
        R = ((per == pid) & (np.linalg.norm(qc, axis=1) < 3.0) & np.isin(L, [v8.SKIN, v8.BLACK]) & ~fixed & above
             & (Df < np.where(beyond, DMAX_END, DMAX)))
        # vertex field on vertices of R faces whose other faces are R or white
        nv = len(V)
        inR = np.zeros(nv, bool); inR[F[R].ravel()] = True
        # vertices next to faces outside R stay cuttable (their faces keep their labels); only fixed faces and other
        # colours freeze a vertex.  (Freezing every non-R neighbour left a jagged frontier at the band ends.)
        bad = np.zeros(nv, bool); bad[F[fixed | ~np.isin(L, [v8.SKIN, v8.BLACK, v8.WHITE])].ravel()] = True
        valid = inR & ~bad
        q = V - c0; uu, vv = q @ r_, q @ u_
        Dv, iv = tree.query(np.c_[uu, vv])
        s = np.where(valid, wg[iv] - Dv, np.nan)
        before = L.copy(); nf0 = len(F)
        V, F, outa, nc = cut_split(V, F, s, [L, per, prot, R.astype(np.int64), fixed.astype(np.int64)]
                                   + [z[k].astype(np.int64) for k in akeys], tmin=0.02)
        L, per, prot, R, fixed = outa[0], outa[1].astype(np.int64), outa[2].astype(bool), outa[3].astype(bool), outa[4].astype(bool)
        for k, arr in zip(akeys, outa[5:]):
            z[k] = arr
        s = np.concatenate([s, np.zeros(len(V) - len(s))])
        ok = R & np.isfinite(s[F]).all(1)
        newl = np.where(s[F].mean(1) > 0, v8.BLACK, v8.SKIN)
        _, ar = meshops.face_normals_areas(V, F)
        to_b = ok & (newl == v8.BLACK) & (L != v8.BLACK); to_s = ok & (newl == v8.SKIN) & (L == v8.BLACK)
        L[ok] = newl[ok]
        ends = {k: np.round(c0 + r_ * uk + u_ * float(np.interp(uk, e["grid"], e["vtop"])), 3).tolist()
                for k, uk in (("u0", e["u0"]), ("u1", e["u1"]))}
        rep[f"{who} {e['name']}"] = dict(ends_xyz=ends, outer_end="u1" if outer_is_u1 else "u0", u_range=[round(e["u0"], 2), round(e["u1"], 2)],
                                         region_faces=int(R.sum()), cut_faces=int(nc), skin_to_black_mm2=round(float(ar[to_b].sum()), 4),
                                         black_to_skin_mm2=round(float(ar[to_s].sum()), 4))
        print(who, e["name"], rep[f"{who} {e['name']}"], flush=True)
# leftovers: per eye zone (3.2 mm round each iris), black pieces < ISL mm2 that hold no fixed face -> skin, and skin
# pieces < 0.05 mm2 walled in by black -> black (the cut leaves fragments where a region edge crossed old paint)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
fa, fb, _ = meshops.face_adjacency(F, len(V)); _, ar = meshops.face_normals_areas(V, F)
cen = V[F].mean(1); zone = np.zeros(len(F), bool)
for who, pid in (("groom", 0), ("bride", 1)):
    for c0 in C.iris_centres(who):
        zone |= (per == pid) & (np.linalg.norm(cen - c0, axis=1) < 3.2)
clean = {}
for lab, to, amax in ((v8.BLACK, v8.SKIN, ISL), (v8.SKIN, v8.BLACK, 0.05)):
    m = zone & (L == lab)
    k = m[fa] & m[fb]
    n, cl = connected_components(coo_matrix((np.ones(k.sum()), (fa[k], fb[k])), shape=(len(F),) * 2), directed=False)
    cl = np.where(m, cl, -1)
    a = np.bincount(cl[m], ar[m], n)
    # a piece touching faces outside the zone is not a leftover (lash/iris/brow/hair run on)
    out_touch = np.zeros(n, bool)
    e1 = m[fa] & ~zone[fb]; out_touch[cl[fa[e1]]] = True
    e2 = m[fb] & ~zone[fa]; out_touch[cl[fb[e2]]] = True
    fx_touch = np.zeros(n, bool); fx_touch[cl[m & fixed]] = True
    if lab == v8.SKIN:   # only skin pieces with no non-black neighbour
        nb_other = np.zeros(n, bool)
        e3 = m[fa] & (L[fb] != v8.BLACK) & (L[fb] != v8.SKIN); nb_other[cl[fa[e3]]] = True
        e4 = m[fb] & (L[fa] != v8.BLACK) & (L[fa] != v8.SKIN); nb_other[cl[fb[e4]]] = True
        out_touch |= nb_other
    small = (a < amax) & ~out_touch & ~fx_touch
    f = m & small[np.maximum(cl, 0)]
    L[f] = to
    clean[f"{v8.NAMES[lab]}->{v8.NAMES[to]}"] = dict(pieces=int(small.sum()), mm2=round(float(ar[f].sum()), 4))
print("leftovers", clean)
rep["leftovers"] = clean
z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=per.astype(np.int8), protect=prot)
np.savez(sys.argv[2], **z)
json.dump(dict(W=W, T_outer=TOUT, T_inner=TIN, DMAX=DMAX, DMAX_END=DMAX_END, ISL=ISL, eyes=rep), open(H / "work/l1.json", "w"), indent=1)
