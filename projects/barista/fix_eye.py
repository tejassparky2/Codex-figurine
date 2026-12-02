"""Copy the good eye's paint onto the other eye (user, 2026-11-17: "fix the left eye, make it same as right eye").

The figure's right eye (image-left from the front) had its iris pushed into the inner corner, with white only
at the outer corner. The other eye reads correctly: white both sides, iris centred, lash line on top.
Each eye's opening (white + dark faces between the lids) is parameterised by t = across (0..1 in x) and
s = up (0..1 between the opening's bottom and top at that x). Every face in the bad eye takes the label of the
nearest good-eye face in (t, s). Same t, not mirrored: both irises look the same way.
Writes labels.npy in place (backup labels_before_eyefix.npy); re-run black.py afterwards.
"""
import sys, numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
d = np.load(JOB/'mesh_tripo_fixed.npz'); v, f = d['v'], d['f']
lab = np.load(JOB/'labels.npy')
if not (JOB/'labels_before_eyefix.npy').exists(): np.save(JOB/'labels_before_eyefix.npy', lab)
lab = np.load(JOB/'labels_before_eyefix.npy').copy()
cen = v[f].mean(1)
fn = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]); fn /= np.linalg.norm(fn, axis=1)[:,None]+1e-12
sock = np.isin(lab, [0, 1]) & (fn[:,1] < 0.2) & (cen[:,2] > 128) & (cen[:,2] < 134) & (np.abs(cen[:,0]) < 9) & (cen[:,1] < 0)
def param(m):
    x, z = cen[m,0], cen[m,2]; x0, x1 = x.min(), x.max(); t = (x-x0)/(x1-x0)
    b = np.minimum((t*24).astype(int), 23); top = np.full(24, -1e9); bot = np.full(24, 1e9)
    np.maximum.at(top, b, z); np.minimum.at(bot, b, z)
    s = (z - bot[b]) / np.maximum(top[b]-bot[b], 1e-6)
    return np.c_[t, 0.5*s]           # vertical weighted less: openings differ in height
bad, good = np.nonzero(sock & (cen[:,0] < 1))[0], np.nonzero(sock & (cen[:,0] >= 1))[0]
_, j = cKDTree(param(good)).query(param(bad))
new = lab[good][j]
print('bad eye: %d faces; white %d -> %d, dark %d -> %d' % (len(bad), (lab[bad]==0).sum(), (new==0).sum(), (lab[bad]==1).sum(), (new==1).sum()))
lab[bad] = new
# tidy the transferred pattern: 3 passes of neighbour majority (white/dark) inside the bad eye only
badset = set(bad.tolist())
vf = {}
for fi in bad:
    for vi in f[fi]: vf.setdefault(int(vi), []).append(int(fi))
nbr = {fi: set(g for vi in f[fi] for g in vf[int(vi)] if g != fi) for fi in bad}
for _ in range(3):
    upd = {}
    for fi in bad:
        nb = [lab[g] for g in nbr[fi]]
        if len(nb) >= 3:
            w = sum(1 for x in nb if x == 0); k = 0 if w > len(nb)/2 else 1
            if k != lab[fi] and max(w, len(nb)-w) >= 0.7*len(nb): upd[fi] = k
    for fi, k in upd.items(): lab[fi] = k
# sclera: the good eye's iris spans t 0.26-0.67 across its opening (measured on the front render);
# outside that band everything below the lash line (top 20% of the opening) is white
P = param(bad); tb, sb = P[:,0], 2*P[:,1]
lab[bad[((tb < 0.26) | (tb > 0.67)) & (sb < 0.8)]] = 0
# inner corner (by the nose): Tripo painted ~40 faces there in the hair colour. Silver is hair, so in the
# black-hair files they printed as a black blob in the eye (user, 2026-11-17, circled from the 3/4 hero view).
# Every silver face inside this eye's opening box -> white eyeball. Then the underside of the upper lid there
# (faces looking down, fn_z < -0.4, upper half of the opening) -> dark brown, continuing the lash line;
# before, they showed as a thin white line along the lid.
sb_ = bad; lo = cen[sb_].min(0)-0.4; hi = cen[sb_].max(0)+0.4
inbox = np.all((cen >= lo) & (cen <= hi), 1)
sil = np.nonzero(inbox & (lab == 5))[0]; lab[sil] = 0
x0b, x1b = cen[bad,0].min(), cen[bad,0].max()
cand = np.nonzero(inbox & np.isin(lab, [0, 1]))[0]
tc = (cen[cand,0]-x0b)/(x1b-x0b)
zmid = np.interp(tc, np.linspace(0,1,24), np.array([np.median(cen[bad][np.abs(P[:,0]-q) < 0.05, 2]) if (np.abs(P[:,0]-q) < 0.05).any() else np.nan for q in np.linspace(0,1,24)]))
lid = cand[(fn[cand,2] < -0.4) & (cen[cand,2] > zmid) & (tc > 0.6)]
lab[lid] = 1
print('inner corner: %d silver faces -> white, %d lid-underside faces -> dark brown' % (len(sil), len(lid)))
print('after smoothing: white %d, dark %d' % ((lab[bad]==0).sum(), (lab[bad]==1).sum()))
np.save(JOB/'labels.npy', lab)
