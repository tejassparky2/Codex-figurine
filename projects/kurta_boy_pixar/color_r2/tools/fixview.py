"""Owner-circle views (r2): each area, grey clay + lit per model, at yaws.
usage: fixview.py OUT.jpg A.npz[,B.npz] --yaws 0,35,-35 [--grey]   areas are fixed below (kurta boy r2 circles)"""
import sys, argparse
import numpy as np
sys.path.insert(0, r'C:\Users\tejas\Documents\figurines\projects\couple_green_saree\color_r1')
import rv
HEX = ['#DEA485', '#141416', '#F4F4F4', '#4C2C21', '#FF00FF', '#00FFFF', '#B9B9B9']
AREAS = {'fringe': ((-1.0, -21.0, 125.5), 11.0, 8), 'fringe_R': ((-8.0, -21.0, 126.0), 5.5, 8), 'fringe_L': ((6.0, -22.0, 127.0), 5.5, 8),
         'temple_R': ((-19.5, -14.0, 114.0), 5.0, 0), 'hand_R': ((-11.0, -6.0, 45.0), 5.0, 0),
         'hand_L': ((16.0, -3.0, 45.0), 5.0, 0)}
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('models')
ap.add_argument('--yaws', default='0,35,-35'); ap.add_argument('--grey', action='store_true')
ap.add_argument('--areas', default=','.join(AREAS)); ap.add_argument('--px', type=int, default=440)
a = ap.parse_args()
Y0 = 6.7
looks = []
for m in a.models.split(','):
    z = np.load(m); looks.append((m.split('/')[-1].split('\\')[-1].replace('.npz', ''),
                                  rv.Look(z['v'].astype(np.float32), z['f'].astype(np.int64), z['l'].astype(np.int16), HEX)))
t = []; ncol = 0
for name in a.areas.split(','):
    c, hh, el = AREAS[name]; row = []
    for yw in (float(y) for y in a.yaws.split(',')):
        if a.grey:
            im, _ = looks[0][1].shot(np.array(c), hh, Y0 + yw, el, a.px, mode='grey'); row.append(rv.label(im, f'{name} clay y{yw:+.0f}'))
        for tag, lk in looks:
            im, _ = lk.shot(np.array(c), hh, Y0 + yw, el, a.px, mode='lit')
            row.append(rv.label(im, f'{name} {tag} y{yw:+.0f} {a.px / (2 * hh):.0f}px/mm'))
    ncol = len(row); t += row
rv.grid(t, ncol).convert('RGB').save(a.out, quality=90)
print('ok', a.out)
