"""shape diameter per face (inward ray cone, median hit distance) round the bride's right arm; rendered in bins."""
import sys, time, numpy as np, cv2, r6
import embreex.rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from look import Look, label
d = r6.load(sys.argv[1]); out = sys.argv[2]
V, F = d['v'], d['f']; cen = V[F].mean(1); N, A = r6.normals(V, F)
c = np.array([-14.0, -15.0, 56.0]); sel = np.flatnonzero(np.linalg.norm(cen - c, axis=1) < 16)
t = time.time(); s = rtcs.EmbreeScene(); TriangleMesh(s, V.astype(np.float32)[F]); print('scene', round(time.time() - t, 2))
def sdf(idx, n_cone=8, ang=25):
    n = -N[idx]; o = cen[idx] + n * 1e-3
    e1 = np.cross(n, [0, 0, 1.0]); bad = np.linalg.norm(e1, axis=1) < 1e-3; e1[bad] = np.cross(n[bad], [1.0, 0, 0])
    e1 /= np.linalg.norm(e1, axis=1, keepdims=True); e2 = np.cross(n, e1)
    dirs = [n] + [np.cos(np.radians(ang)) * n + np.sin(np.radians(ang)) * (np.cos(a) * e1 + np.sin(a) * e2)
                  for a in np.linspace(0, 2 * np.pi, n_cone, endpoint=False)]
    D = []
    for dr in dirs:
        r = s.run(o.astype(np.float32), dr.astype(np.float32), output=1)
        tf = np.where(r['geomID'] >= 0, r['tfar'], np.inf); D.append(tf)
    D = np.array(D)
    return np.median(D, 0)
t = time.time(); sd = sdf(sel); print('sdf', len(sel), round(time.time() - t, 2))
np.save(out.replace('.jpg', '.npy'), np.c_[sel, sd])
bins = np.digitize(sd, [2.0, 4.5, 6.5, 9.0]); pal = np.array([4, 0, 2, 1, 3])
L = np.full(len(F), 5); L[sel] = pal[bins]
lk = Look(V, F, L)
rows = []
for p, h in ((( -11.5, -19, 46), 6), ((-14.5, -15.5, 58), 9)):
    rows.append(np.concatenate([label(lk.shot(p, h, y, 0, 240, 'flat')[0], f'y{y}') for y in (0, -35, 35, -60, 60, -90, 90, 180)], 1))
cv2.imwrite(out, np.concatenate(rows, 0))
