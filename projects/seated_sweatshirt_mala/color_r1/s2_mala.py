"""color_r1 s2: the mala by SHAPE (PROVEN C6), texture red only as the seed.
r1 try 1 (harmonic membrane relief + graph cut) FAILED: at the back the membrane sags into the neck|collar crease and
the collar rim stands 'proud', so red ran onto the collar and the neck (renders/internal_s2_mala.png, kept).
Now: every bead is a SPHERE fitted to the sculpt.
  1. red texture faces -> vertices + vertex normals; candidate centre = p - R n for R in a scan; the R whose candidates
     cluster tightest is the bead radius estimate
  2. candidates clustered (radius graph, cKDTree) -> one cluster per bead -> least-squares sphere per cluster, then
     refit on every vertex within R + 0.25 mm whose normal points away from the centre
  3. string: capsules between neighbouring beads (centres closer than 1.2 x (Ri + Rj)), radius 0.75 x min R
  4. field s(p) = min(|p - c_k| - R_k, dist(p, seg) - Rc)  (mm, per vertex): red where s < TOL (work/mala.json)
in : work/base.npz, work/labels_s1.npy        out: work/mala.json, renders/internal_mala_fit.png"""
import sys, json, time
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job
import meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

TOL = 0.10
t0 = time.time(); rep = {}
z = job.load("base.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); nv = len(V)
L = np.load(job.W / "labels_s1.npy").astype(np.int64)
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
vn = np.zeros((nv, 3))
for j in range(3):
    np.add.at(vn, F[:, j], fn)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
red = L == job.RED
# core red vertices: all faces around them red (avoid the texture edge)
vred = np.zeros(nv, np.int64); vall = np.zeros(nv, np.int64)
np.add.at(vall, F.ravel(), 1); np.add.at(vred, F[red].ravel(), 1)
core = np.flatnonzero((vall > 0) & (vred == vall))
P, N = V[core], vn[core]
best = None
for R in np.arange(1.0, 2.31, 0.05):
    C = P - R * N
    cnt = cKDTree(C).query_ball_point(C[::7], 0.12, return_length=True, workers=-1)
    sc = float(np.mean(cnt))
    if best is None or sc > best[0]:
        best = (sc, R)
R0 = best[1]; rep["R_scan"] = round(float(R0), 3)
C = P - R0 * N
tr = cKDTree(C)
dens = tr.query_ball_point(C, 0.15, return_length=True, workers=-1)
keep = dens >= np.percentile(dens, 40)
Ck = C[keep]; idxk = np.flatnonzero(keep)
pairs = cKDTree(Ck).query_pairs(0.12, output_type="ndarray")
nc, comp = connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(Ck), len(Ck))), directed=False)
sizes = np.bincount(comp, minlength=nc)


def fit_sphere(X):
    A = np.c_[2 * X, np.ones(len(X))]; b = (X ** 2).sum(1)
    s = np.linalg.lstsq(A, b, rcond=None)[0]
    c = s[:3]; r = np.sqrt(max(s[3] + c @ c, 1e-9))
    return c, r


trV = cKDTree(V)
beads = []
for k in np.flatnonzero(sizes >= 25):
    X = P[idxk[comp == k]]
    c, r = fit_sphere(X)
    for _ in range(3):
        ii = np.array(trV.query_ball_point(c, r + 0.25), int)
        if len(ii) < 20:
            break
        d = V[ii] - c; dist = np.linalg.norm(d, axis=1)
        ok = (np.abs(dist - r) < 0.25) & ((d / np.maximum(dist[:, None], 1e-9) * vn[ii]).sum(1) > 0.8)
        if ok.sum() < 20:
            break
        c, r = fit_sphere(V[ii[ok]])
    ii = np.array(trV.query_ball_point(c, r + 0.25), int)
    d = np.linalg.norm(V[ii] - c, axis=1); on = np.abs(d - r) < 0.25
    res = float(np.sqrt(np.mean((d[on] - r) ** 2))) if on.any() else 9.0
    if 0.8 < r < 2.6 and res < 0.12:
        beads.append({"c": c.tolist(), "r": float(r), "rms": res, "n": int(on.sum())})
# merge duplicates (two clusters on one bead)
beads.sort(key=lambda b: -b["n"])
out = []
for b in beads:
    if all(np.linalg.norm(np.array(b["c"]) - np.array(o["c"])) > 0.6 * min(b["r"], o["r"]) for o in out):
        out.append(b)
beads = out
Cc = np.array([b["c"] for b in beads]); Rr = np.array([b["r"] for b in beads])
rep["beads"] = len(beads); rep["r_median_min_max"] = [round(float(np.median(Rr)), 3), round(float(Rr.min()), 3), round(float(Rr.max()), 3)]
rep["rms_median_max"] = [round(float(np.median([b["rms"] for b in beads])), 4), round(float(max(b["rms"] for b in beads)), 4)]
# neighbours -> string capsules
segs = []
for i, j in cKDTree(Cc).query_pairs(1.2 * 2 * Rr.max()):
    if np.linalg.norm(Cc[i] - Cc[j]) < 1.2 * (Rr[i] + Rr[j]):
        segs.append((int(i), int(j)))
rep["segments"] = len(segs)
deg = np.bincount(np.array(segs).ravel(), minlength=len(beads)) if segs else np.zeros(len(beads), int)
rep["bead_degree_hist"] = np.bincount(deg).tolist()
json.dump({"tol": TOL, "string_k": 0.75, "beads": beads, "segs": segs, "report": rep}, open(job.W / "mala.json", "w"), indent=1)
print(json.dumps(rep, indent=1), f"{time.time() - t0:.0f} s")

# ---------------- labels: 2-label graph cut near the beads (sphere distance unary, cheap concave foot crease) -------
# a hard tolerance on the sphere distance left bead faces white (bead rms 0.10 mm about its sphere), so the field only
# votes; the cut settles in the concave foot crease (C1/C5 'min-cut on the creases').
import maxflow


def mala_field(P, beads, segs, k=0.75, with_axis=False):
    """signed distance-like field to the bead spheres + string capsules; optionally the nearest axis point."""
    Cc = np.array([b["c"] for b in beads]); Rr = np.array([b["r"] for b in beads])
    d, j = cKDTree(Cc).query(P, k=min(4, len(Cc)), workers=-1)
    m = np.argmin(d - Rr[j], 1); r_ = np.arange(len(P))
    s = (d - Rr[j])[r_, m]; ax = Cc[j[r_, m]]
    rc = k * Rr.min()
    for i, jj in segs:
        a, b = Cc[i], Cc[jj]; ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
        q = a + t[:, None] * ab
        s2 = np.linalg.norm(P - q, axis=1) - rc
        better = s2 < s
        s = np.where(better, s2, s); ax = np.where(better[:, None], q, ax)
    return (s, ax) if with_axis else s


nrm, area = meshops.face_normals_areas(V, F); c = V[F].mean(1); n = len(F)
sv = mala_field(V, beads, segs)
np.save(job.W / "mala_s_base.npy", sv.astype(np.float32))
sf, axf = mala_field(c, beads, segs, with_axis=True)
rad = c - axf; rad /= np.maximum(np.linalg.norm(rad, axis=1, keepdims=True), 1e-12)
dotn = np.einsum("ij,ij->i", rad, nrm)
# q: distance off the sphere + a normal-turn penalty (the foot fillet turns its normal away from the radial direction;
# r1 try 2 with s alone put a 0.3 mm red skirt on the fillet round every bead: 280 mm2 white -> red)
qf = sf + 0.4 * (1 - dotn)
zf = sf < 0.9
other = L.copy(); nr = L != job.RED
_, j = cKDTree(c[nr]).query(c[~nr], workers=-1); other[~nr] = L[nr][j]
zi = np.flatnonzero(zf); lz = -np.ones(n, np.int64); lz[zi] = np.arange(len(zi))
fa, fb, ev = meshops.face_adjacency(F, nv)
k = zf[fa] & zf[fb]
fa2, fb2, ev2 = lz[fa[k]], lz[fb[k]], ev[k]
EL = np.linalg.norm(V[ev2[:, 0]] - V[ev2[:, 1]], axis=1)
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[zi[fa2]], nrm[zi[fb2]]), -1, 1)))
convex = np.einsum("ij,ij->i", c[zi[fb2]] - c[zi[fa2]], nrm[zi[fa2]]) < 0
LAM = 0.6
w = LAM * EL * np.where(convex, 1.0, np.exp(-(ang / 20.0) ** 2))
s_ = qf[zi]; Az = area[zi]
Q_RED, Q_OTH = 0.10, 0.22
cost_red = Az * np.clip((s_ - Q_RED) / 0.15, 0, 1)
cost_oth = Az * np.clip((Q_OTH - s_) / 0.15, 0, 1)
g = maxflow.Graph[float](len(zi), len(fa2)); g.add_nodes(len(zi))
g.add_edges(fa2, fb2, w, w)
g.add_grid_tedges(np.arange(len(zi)), cost_oth, cost_red)
g.maxflow()
isred = ~g.get_grid_segments(np.arange(len(zi)))
L2 = other.copy(); L2[zi[isred]] = job.RED
# far-from-bead texture red (none expected) -> other
far_red = (L == job.RED) & ~zf
rep["texture_red_far_from_beads_mm2"] = round(float(area[far_red].sum()), 3)
for lab_is, minA, tag in ((True, 0.5, "red_islands_dropped"), (False, 0.5, "holes_filled")):
    msk = (L2 == job.RED) if lab_is else (L2 != job.RED)
    same = msk[fa] & msk[fb]
    ncc, comp2 = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
    ca = np.bincount(comp2, weights=area * msk, minlength=ncc)
    small = msk & (ca[comp2] < minA)
    if lab_is:
        L2[small] = other[small]
    else:
        small &= zf; L2[small] = job.RED
    rep[tag] = {"faces": int(small.sum()), "mm2": round(float(area[small].sum()), 3)}
np.save(job.W / "labels_s2.npy", L2.astype(np.int8))
chg = L2 != L
rep["red_mm2_s1_s2"] = [round(float(area[L == job.RED].sum()), 1), round(float(area[L2 == job.RED].sum()), 1)]
rep["changed"] = {f"{job.NAMES[x]}->{job.NAMES[y]}": round(float(area[chg & (L == x) & (L2 == y)].sum()), 2)
                  for x in range(4) for y in range(4) if x != y and (chg & (L == x) & (L2 == y)).any()}
rep["red_s_p50_p99"] = [round(float(x), 3) for x in np.percentile(sf[L2 == job.RED], [50, 99])]
rep["red_q_p50_p99"] = [round(float(x), 3) for x in np.percentile(qf[L2 == job.RED], [50, 99])]
np.save(job.W / "mala_q_face_base.npy", qf.astype(np.float32))
d0 = json.load(open(job.W / "mala.json")); d0["report"] = rep; json.dump(d0, open(job.W / "mala.json", "w"), indent=1)
print(json.dumps({k: rep[k] for k in rep if k not in ("R_scan",)}, indent=1), f"{time.time() - t0:.0f} s")
