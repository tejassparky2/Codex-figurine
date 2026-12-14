"""color_v8: render the islands k1 changed (largest first), before | after, camera along each island's mean normal.
usage: r_isl.py before.npz after.npz OUT.jpg [N]"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np, rv, meshops
A = np.load(sys.argv[1]); B = np.load(sys.argv[2]); N = int(sys.argv[4]) if len(sys.argv) > 4 else 8
rep = [r for r in json.load(open(H / "work/k1.json"))][:N]
tiles = []
for zz in (A, B):
    V = zz["v"].astype(np.float32); F = zz["f"].astype(np.int64); L = zz["l"].astype(np.int16)
    c = V[F].mean(1); nr, ar = meshops.face_normals_areas(V.astype(float), F)
    lk = rv.Look(V, F, L)
    for r in rep:
        p = np.array(r["centre"]); m = np.linalg.norm(c - p, axis=1) < 1.5
        nn = (nr[m] * ar[m, None]).sum(0); yaw = float(np.degrees(np.arctan2(nn[0], -nn[1]))); el = float(np.degrees(np.arcsin(np.clip(nn[2] / max(np.linalg.norm(nn), 1e-9), -1, 1))))
        img, _ = lk.shot(p, 4.0, yaw, el, 360, mode="flat")
        tiles.append(rv.label(img, f"{r['from']}->{r['to']} {r['mm2']}"))
rv.grid(tiles, len(rep)).convert("RGB").save(sys.argv[3], quality=88); print("ok")
