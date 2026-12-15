"""Spot sheet (worker check): grey + lit close-ups of points, camera looking at each point from outside the body axis.
usage: spots.py IN.npz OUT.jpg x,y,z[,halfmm[,elev]] ..."""
import sys, math
import numpy as np
sys.path.insert(0, r'C:\Users\tejas\Documents\figurines\projects\couple_green_saree\color_r1')
import rv
HEX = ['#DEA485', '#141416', '#F4F4F4', '#4C2C21', '#FF00FF', '#00FFFF', '#B9B9B9']
z = np.load(sys.argv[1]); lk = rv.Look(z['v'].astype(np.float32), z['f'].astype(np.int64), z['l'].astype(np.int16), HEX)
t = []
for s in sys.argv[3:]:
    p = [float(q) for q in s.split(',')]; c = np.array(p[:3]); hh = p[3] if len(p) > 3 else 3.0; el = p[4] if len(p) > 4 else 0
    yaw = math.degrees(math.atan2(-c[0], -(c[1] - 0.0)))
    for md in ('grey', 'lit'):
        im, _ = lk.shot(c, hh, yaw, el, 420, mode=md); t.append(rv.label(im, f'{md} {s}'))
rv.grid(t, 6).convert('RGB').save(sys.argv[2], quality=90)
