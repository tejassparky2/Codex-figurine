import sys, time
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import numpy as np
import g8_moustache as G
from wb import crop_of, show
sub = crop_of('groom', (27.0, -18.0, 94.5), 16.0)
t = time.time()
pr = G.make_map(sub)
M, roi, info = G.design(pr, sub['l'], dbg='work/g6e_design.jpg', **dict(a.split('=') for a in sys.argv[1:]) and {k: float(v) for k, v in (a.split('=') for a in sys.argv[1:])})
print('design s', round(time.time() - t, 1))
