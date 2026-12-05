import sys, time, numpy as np
sys.path.insert(0, '.')
import r6, crop, csmooth
sig = float(sys.argv[1]); out = sys.argv[2]
d = r6.load('../color_r6/out/groom.npz')
t = time.time()
def fn(sub):
    cen = sub['v'][sub['f']].mean(1)
    may = (cen[:, 2] > 99.5) & (cen[:, 2] < 125)
    sel = lambda c: c['length'] > 20 and c['P'][:, 2].max() > 111
    s2, info = csmooth.smooth_line(sub, may, r6.BLACK, r6.SKIN, sigma=sig, select=sel, name='hairline')
    print(info['chains'])
    return s2
d, dt = crop.on_crop(d, (28, -5, 110), 18.0, fn)
import os; os.makedirs(out, exist_ok=True)
r6.save(out + '/groom.npz', d); print('total', time.time() - t)
