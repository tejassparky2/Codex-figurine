"""Saint truth = approved saint (edge/box_final_b) + seat/serpent (edge/c4) + pot (gluesim/g_pot), glue caps marked; frame = color_v3/work/raw.npz (GLB at 150 mm)."""
import json, numpy as np
from scipy.spatial import cKDTree
W = 'projects/saint_serpent_throne/color_v3/work/'
parts = [W + 'edge/box_final_b.npz', W + 'edge/c4.npz', W + 'gluesim/g_pot.npz']
V, F, L, C = [], [], [], []; off = 0
for p in parts:
    z = np.load(p); cap = z['cap'].astype(bool)
    if 'newcap' in z: cap |= z['newcap'].astype(bool)
    print(p, len(z['f']), 'cap faces', int(cap.sum()), 'labels', np.bincount(z['l'].astype(int), minlength=7))
    V.append(z['v'].astype(np.float64)); F.append(z['f'].astype(np.int64) + off); L.append(z['l'].astype(np.int16)); C.append(cap); off += len(z['v'])
V = np.vstack(V); F = np.vstack(F); L = np.concatenate(L); C = np.concatenate(C)
R = cKDTree(np.load(W + 'raw.npz')['v'].astype(np.float64)); rng = np.random.default_rng(0)
s = rng.choice(len(V), 200000, replace=False); d = R.query(V[s])[0]
info = {'parts': parts, 'ref': W + 'raw.npz', 'nearest_vertex_mm': {'median': round(float(np.median(d)), 4), 'p90': round(float(np.percentile(d, 90)), 3), 'p99': round(float(np.percentile(d, 99)), 3)}}
print(info); np.savez('projects/_partmap/semireal/saint_serpent_throne/truth.npz', v=V.astype(np.float32), f=F.astype(np.int32), l=L, cap=C)
json.dump(info, open('projects/_partmap/semireal/saint_serpent_throne/truth_frame.json', 'w'), indent=1)
