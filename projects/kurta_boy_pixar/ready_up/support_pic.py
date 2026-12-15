"""Picture: support extrusion points (red = interface, orange = support) over the model near given spots (front x-z and
side y-z, 5 mm windows).  usage: support_pic.py READY.3mf plate_1.gcode model.npz OUT.png x,y,z ..."""
import re, sys, zipfile
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ready, gc, npz, out = sys.argv[1:5]; spots = [tuple(map(float, s.split(','))) for s in sys.argv[5:]]
z = np.load(npz); V, F, L = z['v'].astype(float), z['f'], z['l']
zf = zipfile.ZipFile(ready); main = zf.read('3D/3dmodel.model').decode()
t = np.array([float(v) for v in re.findall(r'<item objectid="\d+"[^>]*transform="([^"]+)"', main)[0].split()]).reshape(4, 3)
name = [n for n in zf.namelist() if n.startswith('3D/Objects/')][0]
vs = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', zf.read(name)), float)
off = V.min(0) - vs.min(0); Ri = np.linalg.inv(t[:3])
pts = []; typ = None; x = y = zc = 0.0
for line in open(gc, errors='ignore'):
    if line.startswith(';TYPE:'): typ = line[6:].strip(); continue
    if not line.startswith('G1'): continue
    m = dict((k, float(v)) for k, v in re.findall(r'([XYZE])(-?[\d.]+)', line))
    x, y, zc = m.get('X', x), m.get('Y', y), m.get('Z', zc)
    if typ in ('Support', 'Support interface') and m.get('E', 0) > 0: pts.append((x, y, zc, typ == 'Support interface'))
Pp = np.array(pts); G = (Pp[:, :3] - t[3]) @ Ri + off
C = V[F].mean(1); col = np.array(['#DEA485', '#141416', '#C8C8C8', '#4C2C21'])
fig, ax = plt.subplots(len(spots), 2, figsize=(10, 5 * len(spots)), squeeze=False)
for r, (sx, sy, sz) in enumerate(spots):
    for cidx, (a, b, lab) in enumerate(((0, 2, 'front x-z'), (1, 2, 'side y-z'))):
        o = 1 - cidx  # axis left out for the slab
        mm = (np.abs(C[:, a] - (sx, sy)[cidx]) < 6) & (np.abs(C[:, 2] - sz) < 6) & (np.abs(C[:, o] - (sx, sy)[o]) < 3)
        sub = np.where(mm)[0][::3]
        ax[r, cidx].scatter(C[sub, a], C[sub, 2], s=0.3, c=col[L[sub]])
        g = (np.abs(G[:, a] - (sx, sy)[cidx]) < 6) & (np.abs(G[:, 2] - sz) < 6) & (np.abs(G[:, o] - (sx, sy)[o]) < 3)
        ax[r, cidx].scatter(G[g, a], G[g, 2], s=2, c=np.where(Pp[g, 3] > 0, 'red', 'orange'))
        ax[r, cidx].set_title(f'{lab} at ({sx},{sy},{sz}) slab +-3 mm'); ax[r, cidx].set_aspect('equal')
plt.tight_layout(); plt.savefig(out, dpi=80); print('ok', out)
