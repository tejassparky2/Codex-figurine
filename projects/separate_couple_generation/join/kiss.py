"""Set the kiss: lips on her forehead below the matha-patti chain, nose above it
in her hair -- the arrangement in the client art.

v3 had it the other way: his NOSE met her forehead at the chain and his lips
hung ~2 mm short below it. Easing his head back (the first attempt) made that
worse. The fix is relative height: her head ~1.5 mm lower against his. That is
done by scaling the bride about her own footprint -- a ~1% change nobody can
see -- rather than by stretching his neck or compressing hers (v3 had already
lowered her head 2.5 mm through the neck).

kiss.py <bride_scale> <groom_head_back_mm>
"""
from pathlib import Path
import sys, json
import numpy as np
J = Path(__file__).resolve().parent
S_B = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
BACK = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
TAG = sys.argv[3] if len(sys.argv) > 3 else '_k'
lm = json.loads((J/'landmarks.json').read_text()); fg = np.array(lm['groom_facing'])
g = dict(np.load(J/'groom_r.npz')); v = g['v'].copy()
u = np.clip((v[:,2] - 110.0)/10.0, 0, 1); w = u*u*(3 - 2*u)
v -= np.outer(w, fg*BACK); g['v'] = v
b = dict(np.load(J/'bride_r.npz')); bv = b['v'].copy()
foot = bv[bv[:,2] < 1.0]; c0 = np.array([*(foot[:,:2].min(0)+foot[:,:2].max(0))/2, 0.0])
bv = (bv - c0)*S_B + c0; b['v'] = bv
np.savez_compressed(J/('groom%s.npz' % TAG), **g); np.savez_compressed(J/('bride%s.npz' % TAG), **b)
print('bride x%.4f about footprint centre %s (height %.2f mm); groom head back %.2f mm'
      % (S_B, np.round(c0,2), bv[:,2].max(), BACK))
json.dump({'bride_scale': S_B, 'bride_scale_centre': c0.tolist(), 'groom_head_back_mm': BACK,
           'groom_back_direction': (-fg).tolist(), 'blend_z': [110, 120]}, open(J/('kiss%s.json' % TAG),'w'), indent=2)
