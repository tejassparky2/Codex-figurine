import sys, os, shutil, numpy as np
sys.path.insert(0, '.')
import r6, crop, unblot
ind, out = sys.argv[1], sys.argv[2]; thr = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
os.makedirs(out, exist_ok=True); shutil.copy(ind + '/groom.npz', out + '/groom.npz')
d = r6.load(ind + '/bride.npz')
C = (-13.6, -16.8, 96.9); N = (0.15, -0.9, 0.4)
def fn(sub):
    s2, info = unblot.unblot(sub, C, N, seed=(-12.895, -16.888, 98.076), blot=(-14.25, -16.55, 97.4), frm=1, to=0,
                             thr=thr, r_win=1.0, dbg='work/unblot_lobe.jpg', name='lobe')
    return s2
d, _ = crop.on_crop(d, C, 5.0, fn)
r6.save(out + '/bride.npz', d)
