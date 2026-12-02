"""Quantise Meshy's texture to the six printing filaments.

Gathering tones are measured on THIS model (prep.py) rather than inherited:
every earlier build went wrong by reusing a tone list tuned on a different
texture. Gold and cream separate on b* here (gold 59-66, cream 16-26) and skin
is picked out by a* (20-28), the same discriminator that fixed the bride's
cheek before.

Printing hexes come from the client's own art (ref_palette.py), not from the
model's baked tones -- the two hexes do different jobs.
"""
from pathlib import Path
import sys, json
import numpy as np
import maxflow, trimesh
ROOT = Path(__file__).resolve().parents[2]; JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf, meshutil, colorspace

TONES = ['#750705','#5A1510','#931D1B',
         '#052183','#0A2A6B',
         '#EDAF36','#F4C155','#DC9127','#ECC073',
         '#F5DBAD','#F6E5C8','#F1CE8F',
         '#EFA45A','#A75826','#D08A4E',
         '#380F0C','#241410']
ROUTE = np.array([0,0,0, 1,1, 2,2,2,2, 3,3,3, 4,4,4, 5,5])
PAL   = ['#931D1B','#123C9C','#D8A13B','#F0DCBC','#E9AC70','#211913']
NAMES = ['maroon','blue','gold','cream','skin','dark']

d = np.load(JOB/'mesh.npz'); v, f, vc = d['v'], d['f'], d['c']
fc = vc[f].mean(1)
hx = lambda hs: np.array([[int(h[i:i+2],16) for i in (1,3,5)] for h in hs], float)
feat = colorspace.srgb_to_lab(fc)*[.5,1,1]
seed = colorspace.srgb_to_lab(hx(TONES))*[.5,1,1]
cost = np.stack([np.linalg.norm(feat[:,None]-seed[ROUTE==i][None], axis=2).min(1) for i in range(6)], 1)
area = meshutil.face_areas(v, f); U = cost*area[:,None]
mesh = trimesh.Trimesh(v, f, process=False)
ei, ej = mesh.face_adjacency.T
edges = mesh.face_adjacency_edges
length = np.linalg.norm(v[edges[:,0]] - v[edges[:,1]], axis=1)
angle = np.degrees(mesh.face_adjacency_angles)
weight = 2.2*length*np.exp(-(angle/35)**2)
lab = cost.argmin(1); n = len(f)
print('faces %d  adjacency %d' % (n, len(ei)), flush=True)
for it in range(3):
    changed = 0
    for alpha in range(6):
        li, lj = lab[ei], lab[ej]
        e00 = weight*(li!=lj); e01 = weight*(li!=alpha); e10 = weight*(lj!=alpha)
        edge = (e01 + e10 - e00)/2
        lin = U[:,alpha] - U[np.arange(n), lab]
        np.add.at(lin, ei, e10 - e00 - edge); np.add.at(lin, ej, e01 - e00 - edge)
        g = maxflow.Graph[float](n, len(ei)); g.add_nodes(n)
        g.add_edges(ei, ej, edge, edge)
        g.add_grid_tedges(np.arange(n), np.maximum(lin,0), np.maximum(-lin,0))
        g.maxflow()
        new = np.where(g.get_grid_segments(np.arange(n)), alpha, lab)
        changed += int((new != lab).sum()); lab = new
    print('  pass %d changed %d' % (it+1, changed), flush=True)
    if changed == 0: break
mesh3mf.write_colorgroup_3mf(JOB/'couple_meshy_150mm.3mf', v, f, lab.astype(np.int32), PAL,
                             name='Meshy multi-view couple, 6 filaments, 150mm')
mesh3mf.write_obj_mtl(JOB/'couple_meshy_150mm.obj', v, f, lab.astype(np.int32), PAL)
np.save(JOB/'labels.npy', lab.astype(np.int32))
pct = {PAL[i]: round(100*area[lab==i].sum()/area.sum(), 2) for i in range(6)}
print('\narea %%:', json.dumps(pct), flush=True)
(JOB/'color.json').write_text(json.dumps({'tones': TONES, 'route': ROUTE.tolist(),
                                          'palette': PAL, 'area_percent': pct}, indent=2))
