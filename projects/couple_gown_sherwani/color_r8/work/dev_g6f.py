import sys, time
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import numpy as np
import g8_moustache as G
from wb import crop_of, show, ovl
kw = {k: float(v) for k, v in (a.split('=') for a in sys.argv[2:])}
tag = sys.argv[1]
sub = crop_of('groom', (27.0, -18.0, 94.5), 16.0)
t = time.time()
s2, info = G.run(sub, dbg=f'work/g6_{tag}_design.jpg', **kw)
print('run s', round(time.time() - t, 1))
show(f'work/g6_{tag}_sheet.jpg', sub, s2, (27.0, -18.0, 95.0), 7.5, yaws=(20, 0, -35, 35, -60, 60), W=320)
ovl(f'work/g6_{tag}_ovl.jpg', s2, (27.0, -18.0, 95.3), 4.5, yaws=(20, 0), W=600)
np.savez(f'work/g6_{tag}.npz', **s2)
