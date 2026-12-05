"""test one spot: python work/t_spot.py IN_DIR OUT_DIR part 'python-dict spec' [render spots...]
spec: c, half, ppm, yaws, elev, er, sm, vote, speck, a, o, s3d, cs=(centre, r, sigma) csmooth in a ball after"""
import sys, time, os, shutil, numpy as np
sys.path.insert(0, '.')
import r6, crop, csmooth
from s_hair import run as run_spot
ind, outd, part, spec = sys.argv[1], sys.argv[2], sys.argv[3], eval(sys.argv[4])
os.makedirs(outd, exist_ok=True)
other = 'groom' if part == 'bride' else 'bride'
if not os.path.exists(f'{outd}/{other}.npz'):
    shutil.copy(f'{ind}/{other}.npz', f'{outd}/{other}.npz')
d = r6.load(f'{ind}/{part}.npz'); t = time.time()
def fn(sub):
    if spec.get('yaws') is not None:
        sub, rep = run_spot(sub, 'T', dict(dict(elev=0, er=0.2, sm=0.1), **spec), 'work')
    if spec.get('cs'):
        c, r, sg = spec['cs']
        cen = sub['v'][sub['f']].mean(1)
        reg = r6.ball(sub['v'], sub['f'], c, r, cen)
        fixed = r6.design_fixed(sub['v'], sub['f'], sub['protect'], grow=0.15, cen=cen)
        sub, info = csmooth.smooth_line(sub, reg, spec.get('a', r6.BLACK), spec.get('o', [r6.SKIN])[0], sigma=sg,
                                        select=lambda ch: ch['length'] > 1.0, name='cs', fixed=fixed,
                                        speck=spec.get('cspeck', 0.05))
    return sub
R = spec.get('crop', 1.6 * spec['half'] + 3)
d, _ = crop.on_crop(d, spec['c'], R, fn)
r6.save(f'{outd}/{part}.npz', d); print('spot', time.time() - t, 's')
