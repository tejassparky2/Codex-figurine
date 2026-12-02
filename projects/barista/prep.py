"""Weld, orient, scale and measure both barista candidates (Tripo vs Meshy)."""
from pathlib import Path
import sys, json
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
from glbread import load_colored
from colorspace import srgb_to_lab
import meshutil

HEIGHT = float(sys.argv[2]) if len(sys.argv) > 2 else 150.0
which = sys.argv[1]
src = JOB/'src'/'dl'/(which + '.glb')

v, f, col = load_colored(src)[:3]
v = np.asarray(v, float); f = np.asarray(f, int); col = np.asarray(col, float)
if col.max() <= 1.001: col *= 255.0
print('%s as stored: %d verts %d faces' % (which, len(v), len(f)), flush=True)
key = np.round(v, 5)
u, inv = np.unique(key, axis=0, return_inverse=True)
ff = inv[f]; ff = ff[(ff[:,0]!=ff[:,1]) & (ff[:,1]!=ff[:,2]) & (ff[:,0]!=ff[:,2])]
n = np.bincount(inv, minlength=len(u)).astype(float)
acc = np.zeros((len(u),3)); np.add.at(acc, inv, col); vc = acc/n[:,None]
pac = np.zeros((len(u),3)); np.add.at(pac, inv, v); vv = pac/n[:,None]
R = np.array([[1,0,0],[0,0,-1],[0,1,0]], float)          # Y-up -> Z-up
vv = vv @ R.T
s = HEIGHT/np.ptp(vv[:,2]); vv *= s
vv[:,2] -= vv[:,2].min(); vv[:,:2] -= (vv[:,:2].min(0)+vv[:,:2].max(0))/2
rep = meshutil.topology_report(vv, ff)
print('welded: %d verts %d faces  %s' % (len(vv), len(ff), rep), flush=True)
print('at %.0f mm: %.2f x %.2f x %.2f' % ((HEIGHT,)+tuple(np.ptp(vv, axis=0))), flush=True)
area = meshutil.face_areas(vv, ff)
print('median triangle edge: %.3f mm' % np.sqrt(4*np.median(area)/np.sqrt(3)), flush=True)
np.savez_compressed(JOB/('mesh_%s.npz' % which), v=vv, f=ff, c=vc)

fc = vc[ff].mean(1)
lab = srgb_to_lab(fc)
rng = np.random.default_rng(11); K = 14
C = lab[rng.choice(len(lab), K, replace=False, p=area/area.sum())].copy()
for _ in range(70):
    g = ((lab[:,None,:]-C[None])**2).sum(2).argmin(1)
    for k in range(K):
        m = g == k
        if m.any(): C[k] = (lab[m]*area[m,None]).sum(0)/area[m].sum()
g = ((lab[:,None,:]-C[None])**2).sum(2).argmin(1)
print('\nmeasured tones (area-weighted):', flush=True)
out = []
for k in sorted(range(K), key=lambda k: -area[g==k].sum()):
    m = g == k
    rgb = (fc[m]*area[m,None]).sum(0)/area[m].sum()
    hexs = '#%02X%02X%02X' % (int(rgb[0]),int(rgb[1]),int(rgb[2]))
    pct = 100*area[m].sum()/area.sum()
    print('   %s  L %5.1f a %6.1f b %6.1f   %5.1f%%' % (hexs, C[k,0], C[k,1], C[k,2], pct), flush=True)
    out.append({'hex': hexs, 'lab': C[k].tolist(), 'pct': pct})
(JOB/('prep_%s.json' % which)).write_text(json.dumps(
    {'topology': rep, 'mm': np.ptp(vv,axis=0).tolist(), 'tones': out}, indent=2))
