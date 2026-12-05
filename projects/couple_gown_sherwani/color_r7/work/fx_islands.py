"""islands inside a fixture's judged faces: fx_islands.py circles.json ID_PREFIX part_dir part"""
import sys, json, numpy as np
from pathlib import Path
sys.path.insert(0, '.'); sys.path.insert(0, str(Path('.').resolve().parents[2]))
import r6
from pipeline import boundary as B
c = json.load(open(sys.argv[1])); fid_, dirn, part = sys.argv[2], sys.argv[3], sys.argv[4]
fx = [f for f in c['fixtures'] if f['id'].startswith(fid_)][0]
d = r6.load(f'{dirn}/{part}.npz'); V, F, L = d['v'], d['f'], d['l']; cen = V[F].mean(1); nr, ar = r6.normals(V, F)
pts = np.array([fx['at']] + fx.get('more_at', []))
m = np.zeros(len(F), bool)
for q in pts: m |= np.linalg.norm(cen - q, axis=1) < fx['radius']
m &= (nr @ np.array(fx['view_dir'])) < 0.2
ids = np.flatnonzero(m)
topo = B.Topo(V, F, ids)
cc, ca, col = B.components(topo, L[ids].astype(np.int64))
nb = np.bincount(np.r_[topo.fa, topo.fb], minlength=topo.nf)
edge = np.unique(cc[nb < 3])
small = (ca < 1.5) & (ca > 0.01); small[edge] = False
print(fid_, dirn, 'islands', int(small.sum()))
for k in np.flatnonzero(small)[:15]:
    f = ids[cc == k]
    print('   label', L[f[0]], 'area', round(float(ca[k]), 3), 'cen', np.round(cen[f].mean(0), 2).tolist(), 'n', len(f), 'prot', d['protect'][f].mean().round(2))
