import sys, os, shutil, numpy as np
sys.path.insert(0, '.')
import r6, crop, taper
ind, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
sig = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3; rw = float(sys.argv[4]) if len(sys.argv) > 4 else 0.9
shutil.copy(ind + '/groom.npz', out + '/groom.npz')
d = r6.load(ind + '/bride.npz')
C = np.array([-8.36, -14.96, 92.58])
def fn(sub, log=print):
    s2, info = taper.taper(sub, C, r_win=rw, sigma=sig, dbg='work/b2_taper.jpg', name='bride-2 lash end')
    V, F = s2['v'], s2['f']; c = V[F].mean(1)
    reg = np.linalg.norm(c - np.array([-8.6, -14.6, 92.3]), axis=1) < 2.2
    s2 = dict(s2); s2['l'] = r6.clean_specks(V, F, s2['l'], reg, [r6.BLACK, r6.SKIN], 0.03, keep=s2['cap'], log=log)
    return s2
d, _ = crop.on_crop(d, C, 4.0, fn)
r6.save(out + '/bride.npz', d)
