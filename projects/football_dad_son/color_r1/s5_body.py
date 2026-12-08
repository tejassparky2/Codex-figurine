"""color_r1 s5: body objects by SHAPE with CONFORMING cuts (coordinator mid-round review 2026-12-08, PROVEN C1/C6/C7).
  A. WATCHES (both ORANGE: owner, boy red -> orange; dad black -> orange option B): height above the fitted forearm.
     Axis = PCA of the forearm around the watch; skin surface r(t, theta) = linear in t + Fourier order 3 in theta,
     fitted on skin faces 1.5..9 mm along the axis outside the watch band; h = r - r_fit.  The watch edge = the iso-line
     h = H_EDGE cut into the mesh (face_trace.cut_split), i.e. on the wall of the sculpted strap / case.  Watch =
     the connected piece with h > H_EDGE (and < 4 mm) that holds the watch centre, inside the watch sphere.
  B. DAD'S BOOTS: uppers clean WHITE (texture orange swoosh flecks and skin flecks -> white; the sculpt carries no clear
     swoosh, so none is painted).  Sole = ORANGE below a designed plane parallel to the sole bottom (front boot: the
     floor; back boot: plane fitted to its sole bottom) at the sole/upper crease offset measured on the sculpt (the
     offset with the most concave faces in 1.5..7 mm), cut conformingly.
  (BALL: texture patches + 3D smoothing + crease cut, see s6_cleanup_cfg.py: the seam-cell trace failed, 1 cell.)
usage: s5_body.py in.npz out.npz"""
import sys, json, time
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "scripts")
import numpy as np, job, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from face_trace import cut_split
t0 = time.time()
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
P = z["person"].astype(np.int8); prot = z["protect"].astype(bool); par = z["parent"].astype(np.int64)
H_EDGE = 0.22
info = {}


def geom(V, F):
    c = V[F].mean(1); nrm, A = meshops.face_normals_areas(V, F); fa, fb, _ = meshops.face_adjacency(F, len(V))
    return c, A, fa, fb


def comps(mask, fa, fb, n):
    s = mask[fa] & mask[fb]
    return connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(n, n)), directed=False)[1]


def watch(name, wc, person, rad, lam=4.0):
    """method 2 (the radial-height fit failed twice: residual 1.4-1.7 mm, the boy's watch vanished, the dad's spread
    onto the forearm): local binary graph cut, texture watch (orange) vs the rest, pairwise cost cheap on concave
    creases, so the watch edge settles in the sculpted crease at the base of the case and strap."""
    global V, F, L, P, prot, par
    import maxflow
    c, A, fa, fb = geom(V, F)
    nrm, _ = meshops.face_normals_areas(V, F)
    reg = (np.linalg.norm(c - wc, axis=1) < rad) & (P == person)
    _, _, ev = meshops.face_adjacency(F, len(V))
    EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
    convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
    w = lam * EL * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 25.0) ** 2))
    idx = np.flatnonzero(reg); pos = -np.ones(len(F), int); pos[idx] = np.arange(len(idx))
    isw = L[idx] == job.ORANGE
    cw = np.where(isw, 0.0, A[idx]); cn = np.where(isw, A[idx], 0.0)      # cost of being watch / not watch
    g = maxflow.Graph[float](len(idx), len(fa)); g.add_nodes(len(idx))
    inner = reg[fa] & reg[fb]
    g.add_edges(pos[fa[inner]], pos[fb[inner]], w[inner], w[inner])
    # border of the region: an edge to an outside face adds its weight to the label that differs from outside
    for x_, y_ in ((fa, fb), (fb, fa)):
        bd = reg[x_] & ~reg[y_]
        out_w = L[y_[bd]] == job.ORANGE
        np.add.at(cn, pos[x_[bd]], np.where(out_w, w[bd], 0.0))
        np.add.at(cw, pos[x_[bd]], np.where(out_w, 0.0, w[bd]))
    g.add_grid_tedges(np.arange(len(idx)), cn, cw); g.maxflow()
    seg = ~g.get_grid_segments(np.arange(len(idx)))      # sink side pays the source caps (cn) = not watch
    keep = np.zeros(len(F), bool); keep[idx[seg]] = True
    was = (L == job.ORANGE) & reg
    L[was & ~keep] = job.SKIN
    L[keep] = job.ORANGE; prot[keep] = True
    info[f"watch_{name}"] = {"method": "crease graph cut", "lam": lam, "mm2": round(float(A[keep].sum()), 1),
                             "texture_orange_mm2": round(float(A[was].sum()), 1),
                             "changed_mm2": round(float(A[was ^ keep].sum()), 1)}


watch("dad", np.array([-39.5, -43.0, 77.0]), 0, 11.0)
watch("boy", np.array([1.0, -14.0, 68.0]), 1, 9.0)


def boot(name, selfn, n_hat, p0):
    global V, F, L, P, prot, par
    c, A, fa, fb = geom(V, F)
    sel = selfn(c)
    d = (p0 - c) @ n_hat
    # concavity per face from the dihedral angles inside the selection
    nrm, _ = meshops.face_normals_areas(V, F)
    convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
    ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
    cc = np.zeros(len(F)); w = np.where(~convex, ang, 0.0); np.add.at(cc, fa, w); np.add.at(cc, fb, w)
    offs = np.arange(1.5, 7.01, 0.25)
    score = [float((A * cc)[sel & (np.abs(d - o) < 0.3)].sum()) for o in offs]
    ts = float(offs[int(np.argmax(score))])
    vd = (p0 - V) @ n_hat
    vsel = np.zeros(len(V), bool); vsel[F[sel].ravel()] = True
    sv = np.full(len(V), np.nan); sv[vsel] = vd[vsel] - ts
    V, F, (L, par, prot, P), ncut = cut_split(V, F, sv, [L, par, prot, P])
    c, A, fa, fb = geom(V, F)
    sel = selfn(c); d = (p0 - c) @ n_hat
    sole = sel & (d < ts); up = sel & ~sole
    L[up & np.isin(L, [job.ORANGE, job.SKIN])] = job.WHITE
    L[sole] = job.ORANGE
    info[f"boot_{name}"] = {"sole_thickness_mm": ts, "cut_faces": int(ncut), "sole_mm2": round(float(A[sole].sum()), 1),
                            "upper_white_mm2": round(float(A[up].sum()), 1), "crease_score": [round(s_, 1) for s_ in score]}


okL = lambda: np.isin(L, [job.WHITE, job.ORANGE, job.SKIN])  # noqa
front = lambda c: (P == 0) & (c[:, 0] < -46) & (c[:, 1] < -15) & (c[:, 2] < 26) & okL()  # noqa
c0, _, _, _ = geom(V, F)
boot("front", front, np.array([0, 0, -1.0]), np.array([0, 0, float(c0[front(c0), 2].min())]))
back = lambda c: (P == 0) & (c[:, 1] > 30) & (c[:, 2] < 52) & (c[:, 0] < -28) & okL()  # noqa
c0, _, _, _ = geom(V, F)
bs = back(c0); so = bs & (L == job.ORANGE)
Qs = c0[so]; mu = Qs.mean(0); _, _, vt = np.linalg.svd(Qs - mu, full_matrices=False); nh = vt[2]
if nh @ (mu - c0[bs].mean(0)) < 0:
    nh = -nh
pz = mu + nh * np.percentile((Qs - mu) @ nh, 97)
boot("back", back, nh, pz)
z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), protect=prot, person=P,
         parent=par.astype(np.int32))
np.savez(sys.argv[2], **z)
info["faces"] = int(len(F)); info["seconds"] = round(time.time() - t0, 1)
print(json.dumps(info, indent=1))
json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"), indent=1)
