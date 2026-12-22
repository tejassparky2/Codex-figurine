"""quick labelled views: lk.py labels.npy out.jpg cx cy cz half yaws(comma) [mesh=base.npz] [mode=lit]"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0]); sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job, rv
a = sys.argv[1:]
mesh = a[7] if len(a) > 7 else "base.npz"
z = np.load(job.W / mesh) if not mesh.endswith(".npz") or "/" not in mesh else np.load(mesh)
V, F = z["v"], z["f"]
L = np.load(a[0]) if a[0].endswith(".npy") else z["l"]
mode = a[8] if len(a) > 8 else "lit"
lk = rv.Look(V, F, L)
p = [float(x) for x in a[2:5]]; half = float(a[5]); yaws = [float(x) for x in a[6].split(",")]
t = []
for y in yaws:
    im, _ = lk.shot(p, half, y, 0, 600, mode=mode); t.append(rv.label(im, f"y{int(y)}"))
rv.grid(t, min(len(t), 4)).convert("RGB").save(a[1], quality=85)
