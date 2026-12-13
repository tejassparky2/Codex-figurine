"""krishna color_r1 s0 (copy of seated_sweatshirt_mala/color_r1/s0_clean.py, GLB path + face box changed): clean + density + texture + flat base (BRIEF step 1; PROVEN P3).
  1. intake/mesh.npz -> keep the largest body (drops the 4,638-face floating speck left of the shoulder)
  2. Bambu Studio simplify (QuadricEdgeCollapse) at max_error 2e-4: level 0 (1e-3) gave 650,128 faces with a 0.297 mm
     median face edge = COARSER than b0 scaled to 130 mm (0.26 x 130/150 = 0.225 mm; PROVEN P3 'never coarser');
     2e-4 gives 1,095,296 faces, face edge 0.225 mm (4e-4: 884,996, 0.252 mm) -> Hausdorff + edge lengths
  3. per-face texture rgb by exact UV sampling of the ORIGINAL GLB (scripts/f1/uvsample.py, 4 samples per face)
  4. base plane cut (pipeline/solecut.flatten: smallest cut with >= 80 % contact), z from 0, scaled back to 130.00 mm
out: work/base.npz (v, f, rgb, cap), work/s0.json
usage: s0_clean.py [--no-simplify] [--err 2e-4]"""
import sys, json, time
sys.path.insert(0, __file__.rsplit("\\", 1)[0] if "\\" in __file__ else __file__.rsplit("/", 1)[0])
import numpy as np
import job
import meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from f1 import uvsample
from f1.bambu_simplify import simplify, LEVELS
from pipeline import solecut

t0 = time.time(); rep = {}
z = np.load(job.JOBD / "intake/mesh.npz"); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
rep["intake"] = {"faces": len(F), "verts": len(V)}
n = len(V)
M = coo_matrix((np.ones(3 * len(F)), (np.repeat(np.arange(len(F)), 3), F.ravel())), shape=(len(F), n)).tocsr()
nc, comp = connected_components(M.T @ M, directed=False)
fcomp = comp[F[:, 0]]
cnt = np.bincount(fcomp, minlength=nc)
big = int(np.argmax(cnt))
rep["bodies_in"] = sorted([int(c) for c in cnt if c > 0], reverse=True)
F = F[fcomp == big]
used = np.unique(F); remap = -np.ones(n, np.int64); remap[used] = np.arange(len(used))
V0, F0 = V[used], remap[F]
c_drop = z["v"][np.unique(z["f"][fcomp != big])].mean(0) if (fcomp != big).any() else None
rep["dropped_speck"] = {"faces": int((fcomp != big).sum()), "centre": None if c_drop is None else [round(float(x), 2) for x in c_drop]}
print(f"kept body: {len(F0)} faces; dropped {rep['dropped_speck']}", flush=True)

if "--no-simplify" in sys.argv:
    V1, F1 = V0, F0; rep["simplify"] = None
else:
    ERR = float(sys.argv[sys.argv.index("--err") + 1]) if "--err" in sys.argv else 2e-4
    V1, F1, info = simplify(V0, F0, max_error=ERR)
    V1 = V1.astype(np.float64); F1 = F1.astype(np.int64)
    rep["simplify"] = {"max_error": ERR, "faces": len(F1), "info": info}
    print(f"simplify {ERR}: {len(F0)} -> {len(F1)} faces ({time.time() - t0:.0f} s)", flush=True)
    # Hausdorff original -> new (sample the original face centroids + vertices onto the new surface)
    src = {"v": V1, "f": F1}
    rng = np.random.default_rng(0)
    P = np.r_[V0[rng.choice(len(V0), 300000, replace=False)], V0[F0[rng.choice(len(F0), 300000, replace=False)]].mean(1)]
    _, _, d = uvsample.project(src, P, k=8)
    rep["simplify"]["hausdorff_p99_mm"] = round(float(np.percentile(d, 99)), 4)
    rep["simplify"]["hausdorff_max_mm"] = round(float(d.max()), 4)
    print("hausdorff p99 / max", rep["simplify"]["hausdorff_p99_mm"], rep["simplify"]["hausdorff_max_mm"], flush=True)

e = np.linalg.norm(V1[F1[:, [1, 2, 0]]] - V1[F1], axis=2); c = V1[F1].mean(1)
face = (c[:, 2] > 72) & (c[:, 2] < 102) & (c[:, 0] > -25) & (c[:, 0] < 13) & (c[:, 1] < -5); body = c[:, 2] < 45
rep["edge_median_mm"] = {"all": round(float(np.median(e)), 3), "face": round(float(np.median(e[face])), 3),
                         "body": round(float(np.median(e[body])), 3)}
rep["topology_simplified"] = {"open_edges": int(meshops.open_edge_count(F1, len(V1))), "bodies": int(meshops.body_count(F1, len(V1)))}
print("edges", rep["edge_median_mm"], rep["topology_simplified"], flush=True)

# texture: exact UV sampling of the original GLB in the same print frame (intake frame)
src = uvsample.load_glb_uv(str(job.JOBD / "models/krishna_textured.glb"), height=130.0)
lo, hi = src["v"].min(0), src["v"].max(0)
rep["glb_frame_bbox"] = [[round(float(x), 3) for x in lo], [round(float(x), 3) for x in hi]]
print("glb frame bbox", rep["glb_frame_bbox"], "intake bbox", V.min(0).round(3), V.max(0).round(3), flush=True)
rgb, dist = uvsample.sample_faces(src, V1, F1, samples=4)
rep["uv_sample_dist_p99"] = round(float(np.percentile(dist, 99)), 4)
print(f"uv sampled ({time.time() - t0:.0f} s), dist p99 {rep['uv_sample_dist_p99']}", flush=True)
del src

out, srep = solecut.flatten(V1, F1, arrays={"rgb": rgb})
rep["soles"] = {k: srep[k] for k in ("before", "after", "cut_mm", "cap_mm2", "loops", "open_edges", "bodies", "faces") if k in srep}
V2 = out["v"]; F2 = out["f"]
S = 130.0 / float(V2[:, 2].max())
V2 = V2 * S
rep["z0"] = float(srep["cut_mm"]); rep["scale"] = S
rep["size_mm"] = [round(float(x), 2) for x in (V2.max(0) - V2.min(0))]
rep["final"] = {"faces": len(F2), "open_edges": int(meshops.open_edge_count(F2, len(V2))), "bodies": int(meshops.body_count(F2, len(V2)))}
np.savez(job.W / "base.npz", v=V2, f=F2.astype(np.int32), rgb=out["rgb"].astype(np.uint8), cap=out["cap"])
rep["seconds"] = round(time.time() - t0, 1)
json.dump(rep, open(job.W / "s0.json", "w"), indent=1, default=float)
print(json.dumps(rep, indent=1, default=float))
