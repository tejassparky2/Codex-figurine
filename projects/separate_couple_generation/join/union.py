"""Fuse the posed figures into one solid.

manifold3d boolean union. Texture colour and a figure tag (0 groom, 1 bride)
ride through as vertex properties, so the fused mesh keeps both without a
nearest-neighbour re-match afterwards; the boolean interpolates them on the
new vertices it creates along the contact curves.

Inputs must be oriented manifolds -- that is what repair.py + orient.py are
for. Weld before CSG, always.
"""
from pathlib import Path
import sys, json
import numpy as np
import manifold3d as mf
ROOT = Path(__file__).resolve().parents[3]; J = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import meshutil
SUF = sys.argv[1] if len(sys.argv) > 1 else '_c3'
parts = []
for tag, who in ((0.0, 'groom'), (1.0, 'bride')):
    d = np.load(J/('%s%s.npz' % (who, SUF)))
    props = np.hstack([d['v'], d['c']/255.0, np.full((len(d['v']),1), tag)]).astype(np.float32)
    m = mf.Manifold(mf.Mesh(vert_properties=props, tri_verts=d['f'].astype(np.uint32)))
    assert m.status() == mf.Error.NoError, (who, m.status())
    parts.append(m)
u = parts[0] + parts[1]
print('union status %s  volume %.1f mm3  genus %d' % (u.status(), u.volume(), u.genus()), flush=True)
mesh = u.to_mesh()
P = np.asarray(mesh.vert_properties, dtype=np.float64); f = np.asarray(mesh.tri_verts, dtype=np.int64)
v, c, who = P[:, :3], np.clip(P[:, 3:6], 0, 1)*255.0, P[:, 6]
# Manifold splits vertices where properties differ and records which split
# copies are really one vertex (merge_from_vert -> merge_to_vert). Weld with
# THAT map, not by position: a position weld also fuses points where two
# surfaces merely touch, which manifold deliberately keeps apart, and that
# manufactures non-manifold edges (6 of them, on the first attempt).
mfrom = np.asarray(mesh.merge_from_vert, dtype=np.int64); mto = np.asarray(mesh.merge_to_vert, dtype=np.int64)
root = np.arange(len(v)); root[mfrom] = mto
for _ in range(4): root = root[root]
uq, inv = np.unique(root, return_inverse=True); inv = inv.ravel()
n = np.bincount(inv, minlength=len(uq)).astype(float)
vv = np.zeros((len(uq),3)); np.add.at(vv, inv, v); vv /= n[:,None]
cc = np.zeros((len(uq),3)); np.add.at(cc, inv, c); cc /= n[:,None]
ww = np.zeros(len(uq)); np.add.at(ww, inv, who); ww /= n
ff = inv[f]; ff = ff[(ff[:,0]!=ff[:,1]) & (ff[:,1]!=ff[:,2]) & (ff[:,0]!=ff[:,2])]
rep = meshutil.topology_report(vv, ff)
he = np.concatenate([ff[:,[0,1]], ff[:,[1,2]], ff[:,[2,0]]]); _, cnt = np.unique(he, axis=0, return_counts=True)
print('fused: %d verts %d faces  %s  directed dupes %d' % (len(vv), len(ff), rep, int((cnt>1).sum())), flush=True)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
e=np.concatenate([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]])
ncomp,lab=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(vv),len(vv))),directed=False)
flab=lab[ff[:,0]]; sizes=np.bincount(flab)
for k in np.argsort(-sizes)[:5]:
    P=vv[np.unique(ff[flab==k])]; print('  component %d: %d faces  z %.2f..%.2f  centre %s' % (k, sizes[k], P[:,2].min(), P[:,2].max(), np.round(P.mean(0),2)), flush=True)
keep = flab == np.argmax(sizes)
if (~keep).any():
    print('  dropping %d faces in %d minor component(s) -- a sliver the boolean left between the clasped hands' % ((~keep).sum(), ncomp-1), flush=True)
    ff = ff[keep]; used = np.unique(ff); rm = -np.ones(len(vv), np.int64); rm[used] = np.arange(len(used))
    vv, cc, ww, ff = vv[used], cc[used], ww[used], rm[ff]
    rep = meshutil.topology_report(vv, ff)
    he = np.concatenate([ff[:,[0,1]], ff[:,[1,2]], ff[:,[2,0]]]); _, cnt = np.unique(he, axis=0, return_counts=True)
    print('after: %d verts %d faces  %s  directed dupes %d' % (len(vv), len(ff), rep, int((cnt>1).sum())), flush=True)
    # where are the remaining position-coincident edges?
    k = np.round(vv, 5); uq, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.ravel()
    dup = np.bincount(inv) > 1
    dv = np.where(dup[inv])[0]
    if len(dv):
        print('  coincident-but-distinct vertices: %d, at z %s' % (len(dv), np.round(np.unique(np.round(vv[dv,2],1)),1)), flush=True)
        # Pinch points: the two surfaces touch along an edge with zero thickness.
        # Valid as stored, but ambiguous to anything that welds by position.
        # Pull each copy 3 microns toward the middle of its own one-ring, so the
        # pinch opens by an amount no printer or eye can resolve.
        nbr_sum = np.zeros((len(vv),3)); nbr_n = np.zeros(len(vv))
        for a_, b_ in ((0,1),(1,2),(2,0),(1,0),(2,1),(0,2)):
            np.add.at(nbr_sum, ff[:,a_], vv[ff[:,b_]]); np.add.at(nbr_n, ff[:,a_], 1)
        tgt = nbr_sum[dv]/nbr_n[dv][:,None]; dirn = tgt - vv[dv]; dirn /= np.linalg.norm(dirn,axis=1)[:,None] + 1e-12
        vv[dv] += dirn*0.003
        rep = meshutil.topology_report(vv, ff)
        print('  after opening the pinches: %s' % rep, flush=True)
print('bbox %s  z %.2f..%.2f' % (np.round(np.ptp(vv,axis=0),2), vv[:,2].min(), vv[:,2].max()), flush=True)
np.savez_compressed(J/'couple_fused.npz', v=vv, f=ff, c=cc, who=(ww > 0.5).astype(np.int8))
json.dump({'suffix': SUF, 'volume_mm3': u.volume(), 'genus': u.genus(), 'topology': rep}, open(J/'union.json','w'), indent=2, default=int)
