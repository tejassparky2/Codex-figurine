"""Make every face agree on winding, then point the whole surface outward.

A boolean library needs an ORIENTED manifold: every edge used once in each
direction. Edge counts alone (what topology_report checks) cannot see a
flipped face -- both figures passed that check with a handful of faces wound
backwards, some from Tripo, some from hole filling.

BFS over face adjacency: across a shared edge, two consistent faces traverse
it in opposite directions; if a neighbour traverses it the same way, flip it.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order, connected_components
J = Path(__file__).resolve().parent
for who in sys.argv[1:] or ('groom', 'bride'):
    p = J/('%s_r.npz' % who); d = dict(np.load(p)); f = d['f'].astype(np.int64); v = d['v']
    nf = len(f)
    he = np.concatenate([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]); fid = np.tile(np.arange(nf), 3)
    key = np.sort(he, axis=1); fwd = he[:,0] < he[:,1]
    order = np.lexsort((key[:,1], key[:,0])); ks = key[order]
    same = np.all(ks[1:] == ks[:-1], axis=1)
    a = order[:-1][same]; b = order[1:][same]                 # half-edge pairs sharing an edge
    fa, fb = fid[a], fid[b]; inconsistent = (fwd[a] == fwd[b]).astype(np.int8)
    A = coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(nf, nf)).tocsr()
    A = A + A.T
    lut = {}
    for x, y, inc in zip(fa.tolist(), fb.tolist(), inconsistent.tolist()):
        lut[(x, y)] = inc; lut[(y, x)] = inc
    flip = np.zeros(nf, np.int8); seen = np.zeros(nf, bool)
    ncomp, comp = connected_components(A, directed=False)
    for c in range(ncomp):
        seed = int(np.argmax(comp == c))
        bfs, pred = breadth_first_order(A, seed, directed=False, return_predecessors=True)
        for node in bfs[1:].tolist():
            par = int(pred[node]); flip[node] = flip[par] ^ lut[(par, node)]
    f[flip == 1] = f[flip == 1][:, ::-1]
    A_, B_, C_ = v[f[:,0]], v[f[:,1]], v[f[:,2]]
    vol = np.einsum('ij,ij->i', A_, np.cross(B_, C_)).sum()/6
    if vol < 0: f = f[:, ::-1]; vol = -vol
    he = np.concatenate([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]])
    _, cnt = np.unique(he, axis=0, return_counts=True)
    print('%s: flipped %d faces, %d components, volume %.1f mm3, directed half-edges used twice: %d'
          % (who, int(flip.sum()), ncomp, vol, int((cnt > 1).sum())), flush=True)
    d['f'] = f; np.savez_compressed(p, **d)
