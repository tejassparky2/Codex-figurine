"""Register the Meshy bust onto the Tripo one, then render both faces at the
SAME scale they would have in the 150 mm couple -- which is the only fair test.
Rendering a bust at its own 150 mm makes every face look better than it is."""
from pathlib import Path
import sys, numpy as np
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[3]; JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf

def similarity(src, dst):
    a,b = src.mean(0), dst.mean(0); X,Y = src-a, dst-b
    U,S,Vt = np.linalg.svd(X.T@Y); R = Vt.T@U.T
    if np.linalg.det(R) < 0: Vt[-1]*=-1; R = Vt.T@U.T
    s = np.trace((X@R.T).T@Y)/np.sum(X*X)
    return s, R, b - s*(a@R.T)

tri_a = np.load(ROOT/'projects/tripo_body_join/regen/v1/aligned.npz')
tv, tf = tri_a['tripo_v'], tri_a['tripo_f']
me = np.load(JOB/'meshy/mesh.npz'); mv, mf = me['v'].astype(float), me['f']
print('tripo %d verts (z %.1f..%.1f) | meshy %d verts raw bbox %s'
      % (len(tv), tv[:,2].min(), tv[:,2].max(), len(mv), np.round(np.ptp(mv,axis=0),1)))

rng = np.random.default_rng(11)
th = tv[tv[:,2] > tv[:,2].min() + 0.55*np.ptp(tv[:,2])]
tgt = th[rng.choice(len(th), min(140000,len(th)), replace=False)]
tree = cKDTree(tgt)
best = None
for axname, M in (('Yup', np.array([[1,0,0],[0,0,-1],[0,1,0]], float)),
                  ('Zup', np.eye(3))):
    base = mv @ M.T
    bh = base[base[:,2] > base[:,2].min() + 0.55*np.ptp(base[:,2])]
    for yaw in (0, 180):
        R0 = np.diag([-1.,-1.,1.]) if yaw else np.eye(3)
        s0 = np.ptp(th[:,2])/np.ptp(bh[:,2])
        src = bh @ R0.T
        t0 = th.mean(0) - s0*src.mean(0)
        p = src[rng.choice(len(src), min(25000,len(src)), replace=False)]
        s,R,t = s0, np.eye(3), t0
        for i in range(60):
            d,j = tree.query(s*(p@R.T)+t)
            keep = d < np.quantile(d,0.78)
            ns,nR,nt = similarity(p[keep], tgt[j[keep]])
            if not (s0*0.6 < ns < s0*1.7): break
            s,R,t = ns,nR,nt
        d,_ = tree.query(s*(p@R.T)+t)
        score = float(np.mean(np.sort(d)[:int(.78*len(d))]))
        print('  %s yaw%3d -> trimmed %.3f mm' % (axname, yaw, score))
        if best is None or score < best[0]:
            best = (score, s*((base@R0.T)@R.T)+t, '%s/yaw%d' % (axname, yaw))
score, maligned, how = best
print('chosen: %s   trimmed %.3f mm   z %.1f..%.1f' % (how, score, maligned[:,2].min(), maligned[:,2].max()))
np.savez_compressed(JOB/'meshy/aligned.npz', v=maligned, f=mf)

for tag, vv, ffx in (('tripo', tv, tf), ('meshy', maligned, mf)):
    mesh3mf.write_colorgroup_3mf(JOB/('cmp_%s.3mf' % tag), vv, ffx,
                                 np.zeros(len(ffx), np.int32), ['#C8C8C8'])
print('wrote cmp_tripo.3mf and cmp_meshy.3mf in matched body coordinates')
