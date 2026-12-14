"""color_v8: which view_sawtooth spots are new / gone between two runs (match radius 0.4 mm), with head-frame (u, v).
usage: saw_diff.py before.json after.json who"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, v8
a = json.load(open(sys.argv[1]))["spots"]; b = json.load(open(sys.argv[2]))["spots"]
h = v8.heads()[sys.argv[3]]; o, R, U = (np.asarray(h[k]) for k in ("origin", "right", "up"))
pa = np.array([x["at"] for x in a]).reshape(-1, 3); pb = np.array([x["at"] for x in b]).reshape(-1, 3)
def uv(p): return [round(float((p - o) @ R), 2), round(float((p - o) @ U), 2)]
for nm, X, P, Q in (("new", b, pb, pa), ("gone", a, pa, pb)):
    s = [x for x, p in zip(X, P) if len(Q) == 0 or np.min(np.linalg.norm(Q - p, axis=1)) > 0.4]
    print(nm, len(s), round(sum(x["mm2"] for x in s), 4))
    for x in sorted(s, key=lambda x: -x["mm2"]):
        print("   ", x["kind"], x["mm2"], "uv", uv(np.array(x["at"])), "view", x["view"])
