"""Lens-blocker box for block_lens_supports.py, in the OBJECT coords of the tilted groom 3MF (the script reads the object
vertices): glasses zone in his face frame (|a| < 10.5, -4 < b < 3, h > -2, within 16 mm; frames.json origin dz -1) of
the working npz, turned like the export (strong/groom.npz), + the object offset found by nearest vertex, + 0.3 mm.
usage: strong_lens_box.py WORK.npz TURNED.npz OBJ.3mf > box.txt"""
import sys, re, zipfile, json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
H = Path(__file__).resolve().parents[1]
zf, zt = np.load(sys.argv[1]), np.load(sys.argv[2])
V0, Vt, F = zf["v"].astype(float), zt["v"].astype(float), zf["f"]
fr = json.load(open(H / "work/frames.json"))["groom"]
o = np.asarray(fr["origin"]) + np.array([0, 0, -1.0]); R, U, N = (np.asarray(fr[k]) for k in ("right", "up", "normal"))
q = V0[F].mean(1) - o
zone = (np.abs(q @ R) < 10.5) & (q @ U > -4) & (q @ U < 3) & (q @ N > -2) & (np.linalg.norm(q, axis=1) < 16)
zi = zipfile.ZipFile(sys.argv[3]); nm = [n for n in zi.namelist() if n.startswith("3D/Objects/") and n.endswith(".model")][0]
Vo = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', zi.read(nm)), float)
off = Vo.min(0) - Vt.min(0)
d, _ = cKDTree(Vo).query(Vt[np.random.default_rng(0).choice(len(Vt), 2000, replace=False)] + off)
P = Vt[F[zone]].mean(1) + off; lo, hi = P.min(0) - 0.3, P.max(0) + 0.3
print(f"# zone faces {zone.sum()}, object match NN median {np.median(d):.4f}", file=sys.stderr)
print(" ".join(f"{x:.2f}" for x in (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])))
