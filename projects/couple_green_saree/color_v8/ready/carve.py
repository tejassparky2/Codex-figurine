"""v8 READY glue fix by boolean: Tripo's fused mesh crosses itself at the contacts, so near the glue caps her outer
surface dips up to ~1.2 mm inside him (705 vertices, median 0.27 mm from her cap).  bride_new = bride - groom
(manifold3d, exact), labels / cap carried by the original face id; new faces (his surface, now her contact face,
hidden against him) take the nearest original bride face's label and cap=True.  usage: carve.py A.npz B.npz OUT.npz"""
import sys, json, time
import numpy as np, manifold3d as m3
from scipy.spatial import cKDTree
a = np.load(sys.argv[1]); b = np.load(sys.argv[2])
na = len(a["f"])
def M(v, f, off):
    return m3.Manifold(m3.Mesh(vert_properties=np.ascontiguousarray(v, np.float32), tri_verts=np.ascontiguousarray(f, np.uint32),
                               face_id=np.arange(off, off + len(f), dtype=np.uint32)))
t = time.time()
A = M(a["v"], a["f"], 0); B = M(b["v"], b["f"], na)
print("status", A.status(), B.status())
R = A - B
o = R.to_mesh(); V = np.asarray(o.vert_properties)[:, :3].astype(float); F = np.asarray(o.tri_verts).astype(np.int64)
fid = np.asarray(o.face_id).astype(np.int64)
old = fid < na
L = np.zeros(len(F), np.int16); cap = np.zeros(len(F), bool)
L[old] = a["l"][fid[old]]; cap[old] = a["cap"][fid[old]].astype(bool)
c = V[F].mean(1)
if (~old).any():
    A0 = a["v"][a["f"]].mean(1); _, j = cKDTree(A0).query(c[~old]); L[~old] = a["l"][j]; cap[~old] = True
area = lambda V, F: 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
rep = {"sec": round(time.time() - t, 1), "faces_in": na, "faces_out": len(F), "new_faces": int((~old).sum()),
       "new_area_mm2": round(float(area(V, F[~old]).sum()), 2), "vol_in": round(A.volume(), 1), "vol_out": round(R.volume(), 1),
       "genus": R.genus(), "bodies": len(R.decompose())}
np.savez(sys.argv[3], v=V, f=F, l=L, cap=cap); print(json.dumps(rep))
