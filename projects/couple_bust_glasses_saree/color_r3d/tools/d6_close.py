"""r3d: morphological CLOSING of the groom's beard black on the mesh (face centroids, radius RC mm): narrow skin inlets
and slivers between beard strands (< 2 RC wide) -> black.  Lips (box above / below the teeth), nose and the eyes/glasses
never change.  usage: d6_close.py IN.npz FRAMES.json GLASSES.npy OUT.npz"""
import sys, os, json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "projects/couple_gown_sherwani/color_r6"))
import r6  # noqa: E402
RC = float(os.environ.get("RC", 0.4))
z = dict(np.load(sys.argv[1])); fr = json.load(open(sys.argv[2]))["groom"]; gl = np.load(sys.argv[3]).astype(bool)
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); C = V[F].mean(1)
o, R, U = (np.asarray(fr[k], float) for k in ("origin", "right", "up"))
q = C - o
zone = ~gl & (q @ U < -4.5) & (q @ U > -26) & (np.abs(q @ R) < 18)
wh = np.flatnonzero((L == 2) & zone); tu, tr = q[wh] @ U, q[wh] @ R
lips = (q @ U > np.percentile(tu, 5) - 3.0) & (q @ U < np.percentile(tu, 95) + 1.6) & \
       (q @ R > np.percentile(tr, 1) - 1.5) & (q @ R < np.percentile(tr, 99) + 1.5)
nose = (q @ U > -8.3) & (np.abs(q @ R) < 4.8)
ids = np.flatnonzero(zone)
blk = ids[L[ids] == 1]
tb = cKDTree(C[blk])
d1, _ = tb.query(C[ids], distance_upper_bound=RC)
dil = np.isfinite(d1)                                   # within RC of black
far = ids[~dil]                                         # surely not black after dilation
tf = cKDTree(C[far])
d2, _ = tf.query(C[ids], distance_upper_bound=RC)
closed = ~np.isfinite(d2)
hit = ids[closed & (L[ids] == 0) & ~lips[ids] & ~nose[ids]]
_, A = r6.normals(V, F)
L[hit] = 1
z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[4], **z)
info = {"RC": RC, "skin_to_black_faces": int(len(hit)), "mm2": round(float(A[hit].sum()), 3)}
json.dump(info, open(sys.argv[4] + ".json", "w")); print(info)
