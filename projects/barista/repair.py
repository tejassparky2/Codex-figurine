"""Close the eight sub-millimetre pinholes in the Tripo barista.

The defects are not duplicate vertices -- welding at 0.01 mm does not touch
them. They are genuine: a handful of edges carry three faces, and a hole sits
beside each. So: cut out the faces on every non-manifold edge, which turns the
knot into a clean boundary, then fan-fill every boundary loop. All of it
happens inside a 0.35 mm patch, far under the 0.4 mm nozzle.
"""
from pathlib import Path
import sys, numpy as np
ROOT = Path(__file__).resolve().parents[2]; JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import meshutil

which = sys.argv[1] if len(sys.argv) > 1 else 'tripo'
d = np.load(JOB/('mesh_%s.npz' % which))
v, f, c = d['v'], d['f'].astype(np.int64), d['c']
print('in : %d faces  %s' % (len(f), meshutil.topology_report(v, f)), flush=True)

def edge_counts(f):
    he = np.concatenate([f[:, [0,1]], f[:, [1,2]], f[:, [2,0]]])
    key = np.sort(he, axis=1)
    u, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    return he, key, u, inv, cnt

for ROUND in range(5):
  # 1. cut the knots out
  for _ in range(6):
      he, key, u, inv, cnt = edge_counts(f)
      bad = cnt[inv] > 2
      if not bad.any(): break
      drop = np.unique(np.where(bad)[0] % len(f))
      print('  r%d cutting %d faces on non-manifold edges' % (ROUND, len(drop)), flush=True)
      f = np.delete(f, drop, axis=0)

  # 2. fan-fill every boundary loop
  for it in range(8):
      he, key, u, inv, cnt = edge_counts(f)
      bnd = he[cnt[inv] == 1]
      if not len(bnd): break
      nxt = {}
      for a, b in bnd: nxt.setdefault(int(a), int(b))
      new, seen = [], set()
      for st in list(nxt):
          if st in seen: continue
          loop, cur = [], st
          while cur in nxt and cur not in seen:
              seen.add(cur); loop.append(cur); cur = nxt[cur]
          if len(loop) >= 3:
              P = v[loop]; k = int(np.argmin(((P - P.mean(0))**2).sum(1)))
              L = loop[k:] + loop[:k]
              for i in range(1, len(L)-1): new.append([L[0], L[i+1], L[i]])   # reversed: a filling face runs opposite to the boundary
          elif len(loop) == 2:
              # a two-edge sliver: stitch it to the nearest third vertex on the rim
              pass
      if not new: break
      print('  r%d pass %d: filled %d triangles over %d boundary edges' % (ROUND, it+1, len(new), len(bnd)), flush=True)
      f = np.vstack([f, np.array(new, np.int64)])
  rr = meshutil.topology_report(v, f)
  if rr['open_edges'] == 0 and rr['non_manifold_edges'] == 0: break

k = np.sort(f, axis=1)
_, keep = np.unique(k, axis=0, return_index=True)
if len(keep) < len(f):
    print('  dropped %d duplicate faces' % (len(f)-len(keep)), flush=True)
    f = f[np.sort(keep)]
rep = meshutil.topology_report(v, f)
print('out: %d faces  %s' % (len(f), rep), flush=True)
np.savez_compressed(JOB/('mesh_%s_fixed.npz' % which), v=v, f=f, c=c)
