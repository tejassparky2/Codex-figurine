"""Family 70th, experiment E3: colour locked to RAISED OBJECTS in 3D (Gemini's "height above a fitted surface", the 3-D
version of the front-view top-hat that worked for frames and brows).

1. On the base (printable) mesh, every vertex's height above the local base surface: the 15th percentile of the offsets
   (along the vertex normal) of the surface samples within R mm.  A brow, a hair lock, a moustache, a frame or a hinge
   block stands proud; forehead, cheeks and skull read ~0.
2. Raised faces (height > H_MIN) grouped into objects (connected, same person).
3. On the finished model, inside each object, every colour piece smaller than MAX_ABSORB mm2 takes the colour of its
   neighbours IN THE SAME OBJECT (edge-length vote; the base surface never votes).  A skin tip on a curl lock turns
   silver, a skin wedge on a hinge turns frame black, the skin wall under a brow turns black - real features (> 4 mm2)
   are never erased.  Locked: the eye drawing, teeth and smile lines, grandpa's buttons; frame colour is never removed.
usage: python relief_objects.py in.npz out.npz [--viz viz.npz]
"""
import sys
import time
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import meshops  # noqa: E402
import eyes_pixar as EP  # noqa: E402
import mouth_geo as MG  # noqa: E402
from face_geo import WIN, NAMES  # noqa: E402
from thin_lock import BOX  # noqa: E402

R = 2.5
K = 64
H_MIN = 0.30
MAX_ABSORB = 4.0


def heights():
    cache = H / "views" / "relief_height.npy"
    if cache.exists():
        return np.load(cache)
    zp = np.load(H / "printable.npz"); Vb = zp["v"].astype(float); Fb = zp["f"].astype(np.int64)
    fn, fa_ = meshops.face_normals_areas(Vb, Fb)
    vn = np.zeros_like(Vb)
    for k in range(3):
        np.add.at(vn, Fb[:, k], fn * fa_[:, None])
    vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
    # smooth the normals over ~1 mm so sculpt noise does not tilt them
    tree_all = cKDTree(Vb)
    rng = np.random.default_rng(0)
    samp = rng.choice(len(Vb), size=min(len(Vb), 400000), replace=False)
    ts = cKDTree(Vb[samp])
    _, nn1 = ts.query(Vb, k=16, distance_upper_bound=1.0, workers=-1)
    ok1 = nn1 < len(samp)
    sn = np.where(ok1[..., None], vn[samp][np.minimum(nn1, len(samp) - 1)], 0).sum(1)
    sn /= np.linalg.norm(sn, axis=1, keepdims=True) + 1e-12
    h = np.zeros(len(Vb), np.float32)
    B = 200000
    for s in range(0, len(Vb), B):
        e = min(s + B, len(Vb))
        d, nn = ts.query(Vb[s:e], k=K, distance_upper_bound=R, workers=-1)
        ok = nn < len(samp)
        P = Vb[samp][np.minimum(nn, len(samp) - 1)]
        off = ((P - Vb[s:e, None, :]) * sn[s:e, None, :]).sum(2)
        off = np.where(ok, off, np.nan)
        h[s:e] = -np.nanpercentile(off, 15, axis=1)
    h = np.nan_to_num(h)
    np.save(cache, h)
    return h


def main():
    args = sys.argv[1:]
    viz = None
    if "--viz" in args:
        i = args.index("--viz"); viz = args[i + 1]; args = args[:i] + args[i + 2:]
    src, dst = args[0], args[1]
    t0 = time.time()
    hv = heights()
    zp = np.load(H / "printable.npz"); Fb = zp["f"].astype(np.int64)
    hf = hv[Fb].mean(1)
    z = np.load(src)
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    L = np.asarray(z["l"]).astype(int); par = np.asarray(z["parent"])
    person = np.load(H / "person.npy").astype(int)[par]
    nrm, area = meshops.face_normals_areas(V, F)
    c = V[F].mean(1)
    raised = hf[par] > H_MIN
    inwin = np.zeros(len(F), bool)
    for p, (x0, x1, z0, z1) in WIN.items():
        inwin |= (person == p) & (c[:, 0] > x0 - 2) & (c[:, 0] < x1 + 2) & (c[:, 2] > z0 - 2) & (c[:, 2] < z1 + 2)
    raised &= inwin
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    elen = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    ob = raised[fa] & raised[fb] & (person[fa] == person[fb])
    n_o, obj = connected_components(coo_matrix((np.ones(ob.sum()), (fa[ob], fb[ob])), shape=(len(F), len(F))),
                                    directed=False)
    obj = np.where(raised, obj, -1)
    if viz:
        np.savez(viz, v=V, f=F.astype(np.int32), l=np.where(raised, 1 + (obj * 7919 % 9), 0).astype(np.uint8),
                 parent=par)
    lock = np.zeros(len(F), bool)
    for _nm, (ex, ez), (hx, hz), _ in EP.EYES:
        lock |= (np.abs(c[:, 0] - ex) < hx + 0.3) & (np.abs(c[:, 2] - ez) < hz + 0.3)
    for p, (x0, x1, z0, z1) in MG.MOUTHBOX.items():
        lock |= (person == p) & np.isin(L, [1, 2]) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    lock |= (person == 0) & (L == 1) & (c[:, 2] < 92) & (c[:, 2] > 60)
    keepfc = np.zeros(len(F), bool)
    for p, (x0, x1, y0, y1, z0, z1, fc) in BOX.items():
        keepfc |= (person == p) & (L == fc) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    total = 0.0
    for it in range(3):
        same = ob & (L[fa] == L[fb])
        n, cc = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))),
                                     directed=False)
        ca = np.bincount(cc, weights=area, minlength=n)
        clk = np.bincount(cc, weights=(lock | keepfc).astype(float), minlength=n) > 0
        small = raised & (ca[cc] < MAX_ABSORB) & ~clk[cc]
        d = ob & (L[fa] != L[fb])
        a_, b_, w_ = np.r_[cc[fa[d]], cc[fb[d]]], np.r_[L[fb[d]], L[fa[d]]], np.r_[elen[d], elen[d]]
        sm = np.zeros(n, bool); sm[cc[small]] = True
        kk = sm[a_]
        votes = coo_matrix((w_[kk], (a_[kk], b_[kk])), shape=(n, 10)).toarray()
        has = votes.sum(1) > 0
        newl = votes.argmax(1)
        ch = small & has[cc] & (newl[cc] != L)
        if not ch.any():
            break
        L[ch] = newl[cc[ch]]
        total += area[ch].sum()
        print(f"  pass {it + 1}: {int(ch.sum()):,} faces ({area[ch].sum():.1f} mm2) take their object's colour | " +
              ", ".join(f"{NAMES[p]} {area[ch & (person == p)].sum():.1f}" for p in range(6)), flush=True)
    print(f"relief objects: {n_o:,} components, raised {area[raised].sum():.0f} mm2; recoloured {total:.1f} mm2 "
          f"({time.time() - t0:.0f}s)")
    np.savez(dst, v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par)


if __name__ == "__main__":
    main()
