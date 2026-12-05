import sys, time, os, numpy as np
sys.path.insert(0, '.')
import r6, crop, csmooth
sig, out = float(sys.argv[1]), sys.argv[2]
d = r6.load('../color_r6/out/bride.npz')
t = time.time()
def fh(sub):
    cen = sub['v'][sub['f']].mean(1)
    reg = (cen[:, 2] > 70) & (cen[:, 2] < 125)
    fixed = r6.design_fixed(sub['v'], sub['f'], sub['protect'], grow=0.15, cen=cen)
    L = r6.clean_specks(sub['v'], sub['f'], sub['l'], reg, [r6.BLACK, r6.SKIN], 0.3, keep=fixed | sub['cap'])
    sub = dict(sub); sub['l'] = L
    s2, info = csmooth.smooth_line(sub, reg, r6.BLACK, r6.SKIN, sigma=sig, select=lambda c: c['length'] > 2.0,
                                   name='bride hair', fixed=fixed)
    for c in info.get('chains', []): print('   ', c)
    return s2
d, _ = crop.on_crop(d, (-8, -4, 92), 25.0, fh)
os.makedirs(out, exist_ok=True)
r6.save(out + '/bride.npz', d); print('total', time.time() - t)
