"""dev: run one g8_spots function on a crop and render a before/after sheet.
usage: dev_spot.py PART FN x,y,z crop_r look_half yaws [k=v ...]"""
import sys, time
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import numpy as np
import g8_spots as S
from wb import crop_of, show
a = sys.argv
part, fn = a[1], a[2]; c = tuple(float(t) for t in a[3].split(',')); r = float(a[4]); lh = float(a[5])
yaws = tuple(float(t) for t in a[6].split(','))
kw = {k: float(v) for k, v in (t.split('=') for t in a[7:])}
sub = crop_of(part, c, r)
t = time.time()
s2, info = getattr(S, fn)(sub, **kw)
print(fn, info, 'sec', round(time.time() - t, 1))
np.savez(f'work/{fn}_out.npz', **s2)
show(f'work/{fn}_sheet.jpg', sub, s2, c, lh, yaws=yaws, W=360)
