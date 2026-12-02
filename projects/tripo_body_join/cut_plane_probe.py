"""For a union to be seamless both caps must be buried inside the other solid.
Measure that directly for candidate cut heights, per figure."""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
a = np.load(JOB/'aligned.npz')
tv, tf = a['tripo_v'], a['tripo_f']
bv, bf = a['body_v'], a['body_f']

def surf(v, f):
    tri = v[f]; n = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
    ln = np.linalg.norm(n, axis=1); k = ln > 1e-12
    return tri[k].mean(1), n[k]/ln[k,None]

bcen, bnor = surf(bv, bf); btree = cKDTree(bcen)
tcen, tnor = surf(tv, tf); ttree = cKDTree(tcen)

def signed(P, tree, cen, nor):
    d, i = tree.query(P)
    return ((P - cen[i])*nor[i]).sum(1)

tp = tv[:,2] + .35*tv[:,0]
bp = bv[:,2] + .35*bv[:,0]
split = 2.53
print('BUST rim at plane p -> how deep inside the BODY is it?')
print('  (want strongly negative: rim buried.  positive = exposed ledge)')
for p0 in (98, 100, 102, 104, 106, 108):
    m = np.abs(tp - p0) < 0.6
    if m.sum() < 200: continue
    s = signed(tv[m], btree, bcen, bnor)
    x = tv[m][:,0]
    for nm, sel in (('bride', x < split), ('groom', x >= split)):
        ss = s[sel]
        if len(ss) < 50: continue
        print('   p=%3d %-6s n=%5d  exposed(>0) %5.1f%%  median %+.2f  p95 %+.2f  max %+.2f'
              % (p0, nm, len(ss), 100*(ss>0).mean(), np.median(ss),
                 np.quantile(ss,.95), ss.max()))

print('\nBODY cap at plane p -> how deep inside the BUST is it?')
for p0 in (108, 110, 112, 114, 116):
    m = np.abs(bp - p0) < 0.6
    if m.sum() < 200: continue
    s = signed(bv[m], ttree, tcen, tnor)
    x = bv[m][:,0]
    for nm, sel in (('bride', x < split), ('groom', x >= split)):
        ss = s[sel]
        if len(ss) < 50: continue
        print('   p=%3d %-6s n=%5d  exposed(>0) %5.1f%%  median %+.2f  p95 %+.2f  max %+.2f'
              % (p0, nm, len(ss), 100*(ss>0).mean(), np.median(ss),
                 np.quantile(ss,.95), ss.max()))
