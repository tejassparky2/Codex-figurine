"""Keep the round-4 repaint only on faces turned to the head camera; grazing faces (|n.view| < COS) go back to the
round-2 label.  Why: gate r4a, groom 26 leaks / bride 5, mostly strands on the sideburns, ear rims and eye corners seen
at 40-90 deg: the camera smears the design along surfaces it sees edge-on.
usage: revert_grazing.py r4a.npz r2v.npz out.npz [COS]"""
import json, sys, numpy as np
a = dict(np.load(sys.argv[1])); b = np.load(sys.argv[2]); COS = float(sys.argv[4]) if len(sys.argv) > 4 else 0.45
V, F = a['v'].astype(float), a['f']; l = a['l'].copy(); l2 = b['l']
ch = l != l2; tot = 0
for nm in ('groom', 'bride'):
    fr = json.load(open('r4/%s/frame.json' % nm)); o = np.array(fr['origin']); M = np.array(fr['M']); X0, X1, Z0, Z1 = fr['win']
    T = ((V - o) @ M.T + [0, 0, 100])[F]; c = T.mean(1); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    cosv = -n[:, 1] / (np.linalg.norm(n, axis=1) + 1e-12)
    inw = (c[:, 0] > X0) & (c[:, 0] < X1) & (c[:, 2] > Z0) & (c[:, 2] < Z1)
    g = ch & inw & (cosv < COS)
    l[g] = l2[g]; tot += g.sum(); print(nm, 'reverted %d of %d changed faces (grazing, cos < %.2f)' % (g.sum(), (ch & inw).sum(), COS))
a['l'] = l; np.savez(sys.argv[3], **a)
