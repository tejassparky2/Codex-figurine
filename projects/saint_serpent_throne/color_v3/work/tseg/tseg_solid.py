"""tseg 3: watertight parts from the Tripo segmentation, sitting on the seat and leaning on the snake back.
U = the original closed mesh (raw.npz, 1,991,112 faces, 0 open edges) in the r5 frame.  Every raw face gets its Tripo part
(seg face with the same centre) and its r9b colour (tseg_label.py).  Inside the model each point belongs to the part whose
Tripo surface is nearest (voxel G mm, nearest face centre), so R_saint / R_pot are the Voronoi cells of the parts' own
surfaces (marching cubes, closed).  saint = U & R_saint, pot = U & R_pot, cobra = (U - R_saint - R_pot) & {z >= 0}.
Outer faces keep their original triangles and colours; the new faces are glue faces (cap), shared exactly by both sides.
out: tseg_saint.npz, tseg_cobra.npz, tseg_pot.npz (v, f, l, cap, newcap) + tseg_solid.json"""
import sys, json, time
import numpy as np, manifold3d as m3
from scipy.spatial import cKDTree
from scipy import ndimage
from skimage.measure import marching_cubes
sys.path[:0] = ["..", "../../../../../scripts"]; import meshops, pal
t0 = time.time(); G = float(sys.argv[1]) if len(sys.argv) > 1 else 0.35
R = np.load("../raw.npz"); V = (R["v"] - [0, 0, 0.35]) * 1.002339; F = R["f"].astype(np.int64); C = V[F].mean(1)
S = np.load("seg_raw.npz"); SC = S["v"][S["f"].astype(np.int64)].mean(1)
d, j = cKDTree(SC).query(C, workers=-1); part = S["part"][j].astype(np.int64)
rep = {"G": G, "raw_to_seg_centre_max_mm": round(float(d.max()), 4)}
# colours per raw face: the seg faces' carried labels (tseg_label.py order = seg face order within each part)
lab = np.full(len(SC), -1, np.int64)
for k, nm in ((0, "pot"), (1, "saint"), (2, "cobra")):
    z = np.load(f"tseg_{nm}_open.npz"); lab[S["part"] == k] = z["l"]
L = lab[j]
# Voronoi cells of the part surfaces on a voxel grid
lo = V.min(0) - 2; hi = V.max(0) + 2; n = np.ceil((hi - lo) / G).astype(int) + 1
gx = [lo[i] + G * np.arange(n[i]) for i in range(3)]
tree = cKDTree(C); lbl = np.empty(n, np.int8)
for i in range(n[0]):
    P = np.stack(np.meshgrid([gx[0][i]], gx[1], gx[2], indexing="ij"), -1).reshape(-1, 3)
    lbl[i] = part[tree.query(P, workers=-1)[1]].reshape(n[1], n[2])
rep["grid"] = n.tolist(); rep["sec_voronoi"] = round(time.time() - t0, 1)
def cell(k):
    m = np.pad(lbl == k, 1).astype(np.float32); m = ndimage.gaussian_filter(m, 0.6)
    vv, ff, _, _ = marching_cubes(m, 0.5); vv = (vv - 1) * G + lo; ff = ff[:, [0, 2, 1]]
    M = m3.Manifold(m3.Mesh(vert_properties=np.array(vv, np.float32, order="C"), tri_verts=np.array(ff, np.uint32, order="C")))
    if M.volume() < 0: M = m3.Manifold(m3.Mesh(vert_properties=np.array(vv, np.float32, order="C"), tri_verts=np.array(ff[:, [0, 2, 1]], np.uint32, order="C")))
    return M
Rs = cell(1); Rp = cell(0)
U = m3.Manifold(m3.Mesh(vert_properties=np.array(V, np.float32, order="C"), tri_verts=np.array(F, np.uint32, order="C"), face_id=np.arange(len(F), dtype=np.uint32)))
UID = int(np.asarray(U.to_mesh().run_original_id)[0])
half = m3.Manifold.cube([200, 200, 200]).translate([-100, -100, 0])
Ms = U ^ Rs; Mp = U ^ Rp; Mc = (U - Rs - Rp) ^ half
rep["sec_bool"] = round(time.time() - t0, 1)
def out(M, name, keepcol):
    o = M.to_mesh(); v = np.asarray(o.vert_properties)[:, :3].astype(float); f = np.asarray(o.tri_verts).astype(np.int64)
    fid = np.asarray(o.face_id).astype(np.int64); ri = np.asarray(o.run_index).astype(np.int64); ro = np.asarray(o.run_original_id).astype(np.int64)
    orig = np.repeat(ro, np.diff(ri) // 3); isu = orig == UID
    l = np.full(len(f), pal.BLACK, np.int64); l[isu] = L[np.clip(fid[isu], 0, len(F) - 1)]
    cap = ~isu; cc = v[f].mean(1)
    src = isu & np.isin(l, keepcol)
    if cap.any() and src.any(): l[cap] = l[src][cKDTree(cc[src]).query(cc[cap], workers=-1)[1]]   # hidden glue faces: nearest own colour
    a = meshops.face_areas(v, f); bodies = sorted(M.decompose(), key=lambda p: -p.volume())
    rep[name] = {"faces": int(len(f)), "volume_mm3": round(M.volume(), 1), "bodies": len(bodies), "small_bodies_mm3": [round(b.volume(), 3) for b in bodies[1:6]],
                 "outer_mm2": round(float(a[~cap].sum()), 1), "glue_mm2": round(float(a[cap].sum()), 1),
                 "outer_colours_mm2": {pal.NAMES[q]: round(float(a[~cap & (l == q)].sum()), 1) for q in np.unique(l[~cap])},
                 "topology": meshops.topology(f, len(v))}
    np.savez(f"tseg_{name}.npz", v=v, f=f.astype(np.int32), l=l.astype(np.int8), cap=cap, newcap=cap.copy())
out(Ms, "saint", [pal.SKIN, pal.ORANGE, pal.RED, pal.WHITE]); out(Mp, "pot", [pal.GOLD]); out(Mc, "cobra", [pal.BLACK, pal.BROWN])
rep["sec"] = round(time.time() - t0, 1)
print(json.dumps(rep, indent=1)); json.dump(rep, open("tseg_solid.json", "w"), indent=1)
