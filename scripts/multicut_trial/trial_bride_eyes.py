"""Real trial of scripts/multicut.py on the couple_green_saree color_v8 bride eyes (READ-ONLY inputs).
Crop faces within R mm of each iris (work/heads.json bride eye_l / eye_r), per-vertex scores = smoothed signed
indicators of the current labels, exact multi-label cut, splice back, metrics before/after, lit renders at 92 px/mm.
python scripts/multicut_trial/trial_bride_eyes.py [--passes 4] [--R 4] [--tmin 0.05]"""
import sys, json, time, argparse
from pathlib import Path
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
JOB = ROOT / "projects/couple_green_saree/color_v8"
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import multicut as MC

ap = argparse.ArgumentParser()
ap.add_argument("--R", type=float, default=4.0)
ap.add_argument("--passes", type=int, default=4)
ap.add_argument("--tmin", type=float, default=0.05)
ap.add_argument("--qmin", type=float, default=0.01)
ap.add_argument("--render", type=int, default=1)
ap.add_argument("--tag", default="")
ap.add_argument("--robust", type=int, default=1)
ap.add_argument("--sigma", type=float, default=0.0, help="mm; >0 = spatial Gaussian instead of Jacobi passes")
ap.add_argument("--dmax", type=float, default=0.02)
a = ap.parse_args()
NAMES = ["skin", "black", "white", "gold", "green", "red"]

z = np.load(JOB / "work/final_s4.npz")
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); PER = z["person"]
heads = json.load(open(JOB / "work/heads.json"))["bride"]
eyes = {k: {q: np.array(heads[k][q]) for q in ("iris", "inner", "outer")} for k in ("eye_l", "eye_r")}
C = V[F].mean(1)
crop = np.zeros(len(F), bool)
for e in eyes.values():
    crop |= np.linalg.norm(C - e["iris"], axis=1) < a.R
crop &= PER == 1
cf = np.flatnonzero(crop)
Fg = F[cf]
gv, Fl = np.unique(Fg, return_inverse=True)
Fl = Fl.reshape(-1, 3)
Vl = V[gv]
Ll = L[cf]
nv = len(gv)
labs = np.unique(Ll)
K = int(labs.max()) + 1
print("crop faces", len(cf), "verts", nv, "labels", {NAMES[k]: int((Ll == k).sum()) for k in labs})

# vertices on the crop rim (also used by faces outside the crop): Dirichlet, majority label of ALL incident faces
inside_v = np.zeros(len(V), bool); inside_v[gv] = True
used_out = np.zeros(len(V), bool); used_out[F[~crop].ravel()] = True
rim = used_out[gv]
ar = MC.area(Vl, Fl)
# area-weighted label fraction per vertex (crop faces), rim vertices: all incident faces in the whole mesh
frac = np.zeros((nv, K))
for k in range(3):
    np.add.at(frac, (Fl[:, k], Ll), ar)
frac /= frac.sum(1, keepdims=True)
Afull = MC.area(V, F)
rim_g = gv[rim]
fr_all = np.zeros((len(V), K))
sel = np.isin(F, rim_g).any(1)
for k in range(3):
    np.add.at(fr_all, (F[sel, k], L[sel]), Afull[sel])
rim_lab = fr_all[gv[rim]].argmax(1)
S = 2 * frac - 1
# Jacobi smoothing on the vertex graph, rim fixed
E = np.concatenate([Fl[:, [0, 1]], Fl[:, [1, 2]], Fl[:, [2, 0]]])
A = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(nv, nv)).tocsr()
A = ((A + A.T) > 0).astype(float)
Dinv = 1.0 / np.asarray(A.sum(1)).ravel()
Srim = -np.ones((rim.sum(), K)); Srim[np.arange(rim.sum()), rim_lab] = 1
if a.sigma > 0:
    # isotropic spatial Gaussian (mm), independent of the triangle sizes; area-weighted vertex samples
    from scipy.spatial import cKDTree
    va = np.zeros(nv); np.add.at(va, Fl.ravel(), np.repeat(ar / 3, 3))
    pr = cKDTree(Vl).query_pairs(3 * a.sigma, output_type="ndarray")
    i_, j_ = np.r_[pr[:, 0], pr[:, 1], np.arange(nv)], np.r_[pr[:, 1], pr[:, 0], np.arange(nv)]
    w_ = np.exp(-((Vl[i_] - Vl[j_]) ** 2).sum(1) / (2 * a.sigma ** 2)) * va[j_]
    Wm = sp.coo_matrix((w_, (i_, j_)), shape=(nv, nv)).tocsr()
    S = (Wm @ S) / np.asarray(Wm.sum(1))
    S[rim] = Srim
else:
    for _ in range(a.passes):
        S = 0.5 * S + 0.5 * (A @ S) * Dinv[:, None]
        S[rim] = Srim
S[rim] = Srim
t0 = time.time()
Q, scale = MC.quantise(S)
Qs, moved = MC.snap_scores(Vl, Fl, Q, tmin=a.tmin)
# crop-boundary edges (shared with faces outside the crop) must not get a new vertex: tie both ends where they would
he = np.concatenate([Fl[:, [0, 1]], Fl[:, [1, 2]], Fl[:, [2, 0]]])
ks = np.sort(he, 1)
uk, cnt = np.unique(ks, axis=0, return_counts=True)
bed = uk[cnt == 1]                                   # open edges of the crop = its rim (whole mesh is closed)


def lexwin(Qa, Qb):
    """winner just inside the edge next to a (ties broken by slope toward b, then lowest id)."""
    mx = Qa.max(1, keepdims=True)
    sl = np.where(Qa == mx, (Qb - Qa).astype(float), -np.inf)
    return sl.argmax(1)


rim_fixed = 0
for _ in range(20):
    u, v = bed[:, 0], bed[:, 1]
    bad = lexwin(Qs[u], Qs[v]) != lexwin(Qs[v], Qs[u])
    if not bad.any():
        break
    mxv = np.maximum(Qs[u[bad]], Qs[v[bad]])
    np.maximum.at(Qs, u[bad], mxv)
    np.maximum.at(Qs, v[bad], mxv)
    rim_fixed += int(bad.sum())
print("rim edges tied:", rim_fixed)
t1 = time.time()
if a.robust:
    V2, F2, L2, P2, info = MC.cut_robust(Vl, Fl, Qs, qmin=a.qmin, tmin=a.tmin, dmax=a.dmax)
    # cut_robust re-snaps internally; the rim must still carry no crossing (checked below by the whole-mesh open edges)
else:
    V2, F2, L2, P2, info = MC.cut(Vl, Fl, Qs, qmin=a.qmin, on_low="report", return_info=True)
t2 = time.time()
ver = MC.verify_cut(Vl, Fl, V2, F2, P2, closed=False)
print(f"snap moved {moved} vertex ties ({t1 - t0:.2f}s), cut {t2 - t1:.2f}s", info)
print("verify", ver)

# rim edges must carry no new vertex (splice stays conforming)
newv_on_rim = 0
W2 = Qs.argmax(1)
re = E[rim[E[:, 0]] & rim[E[:, 1]]]
newv_on_rim = int((W2[re[:, 0]] != W2[re[:, 1]]).sum())


def splice():
    """whole mesh with the crop replaced by the cut crop."""
    Vn = np.concatenate([V, V2[nv:]])
    mp = np.concatenate([gv, len(V) + np.arange(len(V2) - nv)])
    Fn = np.concatenate([F[~crop], mp[F2]])
    Ln = np.concatenate([L[~crop], L2])
    return Vn, Fn, Ln


def metrics(Vm, Fm, Lm, centre, corners, R_eval=3.0):
    """raggedness metrics on faces whose centroid is within R_eval of the iris."""
    Cm = Vm[Fm].mean(1)
    m = np.linalg.norm(Cm - centre, axis=1) < R_eval + 0.6
    fi = np.flatnonzero(m)
    Fs = Fm[fi]; Ls = Lm[fi]
    ev = np.linalg.norm(Cm[fi] - centre, axis=1) < R_eval
    he = np.concatenate([Fs[:, [0, 1]], Fs[:, [1, 2]], Fs[:, [2, 0]]])
    hf = np.tile(np.arange(len(Fs)), 3)
    key = np.sort(he, 1)
    o = np.lexsort((key[:, 1], key[:, 0]))
    ks = key[o]
    same = (ks[1:] == ks[:-1]).all(1)
    i1, i2 = o[:-1][same], o[1:][same]
    fa, fb = hf[i1], hf[i2]
    ea = key[i1]
    # components of same-label faces
    sl = Ls[fa] == Ls[fb]
    G = sp.coo_matrix((np.ones(sl.sum()), (fa[sl], fb[sl])), shape=(len(Fs), len(Fs)))
    nc, comp = connected_components(G, directed=False)
    car = np.bincount(comp, weights=MC.area(Vm, Fs), minlength=nc)
    # components touching the outer ring (not in eval) are partial: count only those fully inside eval
    full = np.ones(nc, bool); full[comp[~ev]] = False
    small = int(((car < 0.05) & full).sum())
    small_area = float(car[(car < 0.05) & full].sum())
    # boundary edges (different labels), both faces in eval
    bd = (Ls[fa] != Ls[fb]) & ev[fa] & ev[fb]
    be = ea[bd]
    blen = float(np.linalg.norm(Vm[be[:, 0]] - Vm[be[:, 1]], axis=1).sum())
    # smoothed length: Laplacian-smooth degree-2 boundary vertices along the boundary graph (20 iters)
    bv, bl = np.unique(be, return_inverse=True); bl = bl.reshape(-1, 2)
    deg = np.bincount(bl.ravel(), minlength=len(bv))
    Bm = sp.coo_matrix((np.ones(2 * len(bl)), (np.r_[bl[:, 0], bl[:, 1]], np.r_[bl[:, 1], bl[:, 0]])), shape=(len(bv),) * 2).tocsr()
    P = Vm[bv].copy()
    mov = deg == 2
    for _ in range(20):
        Pn = (Bm @ P) / np.maximum(deg, 1)[:, None]
        P[mov] = 0.5 * P[mov] + 0.5 * Pn[mov]
    slen = float(np.linalg.norm(P[bl[:, 0]] - P[bl[:, 1]], axis=1).sum())
    # triple junction vertices (skin/black/white all incident), clustered within 0.15 mm
    vl = {}
    tri = Fs[ev]; tl = Ls[ev]
    has = np.zeros((Fm.max() + 1, 3), bool) if False else None
    vv = tri.ravel(); ll = np.repeat(tl, 3)
    keep = ll <= 2
    flag = sp.coo_matrix((np.ones(keep.sum()), (vv[keep], ll[keep])), shape=(Fm.max() + 1, 3)).tocsr()
    rows = np.unique(vv)
    sub = (flag[rows] > 0).toarray()
    jv = rows[sub.all(1)]
    njunc = 0; per_corner = {}
    if len(jv):
        from scipy.spatial import cKDTree
        pr = cKDTree(Vm[jv]).query_pairs(0.15, output_type="ndarray")
        G2 = sp.coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])) if len(pr) else ([], ([], [])), shape=(len(jv),) * 2)
        njunc, jc = connected_components(G2, directed=False)
        for nm, cp in corners.items():
            d = np.linalg.norm(Vm[jv] - cp, axis=1)
            per_corner[nm] = int(len(np.unique(jc[d < 0.8])))
    areas = {NAMES[k]: round(float(MC.area(Vm, Fs[ev & (Ls == k)]).sum()), 4) for k in np.unique(Ls[ev])}
    return dict(faces=int(ev.sum()), small_comps=small, small_area_mm2=round(small_area, 4),
                boundary_mm=round(blen, 3), boundary_smoothed_mm=round(slen, 3), ragged_ratio=round(blen / max(slen, 1e-9), 4),
                junction_vertices=int(len(jv)), junction_clusters=int(njunc), clusters_near_corner=per_corner,
                label_area_mm2=areas)


Vn, Fn, Ln = splice()
out = dict(args=vars(a), rim_fixed=rim_fixed, info=info, verify=ver, rim_edges_with_crossing=newv_on_rim, snap_moved=moved)
for nm, e in eyes.items():
    corners = {"inner": e["inner"], "outer": e["outer"]}
    b = metrics(V, F, L, e["iris"], corners)
    c = metrics(Vn, Fn, Ln, e["iris"], corners)
    out[nm] = dict(before=b, after=c)
    print(nm, "BEFORE", b)
    print(nm, "AFTER ", c)
# splice closedness: open-edge length of the whole mesh before vs after
cb = MC.check_mesh(V, F, closed=False); ca = MC.check_mesh(Vn, Fn, closed=False)
out["whole_open_edges"] = dict(before=cb, after=ca)
print("whole mesh open edges before", cb, "after", ca)
json.dump(out, open(HERE / f"trial_metrics{a.tag}.json", "w"), indent=1, default=float)

if a.render:
    sys.path.insert(0, str(JOB))
    import rv
    n = np.array(heads["normal"])
    yaw = float(np.degrees(np.arctan2(-n[0], -n[1]))); elev = float(np.degrees(np.arcsin(n[2])))
    tiles = []
    for tag, (Vm, Fm, Lm) in (("before", (V, F, L)), ("after", (Vn, Fn, Ln))):
        lk = rv.Look(Vm, Fm, Lm)
        for nm, e in eyes.items():
            half = 2.6
            W = int(round(92 * 2 * half))
            for mode in ("lit", "flat"):
                im, _ = lk.shot(e["iris"], half, yaw, elev, W, mode=mode)
                p = HERE / f"{tag}_{nm}_{mode}{a.tag}.png"
                im.save(p)
                tiles.append(rv.label(im.copy(), f"{tag} {nm} {mode}"))
            for cn in ("inner", "outer"):
                hc = 0.8; Wc = int(round(92 * 2 * hc))
                im, _ = lk.shot(e[cn], hc, yaw, elev, Wc, mode="flat")
                im.resize((Wc * 3, Wc * 3), 0).save(HERE / f"{tag}_{nm}_{cn}_flat_x3{a.tag}.png")
        del lk
    # side by side: before row / after row
    w, hh = tiles[0].size
    g = rv.grid(tiles, 4)
    g.save(HERE / f"compare{a.tag}.png")
    print("renders ->", HERE)

if True:   # sliver diagnosis (new slivers = child Q <= qmin from a parent with Q > qmin)
    qc = MC.quality(V2[F2[:, 0]], V2[F2[:, 1]], V2[F2[:, 2]])
    qp = MC.quality(Vl[Fl[P2, 0]], Vl[Fl[P2, 1]], Vl[Fl[P2, 2]])
    nl = np.flatnonzero((qc <= a.qmin) & (qp > a.qmin))
    pp = np.unique(P2[nl])
    print("new-sliver parents", len(pp), "parent Q pcts", np.percentile(qp[nl], [0, 50, 100]).round(3) if len(nl) else "-")
    # per parent: corner winners, number of children, edge t of crossings
    W2 = Qs.argmax(1)
    kinds = {}
    for f in pp[:400]:
        t = Fl[f]
        w = tuple(W2[t])
        nch = int((P2 == f).sum())
        ln = np.linalg.norm(Vl[t[[1, 2, 0]]] - Vl[t], axis=1)
        kinds.setdefault((len(set(w)), nch), []).append(round(float(ln.max() / ln.min()), 1))
    print({k: (len(v), sorted(v)[:8]) for k, v in kinds.items()})
    # the small component after
