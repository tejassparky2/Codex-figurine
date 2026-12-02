"""Weld each exported figure by position and report topology.

The export is split at UV seams, as every GLB is: by index it is a shattered
surface. Welding by exact position first is the step every join on this
project has needed (weld before CSG).
"""
from pathlib import Path
import sys, json
import numpy as np
ROOT = Path(__file__).resolve().parents[3]; J = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import meshutil
rep = {}
for who in ('groom', 'bride'):
    d = np.load(J/('%s_v3.npz' % who)); v, f, c = d['v'], d['f'], d['c']
    u, inv = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    inv = inv.ravel()
    ff = inv[f]; ff = ff[(ff[:,0]!=ff[:,1]) & (ff[:,1]!=ff[:,2]) & (ff[:,0]!=ff[:,2])]
    n = np.bincount(inv, minlength=len(u)).astype(float)
    vv = np.zeros((len(u),3)); np.add.at(vv, inv, v); vv /= n[:,None]
    vc = np.zeros((len(u),3)); np.add.at(vc, inv, c); vc /= n[:,None]
    r = meshutil.topology_report(vv, ff)
    print('%s: %d -> %d verts, %d faces  %s' % (who, len(v), len(vv), len(ff), r), flush=True)
    print('   bbox %s  z %.2f..%.2f' % (np.round(np.ptp(vv,axis=0),2), vv[:,2].min(), vv[:,2].max()), flush=True)
    np.savez_compressed(J/('%s_w.npz' % who), v=vv, f=ff, c=vc)
    rep[who] = r
(J/'weld.json').write_text(json.dumps(rep, indent=2, default=int))
