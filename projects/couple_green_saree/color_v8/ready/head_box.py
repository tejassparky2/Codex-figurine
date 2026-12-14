"""Head box in the BUILD space of a READY 3MF (what fragile_gate.py --box reads: pause_plan.load_painted applies the
build transform): working-frame npz -> group_orientation.turn(TURN) -> object coords (+ the bbox-min offset, checked
by nearest vertex) -> build item transform.  Box = faces within R mm of the head origin (frames.json, + dz) + 0.5 mm.
usage: head_box.py READY.3mf work.npz WHO TURN [R] [DZ]"""
import sys, re, zipfile, json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))
from group_orientation import turn
f3, npz, who, ang = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
Rr = float(sys.argv[5]) if len(sys.argv) > 5 else 16.0; dz = float(sys.argv[6]) if len(sys.argv) > 6 else -1.0
z = np.load(npz); V = z["v"].astype(float)
fr = json.load(open(ROOT / "projects/couple_green_saree/color_v8/work/frames.json"))[who]
o = np.asarray(fr["origin"], float) + np.array([0, 0, dz])
head = V[np.linalg.norm(V - o, axis=1) < Rr]
zi = zipfile.ZipFile(f3)
obj = [n for n in zi.namelist() if n.startswith("3D/Objects/") and n.endswith(".model")][0]
Vo = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', zi.read(obj)), float)
items = re.findall(r'<item objectid="\d+"[^>]*transform="([^"]+)"', zi.read("3D/3dmodel.model").decode())
t = np.array([float(x) for x in items[0].split()]).reshape(4, 3)
Vt = turn(V, ang); Vt[:, 2] -= Vt[:, 2].min()
off = Vo.min(0) - Vt.min(0)
d, _ = cKDTree(Vo).query(Vt[np.random.default_rng(0).choice(len(Vt), 2000, replace=False)] + off)
Ht = turn(head, ang); Ht[:, 2] -= turn(V, ang)[:, 2].min()
B = (Ht + off) @ t[:3] + t[3]
lo, hi = B.min(0) - 0.5, B.max(0) + 0.5
print(f"# object match NN median {np.median(d):.4f} p95 {np.percentile(d, 95):.4f}; head verts {len(head)}", file=sys.stderr)
print(" ".join(f"{x:.2f}" for x in (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])))
