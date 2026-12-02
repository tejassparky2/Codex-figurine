"""Register the Tripo bust DIRECTLY to the original body's head region.

The existing Meshy job registered Tripo only to the Meshy shape, because Tripo
was used there as a colour source.  For a geometry join the bust itself has to
sit on the body, so the fit is refined against the body instead -- the Meshy
pose is kept only as the starting guess, since it is known to be close.
"""
from pathlib import Path
import sys, json
import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
JOB  = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf

def similarity(src, dst):
    a, b = src.mean(0), dst.mean(0)
    X, Y = src - a, dst - b
    U, S, Vt = np.linalg.svd(X.T @ Y)
    R = Vt.T @ U.T
    if np.linalg.det(R) < 0:
        Vt[-1] *= -1; R = Vt.T @ U.T
    scale = np.trace((X @ R.T).T @ Y) / np.sum(X * X)
    return scale, R, b - scale * (a @ R.T)

body = mesh3mf.read_3mf(ROOT/'projects/traditional_couple_150mm/models/final_refined/traditional_couple_150mm_refined.3mf')
bv, bf, bi = body.mesh.vertices, body.mesh.triangles, body.mesh.face_color_index
print('body: %d verts  %d faces  z %.2f..%.2f' % (len(bv), len(bf), bv[:,2].min(), bv[:,2].max()))

t  = np.load(ROOT/'projects/meshy_body_join/aligned_texture.npz')
tv, tf, tc = t['vertices'].astype(float), t['triangles'], t['colors'].astype(float)
print('tripo (via meshy pose): %d verts  %d faces  z %.2f..%.2f'
      % (len(tv), len(tf), tv[:,2].min(), tv[:,2].max()))

# Target: the body's own heads and shoulders.  Source: the same band of the bust.
target = bv[bv[:,2] > 108]
rng = np.random.default_rng(411)
target = target[rng.choice(len(target), min(140000, len(target)), replace=False)]
tree = cKDTree(target)

ids = np.flatnonzero(tv[:,2] > 108)
ids = rng.choice(ids, min(30000, len(ids)), replace=False)
src = tv[ids]

scale, R, trans = 1.0, np.eye(3), np.zeros(3)
for i in range(60):
    cur = scale*(src @ R.T) + trans
    d, near = tree.query(cur)
    keep = d < np.quantile(d, 0.78)
    ns, nr, nt = similarity(src[keep], target[near[keep]])
    if not (0.80 < ns < 1.25):
        print('  scale guard tripped at iter', i); break
    change = np.linalg.norm(nt - trans) + abs(ns - scale)*np.ptp(tv[:,2])
    scale, R, trans = ns, nr, nt
    if change < 2e-4: break

out = scale*(tv @ R.T) + trans
d, _ = tree.query(out[ids])
rep = {'scale': float(scale), 'rotation': R.tolist(), 'translation': trans.tolist(),
       'trimmed_mean_mm': float(np.mean(np.sort(d)[:int(.78*len(d))])),
       'median_mm': float(np.median(d)), 'iterations': i+1,
       'bounds': np.array([out.min(0), out.max(0)]).tolist()}
print('tripo -> body:', json.dumps({k: rep[k] for k in
      ('scale','trimmed_mean_mm','median_mm','iterations')}))
print('  bounds z %.2f .. %.2f' % (out[:,2].min(), out[:,2].max()))

np.savez_compressed(JOB/'aligned.npz', tripo_v=out, tripo_f=tf, tripo_c=tc,
                    body_v=bv, body_f=bf, body_labels=bi)
(JOB/'registration.json').write_text(json.dumps({'tripo_to_body': rep,
    'body_palette': body.colorgroup}, indent=2))
print('saved aligned.npz')
