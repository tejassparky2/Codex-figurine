"""saint_serpent_throne s0: GLB -> print frame at 150 mm (owner 2026-12-14: 150 mm, was 200) (Z up, front -Y), per-face texture rgb (exact wedge UVs,
4 barycentric samples, bilinear), position weld, topology. out: work/raw.npz (v,f,rgb), work/s0.json"""
import sys, json, time
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from f1.uvsample import load_glb_uv
import meshops
t0 = time.time()
src = load_glb_uv(str(H.parents[1] / "models/saint_coils_v3_textured.glb"), height=150.0)
V, F, UV, tex = src["v"], src["f"].astype(np.int64), src["uv"], src["tex"]
print("raw", V.shape, F.shape, tex.shape, f"{time.time()-t0:.0f}s", flush=True)
Ht, Wt = tex.shape[:2]
def samp(uv):
    x = (uv[:, 0] % 1.0) * Wt - 0.5; y = (uv[:, 1] % 1.0) * Ht - 0.5   # glTF: v down from top
    x0 = np.clip(np.floor(x).astype(int), 0, Wt - 1); y0 = np.clip(np.floor(y).astype(int), 0, Ht - 1)
    x1 = np.clip(x0 + 1, 0, Wt - 1); y1 = np.clip(y0 + 1, 0, Ht - 1)
    fx = np.clip(x - x0, 0, 1)[:, None]; fy = np.clip(y - y0, 0, 1)[:, None]
    t = tex.astype(np.float32)
    return (t[y0, x0] * (1 - fx) * (1 - fy) + t[y0, x1] * fx * (1 - fy) + t[y1, x0] * (1 - fx) * fy + t[y1, x1] * fx * fy)
B = np.array([[1/3, 1/3, 1/3], [2/3, 1/6, 1/6], [1/6, 2/3, 1/6], [1/6, 1/6, 2/3]])
acc = np.zeros((len(F), 3), np.float32)
for b in B:
    uv = UV[F[:, 0]] * b[0] + UV[F[:, 1]] * b[1] + UV[F[:, 2]] * b[2]
    acc += samp(uv)
fac = np.asarray(src["factor"], float).ravel()[:3]
fac = fac / 255.0 if fac.max() > 1.5 else fac   # glbread gives the factor on a 0-255 scale
rgb = np.clip(acc / len(B) * fac, 0, 255).astype(np.uint8)
print("sampled", f"{time.time()-t0:.0f}s", flush=True)
Vw, Fw, inv, _ = meshops.weld(V, F, decimals=5)
keep = (Fw[:, 0] != Fw[:, 1]) & (Fw[:, 1] != Fw[:, 2]) & (Fw[:, 0] != Fw[:, 2])
Fw = Fw[keep]; rgb = rgb[keep]
topo = meshops.topology(Fw, len(Vw))
print("welded", len(Vw), len(Fw), topo, flush=True)
e = np.linalg.norm(Vw[Fw[:, [1, 2, 0]]] - Vw[Fw], axis=2)
rep = {"raw_faces": int(len(F)), "faces": int(len(Fw)), "verts": int(len(Vw)), "degenerate_dropped": int((~keep).sum()),
       "topology": topo, "bbox_mm": [[round(float(x), 2) for x in Vw.min(0)], [round(float(x), 2) for x in Vw.max(0)]],
       "scale": src["scale"], "edge_median_mm": round(float(np.median(e)), 4)}
print(rep)
np.savez(H / "raw.npz", v=Vw.astype(np.float64), f=Fw.astype(np.int32), rgb=rgb)
json.dump(rep, open(H / "s0.json", "w"), indent=1)
print(f"done {time.time()-t0:.0f}s")
