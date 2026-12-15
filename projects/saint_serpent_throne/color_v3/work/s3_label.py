"""s3: per-part finish labels (owner palette) = alpha-expansion graph cut on the Lab distance of the Tripo texture to the
prototypes (s1_seed) + per-part allowed colours; pairwise cost cheap on concave creases (seated_sweatshirt_mala
color_r1/s1_label.py, registry A), then specks < 0.3 mm2 merged into the longest-border neighbour.
  serpent: black / orange / white;   pot: gold;   base: brown;
  saint: skin / orange / red / white, brown only below the plinth top (z < 25), black only in the eye box (pupils).
Cap (glue) faces take the label of the nearest outer face. out: work/lab_<part>.npz (v, f, l, cap, fid)"""
import sys, time, json
import numpy as np, maxflow
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from skimage.color import rgb2lab
sys.path[:0] = ["../../../../scripts"]
import meshops, pal
t0 = time.time()
LAB = np.load("face_lab.npy")
H = lambda h: rgb2lab(np.array([[int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)]], float)[None] / 255.0)[0, 0]
PROTO = {pal.SKIN: ["#9F4323", "#8A3A1E", "#B04A26", "#7A3018"], pal.ORANGE: ["#F58D02", "#ED8104", "#DC6D0A", "#DF9A1C", "#F4BA60", "#C86A08"],
         pal.RED: ["#AB160F", "#8E120C", "#C0201A"], pal.WHITE: ["#F9FAF8", "#E1D2BD", "#C8C0B8"],
         pal.BLACK: ["#100F0E", "#302215", "#1E1A18"], pal.GOLD: ["#E0B040"], pal.BROWN: ["#5F2A17", "#4A2010", "#6E341E"]}
EYEBOX = dict(x=(-14, 14), y=(-40, -4), z=(112, 124))
def run(part, allowed_fn, lam=5.0):
    z = np.load(f"part_{part}.npz"); V, F, fid, cap = z["v"], z["f"].astype(np.int64), z["fid"], z["cap"]
    n = len(F); c = V[F].mean(1); nrm, area = meshops.face_normals_areas(V, F)
    feat = np.zeros((n, 3), np.float32)
    ok = fid >= 0; feat[ok] = LAB[fid[ok]]
    if (~ok).any():
        j = cKDTree(c[ok]).query(c[~ok], workers=-1)[1]; feat[~ok] = feat[ok][j]
    K = 7; U = np.zeros((n, K), np.float32); f = feat.copy(); f[:, 0] *= 0.6
    for k, hs in PROTO.items():
        P = np.array([H(h) for h in hs]); P[:, 0] *= 0.6
        U[:, k] = np.min(np.linalg.norm(f[:, None] - P[None], axis=2), 1)
    allowed = allowed_fn(c)
    U = U * area[:, None]; U[cap] = 0.0          # glue faces: no texture evidence, follow the neighbours
    lab_ = np.where(allowed, U, np.inf).argmin(1)
    if allowed.sum(1).max() > 1:
        fa, fb, ev = meshops.face_adjacency(F, len(V))
        EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
        ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
        convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
        wgt = lam * EL * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 25.0) ** 2))
        Ub = np.where(allowed, U, 1e9)
        for it in range(3):
            changed = 0
            for a in range(K):
                if not allowed[:, a].any(): continue
                li, lj = lab_[fa], lab_[fb]
                A = wgt * (li != lj); Bc = wgt * (li != a); Cc = wgt * (lj != a)
                lin = Ub[:, a] - Ub[np.arange(n), lab_]
                np.add.at(lin, fa, Cc - A); np.add.at(lin, fb, -Cc)
                g = maxflow.Graph[float](n, len(fa)); g.add_nodes(n)
                g.add_edges(fa, fb, np.maximum(Bc + Cc - A, 0), np.zeros(len(fa)))
                g.add_grid_tedges(np.arange(n), np.maximum(lin, 0), np.maximum(-lin, 0)); g.maxflow()
                new = np.where(g.get_grid_segments(np.arange(n)), a, lab_)
                new = np.where(allowed[np.arange(n), new], new, lab_)
                changed += int((new != lab_).sum()); lab_ = new
            print(part, "pass", it + 1, "changed", changed, f"{time.time()-t0:.0f}s", flush=True)
            if changed < 50: break
        for _ in range(6):
            same = lab_[fa] == lab_[fb]
            nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
            small = np.bincount(comp, weights=area, minlength=nc)[comp] < 0.3
            d = ~same; a_, b_ = fa[d], fb[d]
            rows = np.r_[comp[a_], comp[b_]]; nb = np.r_[lab_[b_], lab_[a_]]; ln = np.r_[EL[d], EL[d]]; k = small[np.r_[a_, b_]]
            M = coo_matrix((ln[k], (rows[k], nb[k])), shape=(nc, K)).toarray()
            new = np.where(small & (M[comp].sum(1) > 0), M.argmax(1)[comp], lab_)
            new = np.where(allowed[np.arange(n), new], new, lab_)
            step = int((new != lab_).sum()); lab_ = new
            if not step: break
    np.savez(f"lab_{part}.npz", v=V, f=F.astype(np.int32), l=lab_.astype(np.int8), cap=cap, fid=fid)
    out = {pal.NAMES[k]: round(float(area[(lab_ == k) & ~cap].sum()), 1) for k in range(K) if ((lab_ == k) & ~cap).any()}
    print(part, out, flush=True); return out

def only(*ks):
    def f(c):
        a = np.zeros((len(c), 7), bool); a[:, list(ks)] = True; return a
    return f
def saint_allowed(c):
    a = np.zeros((len(c), 7), bool); a[:, [pal.SKIN, pal.ORANGE, pal.RED, pal.WHITE]] = True
    a[c[:, 2] < 28.0, pal.BROWN] = True; a[c[:, 2] < 28.0, pal.SKIN] = False; a[c[:, 2] < 28.0, pal.WHITE] = False   # v3: seat block top ~27
    eb = (c[:, 0] > EYEBOX["x"][0]) & (c[:, 0] < EYEBOX["x"][1]) & (c[:, 1] > EYEBOX["y"][0]) & (c[:, 1] < EYEBOX["y"][1]) & (c[:, 2] > EYEBOX["z"][0]) & (c[:, 2] < EYEBOX["z"][1])
    a[eb, pal.BLACK] = True
    a[c[:, 2] > 106, pal.RED] = False
    return a
rep = {}
parts = sys.argv[1:] or ["serpent", "pot", "base", "saint"]
for p in parts:
    rep[p] = run(p, {"serpent": only(pal.BLACK, pal.ORANGE, pal.WHITE), "pot": only(pal.GOLD), "base": only(pal.BROWN), "saint": saint_allowed}[p])
json.dump(rep, open("s3.json", "w"), indent=1)
