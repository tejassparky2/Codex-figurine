"""Couple round 4: hidden and grazing faces after the head-camera repaint (apply.py).

Why (gate r4a 26/5 leaks, r4b 24/6): the head camera repaints only faces it sees head-on. Inside the eye, brow, beard
and teeth boxes the faces it does not see (folds under the lids, grooves in the sculpted lash, the sides of brow and
beard relief) kept their round-2 colour: white slivers in the lash, old black under the eye. Reverting grazing faces
to round 2 (r4b) made the beard edge worse. Rule here (RULES 4.7, hidden walls take the colour of their object):
  - TRUSTED = seen by the head camera (id buffer == parent) and facing it (cos >= COS). They keep the design.
  - inside a feature box (expanded by PAD mm, head frame): an untrusted face takes the label of the nearest trusted
    face in the box, if one is within DMAX mm (3-D centroid distance); otherwise it is left as it is.
  - outside the boxes, inside the head window: an untrusted face that apply.py changed goes back to round 2.
usage: fill_hidden.py r4a.npz r2v.npz out.npz [COS=0.45] [PAD=0.8] [DMAX=0.8] [PCOS=0.0; 1 = off]"""
import json, sys, numpy as np
from scipy.spatial import cKDTree
a_p, r2_p, out_p = sys.argv[1:4]
COS = float(sys.argv[4]) if len(sys.argv) > 4 else 0.45
PAD = float(sys.argv[5]) if len(sys.argv) > 5 else 0.8
DMAX = float(sys.argv[6]) if len(sys.argv) > 6 else 0.8
PCOS = float(sys.argv[7]) if len(sys.argv) > 7 else 0.0
PROJ = PCOS < 1.0
z = dict(np.load(a_p)); r2 = np.load(r2_p)['l']
v = z['v'].astype(float); f = z['f']; l = z['l'].astype(np.int64).copy(); par = z['parent'].astype(np.int64)
assert len(r2) == len(l)
D = json.load(open('r4/design.json'))
for name in ('groom', 'bride'):
    fr = json.load(open('r4/%s/frame.json' % name)); o = np.array(fr['origin']); M = np.array(fr['M'])
    X0, X1, Z0, Z1 = fr['win']; PPM = fr['ppm']; ids = np.load('r4/%s/ids.npy' % name); H, W = ids.shape
    q = (v - o) @ M.T + [0, 0, 100.]
    T = q[f]; cen = T.mean(1); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    cos = -n[:, 1] / np.maximum(np.linalg.norm(n, axis=1), 1e-12)
    col = np.floor((cen[:, 0] - X0) * PPM).astype(int); row = np.floor((Z1 - cen[:, 2]) * PPM).astype(int)
    inw = (cen[:, 0] > X0) & (cen[:, 0] < X1) & (cen[:, 2] > Z0) & (cen[:, 2] < Z1) & (row >= 0) & (row < H) & \
        (col >= 0) & (col < W)
    seen = np.zeros(len(f), bool); seen[inw] = ids[row[inw], col[inw]] == par[inw]
    trusted = seen & (cos >= COS)
    d = D[name]
    boxes = list(d['eyes'].values()) + d.get('brows', [])
    for k in ('beard_box',):            # NOT teeth_box: r4c filled hidden faces inside the mouth -> 12 islands on the
        if k in d:                          # teeth edge (wiggle 0.82); there the r4b rule (back to r2) measured 0.27
            boxes.append(d[k])
    inbox = np.zeros(len(f), bool)
    for x0, x1, z0, z1 in boxes:
        inbox |= (cen[:, 0] >= x0 - PAD) & (cen[:, 0] <= x1 + PAD) & (cen[:, 2] >= z0 - PAD) & (cen[:, 2] <= z1 + PAD)
    inbox &= inw
    src = np.where(inbox & trusted)[0]; dst = np.where(inbox & ~trusted)[0]
    dist, j = cKDTree(cen[src]).query(cen[dst], distance_upper_bound=DMAX)
    ok = np.isfinite(dist)
    before = l[dst[ok]].copy(); l[dst[ok]] = l[src[j[ok]]]
    filled = int((before != l[dst[ok]]).sum())
    # eyes and brows (r4c: white slivers inside the upper lash = lid folds whose NEAREST seen face is the eye white):
    # a hidden face that still looks forward (cos > PCOS) takes the DESIGN at its front-view position, i.e. what the
    # owner sees in front of it (the lash over a fold under the lid).
    if PROJ:
        eb = np.zeros(len(f), bool)
        for x0, x1, z0, z1 in list(d['eyes'].values()) + d.get('brows', []):
            eb |= (cen[:, 0] >= x0) & (cen[:, 0] <= x1) & (cen[:, 2] >= z0) & (cen[:, 2] <= z1)
        cls = np.load('r4/%s/cls.npy' % name)
        pj = eb & inw & ~trusted & (cos > PCOS) & np.isin(np.arange(len(f)), dst[ok])
        cv = cls[row[pj], col[pj]]; good = cv >= 0
        idx = np.where(pj)[0][good]; prev = l[idx].copy(); l[idx] = cv[good]
        print('  %s eyes/brows: %d hidden forward faces take the design at their position (%d changed)' % (
            name, len(idx), int((prev != l[idx]).sum())))
    # outside the boxes: grazing / unseen faces that the repaint changed go back to round 2
    back = inw & ~inbox & ~trusted & (l != r2)
    l[back] = r2[back]
    print('%s: trusted %d, in-box untrusted %d (%d within %.1f mm, %d relabelled), outside-box reverted %d' % (
        name, trusted.sum(), len(dst), ok.sum(), DMAX, filled, back.sum()))
z['l'] = l.astype(z['l'].dtype)
np.savez(out_p, **z)
print('changed vs r4a: %d, vs r2: %d' % ((z['l'] != np.load(a_p)['l']).sum(), (z['l'] != r2).sum()))
