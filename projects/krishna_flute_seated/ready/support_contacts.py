"""krishna READY: where do the slicer's supports touch the model?  (copy of projects/kurta_boy_pixar/ready_up/
support_contacts.py with Krishna's regions: face front from the head frame, 6 labels, blocked classes from
block_paint.py).  Parses plate_1.gcode (;TYPE:Support / Support interface extrusion moves), maps them to the model frame
(READY item transform + object offset) and, for every support point within TOUCH mm of the surface, reports the
touched face's class.
usage: support_contacts.py READY.3mf plate_1.gcode model.npz block.npy OUT.json"""
import re, sys, json, zipfile
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r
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
hit = np.isfinite(d); fi = i[hit]; c = C[fi]
a, b, h = r.abh(c)
face = (np.abs(a) < 19) & (b > -34) & (b < 13) & (h > -12)          # whole face front incl. beard and chin (block_paint)
Nn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); Nn /= np.linalg.norm(Nn, axis=1)[:, None] + 1e-30
chin_under = face & (Nn[fi, 2] < -0.6) & (b < -18)                   # left open on purpose (hidden underside of the beard)
face_skin = face & (L[fi] == 0)
names = {0: 'skin', 1: 'black', 2: 'white', 3: 'gold', 4: 'yellow', 5: 'green'}
rep = {'support_points': int(len(P)), 'touching_points': int(hit.sum()),
       'touch_face_front': int((face & ~chin_under).sum()), 'touch_face_skin': int((face_skin & ~chin_under).sum()),
       'touch_chin_underside_open': int(chin_under.sum()), 'touch_skin_any': int((L[fi] == 0).sum()),
       'touch_blocked': int(block[fi].sum()), 'interface_on_blocked': int(P[hit][block[fi], 3].sum()),
       'touch_by_label': {names[k]: int((L[fi] == k).sum()) for k in range(6)}}
key = np.round(c / 4).astype(int); u, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
top = np.argsort(-cnt)[:16]
rep['touch_areas'] = [{'at_mm': (u[k] * 4).tolist(), 'points': int(cnt[k]),
                       'labels': {names[l]: int(((L[fi] == l) & (inv.ravel() == k)).sum()) for l in range(6) if ((L[fi] == l) & (inv.ravel() == k)).any()}} for k in top]
odd = (face & ~chin_under) | block[fi] | (L[fi] == 0)
q = c[odd]; it_ = P[hit][odd, 3]
k2 = np.round(q / 2).astype(int); u2, inv2, cnt2 = np.unique(k2, axis=0, return_inverse=True, return_counts=True)
rep['touch_face_blocked_or_skin_areas'] = []
for k in np.argsort(-cnt2)[:25]:
    sel = inv2.ravel() == k
    rep['touch_face_blocked_or_skin_areas'].append({'at_mm': (u2[k] * 2).tolist(), 'points': int(cnt2[k]), 'labels': np.unique(L[fi][odd][sel]).tolist(),
        'face_front': int((face & ~chin_under)[odd][sel].sum()), 'blocked': int(block[fi][odd][sel].sum()), 'interface': int(np.sum(it_[sel])),
        'normal_z': round(float(Nn[fi][odd][sel][:, 2].mean()), 2)})
np.savez_compressed(out + ".hits.npz", fi=fi, iface=P[hit][:, 3].astype(bool)); json.dump(rep, open(out, "w"), indent=1)
print(json.dumps({k: v for k, v in rep.items() if k not in ('touch_areas', 'touch_face_blocked_or_skin_areas')}))
print('biggest touch areas:'); [print(' ', x) for x in rep['touch_areas']]
print('touches on the face front / blocked / skin:', int(odd.sum())); [print(' ', x) for x in rep['touch_face_blocked_or_skin_areas']]
