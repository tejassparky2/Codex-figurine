"""Build both figures in one world frame from their key-image fits.

World (mm): +X = key image right, +Z up (floor at 0), Y depth. Heights are the
key's measured heights; X/Z placement is the silhouette fit; depth: each
figure centred on Y = 0 (side view, both faces in one plane -- refined later at
the kiss).
"""
import json, math
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
def rot(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1.0]])
for fig in ('bride', 'groom'):
    P = json.load(open(H/('place_%s_final.json' % fig)))
    d = dict(np.load(H/P['npz'])); v = d['v'] @ rot(P['yaw']).T
    v = v*(P['size0']/np.ptp(v[:,2]))
    ppm, s = P['ppm'], P['s']
    x_img = (v[:,0]*ppm - P['x0'])*s + P['tx']
    y_img = ((-v[:,2]*ppm) - P['y0'])*s + P['ty']
    w = np.empty_like(v)
    w[:,0] = x_img/ppm; w[:,2] = (P['floor'] - y_img)/ppm; w[:,1] = v[:,1] - (v[:,1].min() + v[:,1].max())/2
    d['v'] = w
    np.savez_compressed(H/('%s_placed.npz' % fig), **d)
    print('%s: x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f mm' % (fig, w[:,0].min(), w[:,0].max(), w[:,1].min(), w[:,1].max(), w[:,2].min(), w[:,2].max()))
