"""color_v8 p3 (stage 2, row 4): bring a painted part under ~1 M faces WITHOUT touching a designed boundary.
Each same-label region is simplified on its own (pyfqmr = Fast Quadric Mesh Simplification, preserve_border=True:
the region's open border = every colour boundary keeps its vertices, so the cuts stay exactly where they were),
then the regions are welded back by exact vertex position.  Error-bounded: lossless mode, a vertex goes only while the
quadric error stays under THR mm^2 (~ sqrt(THR) mm of deviation), so flat cloth thins and curved detail stays.
Per-face arrays (person, protect, parent...) follow the nearest original face centroid inside the same label.
Checks printed: faces before/after, open + non-manifold edges, area per label before/after (drift), max vertex
deviation to the original surface (sampled).
usage: p3_decimate.py in.npz out.npz [THR]"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np, meshops, pyfqmr
from scipy.spatial import cKDTree

THR = float(sys.argv[3]) if len(sys.argv) > 3 else 1e-4
import os
RATIO = float(os.environ.get("P3_RATIO", "0"))      # target mode: each label region to RATIO x its faces
# per-label target ratios, e.g. P3_RATIOS="2:0.7,4:0.7" (labels not named are copied unchanged)
RATIOS = {int(a): float(b) for a, b in (t.split(":") for t in os.environ.get("P3_RATIOS", "").split(",") if t)}
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
nF = len(F)
faces_keys = [k for k in z if k not in ("v", "f") and getattr(z[k], "shape", ()) and z[k].shape[0] == nF]
_, ar0 = meshops.face_normals_areas(V, F)
Vs, Fs, Ls, off = [], [], [], 0
for lab in np.unique(L):
    sel = np.flatnonzero(L == lab)
    fl = F[sel]; uv, inv = np.unique(fl.ravel(), return_inverse=True)
    v0 = V[uv]; f0 = inv.reshape(-1, 3)
    s = pyfqmr.Simplify(); s.setMesh(v0, f0)
    if RATIOS and lab not in RATIOS:
        v1, f1 = v0, f0
    elif RATIOS:
        s.simplify_mesh(target_count=max(4, int(len(f0) * RATIOS[lab])), aggressiveness=7, preserve_border=True, verbose=False)
    elif RATIO:
        s.simplify_mesh(target_count=max(4, int(len(f0) * RATIO)), aggressiveness=7, preserve_border=True, verbose=False)
    else:
        s.simplify_mesh(target_count=1, lossless=True, threshold_lossless=THR, preserve_border=True, verbose=False)
    if not (RATIOS and lab not in RATIOS):
        v1, f1, _ = s.getMesh()
    Vs.append(np.asarray(v1, np.float64)); Fs.append(np.asarray(f1, np.int64) + off); Ls.append(np.full(len(f1), lab))
    off += len(v1)
    print(f"label {lab}: {len(f0)} -> {len(f1)} faces", flush=True)
V2 = np.vstack(Vs); F2 = np.vstack(Fs); L2 = np.concatenate(Ls)
# weld by exact position (border vertices were not moved)
key = np.ascontiguousarray(V2).view(np.dtype((np.void, V2.dtype.itemsize * 3))).ravel()
_, first, inv = np.unique(key, return_index=True, return_inverse=True)
V2 = V2[first]; F2 = inv.ravel()[F2]
good = (F2[:, 0] != F2[:, 1]) & (F2[:, 1] != F2[:, 2]) & (F2[:, 0] != F2[:, 2])
F2 = F2[good]; L2 = L2[good]
# fins: a face and its reverse on the same 3 vertices (a collapse folded a sliver back on itself): drop both
sf = np.sort(F2, 1); _, inv2, cnt2 = np.unique(sf, axis=0, return_inverse=True, return_counts=True)
fin = cnt2[inv2.ravel()] > 1
n_fin = int(fin.sum()); F2 = F2[~fin]; L2 = L2[~fin]
# topology
e = np.sort(np.concatenate([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), 1)
_, cnt = np.unique(e, axis=0, return_counts=True)
open_e, nonman = int((cnt == 1).sum()), int((cnt > 2).sum())
_, ar2 = meshops.face_normals_areas(V2, F2)
c0 = V[F].mean(1); c2 = V2[F2].mean(1)
out = {"v": V2.astype(np.float32), "f": F2.astype(np.int32)}
for k in faces_keys:
    arr = z[k]
    res = np.empty((len(F2),) + arr.shape[1:], arr.dtype)
    for lab in np.unique(L2):
        a = np.flatnonzero(L == lab); b = np.flatnonzero(L2 == lab)
        _, j = cKDTree(c0[a]).query(c2[b], k=1)
        res[b] = arr[a[j]]
    out[k] = res
out["l"] = L2.astype(z["l"].dtype)
for k in z:
    if k not in out:
        out[k] = z[k]
# deviation: new face centroids + new vertices -> nearest point of a dense sample of the original surface (vertices,
# face centroids, edge midpoints): an upper-bound proxy of the surface distance, sampled
S = np.vstack([V, c0, (V[F[:, 0]] + V[F[:, 1]]) / 2, (V[F[:, 1]] + V[F[:, 2]]) / 2, (V[F[:, 2]] + V[F[:, 0]]) / 2])
rng = np.random.default_rng(0)
Q = np.vstack([V2[rng.choice(len(V2), min(150000, len(V2)), replace=False)], c2[rng.choice(len(c2), min(150000, len(c2)), replace=False)]])
dv, _ = cKDTree(S).query(Q, k=1)
area = {int(l): [round(float(ar0[L == l].sum()), 3), round(float(ar2[L2 == l].sum()), 3)] for l in np.unique(L)}
rep = {"fin_faces_dropped": n_fin, "thr_mm2": THR, "faces": [int(nF), int(len(F2))], "open_edges": open_e, "nonmanifold_edges": nonman,
       "area_per_label_mm2": area, "max_area_drift_pct": round(max(abs(b / a - 1) * 100 for a, b in area.values() if a > 0), 4),
       "to_orig_surface_samples_mm": {"p50": round(float(np.percentile(dv, 50)), 4), "p99": round(float(np.percentile(dv, 99)), 4), "max": round(float(dv.max()), 4)}}
print(json.dumps(rep))
np.savez(sys.argv[2], **out)
json.dump(rep, open(str(sys.argv[2]).replace(".npz", ".p3.json"), "w"), indent=1)
