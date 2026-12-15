"""Where do the slicer's supports touch the model?  Parses plate_1.gcode (;TYPE:Support / Support interface extrusion
moves), maps them to the model frame (READY item transform + object offset, as fragile_gate.gcode_to_model), and for
every support point within TOUCH mm of the surface reports the touched face's class: face box, skin, blocked, label.
usage: support_contacts.py READY.3mf plate_1.gcode model.npz block.npy OUT.json"""
import re, sys, json, zipfile
import numpy as np
from scipy.spatial import cKDTree
ready, gc, npz, blk, out = sys.argv[1:6]; TOUCH = 0.45
z = np.load(npz); V, F, L = z['v'].astype(float), z['f'], z['l']; block = np.load(blk)
zf = zipfile.ZipFile(ready); main = zf.read('3D/3dmodel.model').decode()
t = np.array([float(v) for v in re.findall(r'<item objectid="\d+"[^>]*transform="([^"]+)"', main)[0].split()]).reshape(4, 3)
R, T = t[:3], t[3]
name = [n for n in zf.namelist() if n.startswith('3D/Objects/')][0]
vs = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', zf.read(name)), float)
off = V.min(0) - vs.min(0); Ri = np.linalg.inv(R)
pts = []; typ = None; x = y = zc = 0.0
for line in open(gc, errors='ignore'):
    if line.startswith(';TYPE:'): typ = line[6:].strip(); continue
    if not line.startswith('G1'): continue
    m = dict((k, float(v)) for k, v in re.findall(r'([XYZE])(-?[\d.]+)', line))
    x, y, zc = m.get('X', x), m.get('Y', y), m.get('Z', zc)
    if typ in ('Support', 'Support interface') and m.get('E', 0) > 0 and ('X' in m or 'Y' in m):
        pts.append((x, y, zc, typ == 'Support interface'))
P = np.array(pts); G = (P[:, :3] - T) @ Ri + off
C = V[F].mean(1); tree = cKDTree(C); d, i = tree.query(G, distance_upper_bound=TOUCH)
hit = np.isfinite(d); fi = i[hit]
c = C[fi]; face = (c[:, 2] > 92) & (c[:, 1] < -6) & (np.abs(c[:, 0]) < 24)
skin = L[fi] == 0
names = {0: 'skin', 1: 'black', 2: 'white', 3: 'brown'}
rep = {'support_points': int(len(P)), 'touching_points': int(hit.sum()),
       'touch_face_box': int(face.sum()), 'touch_skin': int(skin.sum()), 'touch_blocked': int(block[fi].sum()),
       'touch_by_label': {names[k]: int((L[fi] == k).sum()) for k in range(4)}}
# where they touch: 2 mm cells, biggest groups
key = np.round(c / 4).astype(int); u, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
top = np.argsort(-cnt)[:14]
rep['touch_areas'] = [{'at_mm': (u[k] * 4).tolist(), 'points': int(cnt[k]),
                       'labels': {names[l]: int(((L[fi] == l) & (inv.ravel() == k)).sum()) for l in range(4) if ((L[fi] == l) & (inv.ravel() == k)).any()}} for k in top]
skin_pts = c[skin]
rep['skin_touch_at'] = np.round(skin_pts[np.argsort(skin_pts[:, 2])][::max(1, len(skin_pts) // 12)], 1).tolist() if len(skin_pts) else []
json.dump(rep, open(out, 'w'), indent=1); print(json.dumps({k: v for k, v in rep.items() if k not in ('touch_areas',)}, indent=None))
for a in rep['touch_areas']: print(' ', a)
# detail: touches on the face box, on blocked faces, and on skin outside the open chin/jaw zone
Nn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); Nn /= np.linalg.norm(Nn, axis=1)[:, None] + 1e-30
jaw = (C[:, 2] < 93) & (Nn[:, 2] < -0.3) & (L == 0)
odd = (face | block[fi] | (skin & ~jaw[fi]))
q = c[odd]; it_ = P[hit][odd, 3] if len(P) else []
k2 = np.round(q / 2).astype(int); u2, inv2, cnt2 = np.unique(k2, axis=0, return_inverse=True, return_counts=True)
print('touches on face box / blocked / skin outside the chin-jaw zone:', int(odd.sum()))
for k in np.argsort(-cnt2)[:20]:
    sel = inv2.ravel() == k
    print('   at', (u2[k] * 2).tolist(), 'points', int(cnt2[k]), 'labels', np.unique(L[fi][odd][sel]).tolist(),
          'face_box', int(face[odd][sel].sum()), 'blocked', int(block[fi][odd][sel].sum()), 'interface', int(np.sum(it_[sel])))
