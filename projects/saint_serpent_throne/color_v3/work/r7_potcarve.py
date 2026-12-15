"""r7: make the gold pot slide out along ONE direction d past BOTH the saint (hand + left loop) and part 1:
pot' = pot - U_t (neighbours - t*d), t = 0..T (the volume the neighbours would sweep through the pot as it leaves).
Neighbours are cropped to the pot's box + 4 mm first (manifold3d, exact). Largest pot body kept; labels by face_id.
usage: r7_potcarve.py POT SAINT PART1 OUT dx,dy,dz [T=2.5]"""
import sys, json
import numpy as np, manifold3d as m3
from scipy.spatial import cKDTree
sys.path[:0] = ["../../../../scripts"]; import meshops
pot, sa, p1, out = sys.argv[1:5]; d = np.array([float(x) for x in sys.argv[5].split(",")]); d /= np.linalg.norm(d)
T = float(sys.argv[6]) if len(sys.argv) > 6 else 2.5
def mk(z, fid=None):
    f = z["f"].astype(np.uint32); fid = np.arange(len(f), dtype=np.uint32) if fid is None else fid
    return m3.Manifold(m3.Mesh(vert_properties=np.array(z["v"], np.float32, order="C", copy=True), tri_verts=np.array(f, order="C", copy=True), face_id=fid))
P = np.load(pot); Mp = mk(P); PID = int(np.asarray(Mp.to_mesh().run_original_id)[0])
lo = P["v"].min(0) - 4; hi = P["v"].max(0) + 4
box = m3.Manifold.cube(tuple((hi - lo).tolist())).translate(tuple(lo.tolist()))
nb = [mk(np.load(sa)) ^ box, mk(np.load(p1)) ^ box]
obst = m3.Manifold.batch_boolean(nb, m3.OpType.Add)
sweep = [obst.translate(tuple((-t * d).tolist())) for t in np.arange(0.0, T + 1e-9, 0.25)]
S = m3.Manifold.batch_boolean(sweep, m3.OpType.Add)
C = Mp - S
parts = sorted(C.decompose(), key=lambda p: -p.volume()); C = parts[0]
o = C.to_mesh(); v = np.asarray(o.vert_properties)[:, :3].astype(float); f = np.asarray(o.tri_verts).astype(np.int64)
fid = np.asarray(o.face_id).astype(np.int64); ri = np.asarray(o.run_index).astype(np.int64); ro = np.asarray(o.run_original_id).astype(np.int64)
orig = np.repeat(ro, np.diff(ri) // 3); isp = orig == PID
l = np.full(len(f), -1, np.int64); l[isp] = P["l"][np.clip(fid[isp], 0, len(P["f"]) - 1)]
cap = np.zeros(len(f), bool); cap[isp] = P["cap"][np.clip(fid[isp], 0, len(P["f"]) - 1)].astype(bool); cap[~isp] = False          # carved faces are exposed surface (the channel), not glue
cc = v[f].mean(1)
if (~isp).any(): l[~isp] = l[isp][cKDTree(cc[isp]).query(cc[~isp], workers=-1)[1]]
np.savez(out, v=v, f=f.astype(np.int32), l=l.astype(np.int8), cap=cap)
ar = meshops.face_areas(v, f)
rep = {"dir": np.round(d, 4).tolist(), "T_mm": T, "pot_volume_before": round(Mp.volume(), 2), "after": round(C.volume(), 2), "removed_mm3": round(Mp.volume() - C.volume(), 2),
       "new_carved_faces_mm2": round(float(ar[~isp].sum()), 2), "bodies_dropped_mm3": [round(p.volume(), 3) for p in parts[1:6]], "topology": meshops.topology(f, len(v))}
print(json.dumps(rep)); json.dump(rep, open(out.replace(".npz", ".json"), "w"), indent=1)
