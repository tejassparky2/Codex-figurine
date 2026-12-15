"""tseg 1: Tripo Studio segmentation export (3 nodes) -> the v3 print frame (same affine as s0_load: load_glb_uv height 150).
The affine is solved on the ORIGINAL GLB (world positions from glbread.load_parts vs load_glb_uv, same vertex order), then
applied to the segmentation nodes (world positions).  Checks the face count and that every seg vertex lands on an original
vertex.  out: tseg/seg_raw.npz (v, f, part)"""
import sys, json, time
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
H = Path(__file__).resolve().parent; ROOT = H.parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from glbread import load_parts
from f1.uvsample import load_glb_uv
t0 = time.time(); M = H.parents[2] / "models"
o = load_parts(str(M / "saint_coils_v3_textured.glb")); Vg = np.vstack([p[1] for p in o])
src = load_glb_uv(str(M / "saint_coils_v3_textured.glb"), height=150.0); Vv = src["v"].astype(float)
rep = {"orig_world_verts": len(Vg), "orig_v3_verts": len(Vv)}
assert len(Vg) == len(Vv), rep
Xh = np.c_[Vg, np.ones(len(Vg))]; A, *_ = np.linalg.lstsq(Xh, Vv, rcond=None)
rep["affine_rms_mm"] = float(np.sqrt(((Xh @ A - Vv) ** 2).sum(1).mean()))
S = load_parts(str(M / "tripo_seg/saint_tripo_seg_export.glb"))
V, F, P = [], [], []; off = 0
for i, (nm, v, f) in enumerate(S):
    V.append(np.c_[v, np.ones(len(v))] @ A); F.append(f + off); P.append(np.full(len(f), i)); off += len(v)
    rep[f"node{i}"] = {"name": nm, "verts": len(v), "faces": len(f)}
V = np.vstack(V); F = np.vstack(F); P = np.concatenate(P)
d, _ = cKDTree(Vv).query(V, workers=-1)
V = (V - [0, 0, 0.35]) * 1.002339          # the r5 / r9b frame (base flat cut at z 0.35, whole assembly x1.002339 -> 150 mm)
rep.update({"seg_faces": int(len(F)), "seg_vert_to_orig_max_mm": float(d.max()), "seg_vert_to_orig_p99_mm": float(np.percentile(d, 99)),
            "bbox": [np.round(V.min(0), 2).tolist(), np.round(V.max(0), 2).tolist()], "sec": round(time.time() - t0, 1)})
np.savez(H / "seg_raw.npz", v=V, f=F.astype(np.int32), part=P.astype(np.int8))
print(json.dumps(rep, indent=1)); json.dump(rep, open(H / "seg_raw.json", "w"), indent=1)
