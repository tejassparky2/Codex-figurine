"""Prepare the two inputs: v2 multi-view couple as the BODY, v1 bust as the HEADS.

Both carry their own texture, which matters. In the previous build the body had
fixed six-slot labels while the heads came from texture, so the two disagreed at
the cut and the seam showed as a hard colour break. Here both sides are texture,
so colour can be derived the same way above and below the join.
"""
from pathlib import Path
import sys, json
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
from glbread import load_colored

def weld(v, f, col):
    for nd in (6, 5, 4):
        key = np.round(v, nd)
        u, inv = np.unique(key, axis=0, return_inverse=True)
        ff = inv[f]
        ff = ff[(ff[:,0]!=ff[:,1]) & (ff[:,1]!=ff[:,2]) & (ff[:,0]!=ff[:,2])]
        E = np.sort(np.vstack([ff[:,[0,1]], ff[:,[1,2]], ff[:,[2,0]]]), axis=1)
        _, c = np.unique(E, axis=0, return_counts=True)
        ob, nm = int((c==1).sum()), int((c>2).sum())
        n = np.bincount(inv, minlength=len(u)).astype(float)
        acc = np.zeros((len(u),3)); np.add.at(acc, inv, col); vc = acc/n[:,None]
        pac = np.zeros((len(u),3)); np.add.at(pac, inv, v); vv = pac/n[:,None]
        print('   round %d: %d verts %d faces  open %d  non-manifold %d' % (nd, len(u), len(ff), ob, nm))
        if ob == 0 and nm == 0:
            return vv, ff, vc, ob, nm
    return vv, ff, vc, ob, nm            # best effort; repair handles the rest

out = {}
for tag, src in (('body', JOB.parent/'tripo_body_join/regen/v2/couple.glb'),
                 ('head', JOB.parent/'tripo_body_join/regen/v1/bust.glb')):
    v, f, col = load_colored(src)[:3]
    v = np.asarray(v, float); f = np.asarray(f, int); col = np.asarray(col, float)
    if col.max() <= 1.001: col *= 255.0
    print('%s: %s  %d verts %d faces' % (tag, src.name, len(v), len(f)))
    vv, ff, vc, ob, nm = weld(v, f, col)
    R = np.array([[1,0,0],[0,0,-1],[0,1,0]], float)     # Tripo is Y-up
    assert abs(np.linalg.det(R) - 1) < 1e-9
    w = vv @ R.T
    out[tag] = dict(v=w, f=ff, c=vc, open=ob, nm=nm)
    print('   extents %s mm-ratio  (open %d, non-manifold %d)' % (np.round(np.ptp(w,axis=0),3), ob, nm))

b = out['body']
s = 150.0/np.ptp(b['v'][:,2])
b['v'] = b['v']*s
b['v'][:,2] -= b['v'][:,2].min()
b['v'][:,:2] -= (b['v'][:,:2].min(0) + b['v'][:,:2].max(0))/2
print('\nbody at 150 mm: %.2f x %.2f x %.2f' % tuple(np.ptp(b['v'], axis=0)))
np.savez_compressed(JOB/'body.npz', v=b['v'], f=b['f'], c=b['c'])
np.savez_compressed(JOB/'head_raw.npz', v=out['head']['v'], f=out['head']['f'], c=out['head']['c'])
(JOB/'prep.json').write_text(json.dumps({'body_open': b['open'], 'body_nonmanifold': b['nm'],
    'head_open': out['head']['open'], 'head_nonmanifold': out['head']['nm'],
    'body_mm': np.ptp(b['v'],axis=0).tolist()}, indent=2))
print('saved body.npz and head_raw.npz')
