"""Weld the bust before it goes anywhere near Blender.

The GLB stores 429,390 vertices for 818,262 faces because it splits them at UV
seams.  Loaded as indexed geometry that is a shattered surface -- 39,958
boundary edges -- and every bisect/fill downstream inherits the damage.  Welding
by position restores the 0-open-edge, 0-non-manifold, single-body mesh that the
free pre-check reported.  Colour is averaged over the merged vertices.
"""
from pathlib import Path
import numpy as np
JOB = Path(__file__).resolve().parent
a = np.load(JOB/'aligned.npz')
v, f, c = a['tripo_v'].astype(float), a['tripo_f'].astype(np.int64), a['tripo_c'].astype(float)
print('as stored: %d verts  %d faces' % (len(v), len(f)))

for nd in (5, 4, 3):
    key = np.round(v, nd)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    ff = inv[f]
    ff = ff[(ff[:,0]!=ff[:,1]) & (ff[:,1]!=ff[:,2]) & (ff[:,0]!=ff[:,2])]
    E = np.sort(np.vstack([ff[:,[0,1]], ff[:,[1,2]], ff[:,[2,0]]]), axis=1)
    _, cnt = np.unique(E, axis=0, return_counts=True)
    ob, nm = int((cnt==1).sum()), int((cnt>2).sum())
    print('  round %d: %d verts  %d faces  open %d  non-manifold %d' % (nd, len(uniq), len(ff), ob, nm))
    if ob == 0 and nm == 0:
        acc = np.zeros((len(uniq),3)); n = np.zeros(len(uniq))
        np.add.at(acc, inv, c); np.add.at(n, inv, 1.0)
        vc = acc / n[:,None]
        # exact mean position of each merged group, not the rounded key
        pacc = np.zeros((len(uniq),3)); np.add.at(pacc, inv, v)
        vv = pacc / n[:,None]
        np.savez_compressed(JOB/'aligned.npz', tripo_v=vv, tripo_f=ff, tripo_c=vc,
                            body_v=a['body_v'], body_f=a['body_f'], body_labels=a['body_labels'])
        print('welded and saved at round %d' % nd)
        break
else:
    raise SystemExit('could not weld to a closed surface')
