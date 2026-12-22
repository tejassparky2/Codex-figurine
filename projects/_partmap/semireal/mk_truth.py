"""Bring an approved final colour mesh back into the intake frame (for partmap_score). Local helper, semireal test 2026-12-18."""
import sys, json, numpy as np
from scipy.spatial import cKDTree
job, src, ref, out = sys.argv[1:5]
z = dict(np.load(src)); V = z['v'].astype(np.float64)
R = cKDTree(np.load(ref)['v'].astype(np.float64)); rng = np.random.default_rng(0); info = {'src': src, 'ref': ref}
if job == 'krishna':
    s0 = json.load(open('projects/krishna_flute_seated/color_r1/work/s0.json'))
    V = V / s0['scale']; V[:, 2] += s0['z0']; info['inverse'] = f"p/{s0['scale']} + [0,0,{s0['z0']}]"
if job == 'football':
    ang = np.radians(float(sys.argv[5])); Rz = np.array([[np.cos(ang), -np.sin(ang), 0], [np.sin(ang), np.cos(ang), 0], [0, 0, 1]])
    V = V @ Rz.T; t = np.zeros(3)
    for it in range(20):
        s = rng.choice(len(V), 60000, replace=False); d, i = R.query(V[s]); m = d < 2
        dt = np.median(R.data[i[m]] - V[s][m], axis=0); V += dt; t += dt
    info['rot_z_deg'] = float(sys.argv[5]); info['translate'] = t.round(4).tolist()
s = rng.choice(len(V), 200000, replace=False); d = R.query(V[s])[0]
info['nearest_vertex_mm'] = {'median': round(float(np.median(d)), 4), 'p90': round(float(np.percentile(d, 90)), 3), 'p99': round(float(np.percentile(d, 99)), 3)}
z['v'] = V.astype(np.float32); np.savez(out, **z); print(json.dumps(info)); json.dump(info, open(out.replace('.npz', '_frame.json'), 'w'), indent=1)
