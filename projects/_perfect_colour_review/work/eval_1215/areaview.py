"""eval_1215: lit close-ups (filament colours) of named areas, one column per model, same lens (rv.Look, as kurta r2 fixview).
usage: areaview.py OUT.jpg A.npz,B.npz --hex "#..,#.." --area name=x,y,z,halfwidth_mm,elev[,yaw] ... [--ppm 60] [--yaws 0,35]
       --yaw0: the model's front yaw offset (kurta 6.7)"""
import sys, argparse
import numpy as np
sys.path.insert(0, r'C:\Users\tejas\Documents\figurines\projects\couple_green_saree\color_r1')
import rv
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('models'); ap.add_argument('--hex', required=True)
ap.add_argument('--area', nargs='+', required=True); ap.add_argument('--ppm', type=float, default=60); ap.add_argument('--yaws', default='0')
ap.add_argument('--yaw0', type=float, default=0.0); ap.add_argument('--grey', action='store_true')
a = ap.parse_args()
HEX = a.hex.split(',') + ['#FF00FF', '#00FFFF', '#B9B9B9']
looks = []
for m in a.models.split(','):
    z = np.load(m)
    looks.append((m.replace('\\', '/').split('/')[-1].replace('.npz', ''),
                  rv.Look(z['v'].astype(np.float32), z['f'].astype(np.int64), z['l'].astype(np.int16), HEX)))
t = []; ncol = 0
for s in a.area:
    name, vals = s.split('=', 1); q = [float(x) for x in vals.split(',')]
    c, hh, el = np.array(q[:3]), q[3], q[4]
    yaws = [q[5]] if len(q) > 5 else [float(y) for y in a.yaws.split(',')]
    px = int(round(2 * hh * a.ppm)); row = []
    for yw in yaws:
        if a.grey:
            im, _ = looks[0][1].shot(c, hh, a.yaw0 + yw, el, px, mode='grey'); row.append(rv.label(im, f'{name} clay y{yw:+.0f}'))
        for tag, lk in looks:
            im, _ = lk.shot(c, hh, a.yaw0 + yw, el, px, mode='lit')
            row.append(rv.label(im, f'{name} {tag} y{yw:+.0f} {a.ppm:.0f}px/mm'))
    ncol = max(ncol, len(row)); t += row
rv.grid(t, ncol).convert('RGB').save(a.out, quality=90)
print('ok', a.out)
