"""Paint the join: body keeps its original slots, heads take the bust's own texture.

Unlike the Meshy job this needs no colour registration step -- the bust supplies
both the geometry and the colour, in one coordinate frame, so eyes, lips, lashes,
brows and jewellery come from the model instead of being hand-painted back on.

The thirteen gathering tones are the ones already tuned against this texture in
the Meshy job; they route onto the body's six printing slots.  Gathering near
the baked tone and printing a clean hex are two different jobs (see EXP-052).
"""
from pathlib import Path
import sys, json, argparse
import numpy as np
from scipy.spatial import cKDTree
import maxflow, trimesh

ap = argparse.ArgumentParser(); ap.add_argument('--raw', action='store_true')
args = ap.parse_args()
ROOT = Path(__file__).resolve().parents[2]; JOB = Path(__file__).resolve().parent
OUT = JOB/('preview_output' if args.raw else 'output'); OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf, meshutil, colorspace
sys.path.insert(0, str(JOB))
from cutfield import r as rfield

a = np.load(JOB/('joined_raw.npz' if args.raw else 'joined_repaired.npz'))
v, f = a['vertices'], a['triangles']; c = v[f].mean(1)
b = np.load(JOB/'conformed.npz')
bc = b['body_v'][b['body_f']].mean(1)
dist, near = cKDTree(bc).query(c); prior = b['body_labels'][near]
body = rfield(c) < 0.0
print('faces %d  body %d  head %d' % (len(f), body.sum(), (~body).sum()), flush=True)

palette = ['#C82020','#123C9C','#D8A13B','#FFFFFF','#E9AC70','#211913']
hx = lambda hs: np.array([[int(h[j:j+2],16) for j in (1,3,5)] for h in hs], float)

# Head colour straight off the bust -- same frame, no second registration.
sv, sc = b['tripo_v'], b['tripo_c']
dd, nn = cKDTree(sv).query(c, k=3)
w = 1/np.maximum(dd, .035)**2
rgb = (sc[nn]*w[:,:,None]).sum(1)/w.sum(1)[:,None]
print('head colour sample distance: median %.3f mm  p99 %.3f mm'
      % (np.median(dd[~body,0]), np.quantile(dd[~body,0], .99)), flush=True)

# Gathering tones measured on the HEAD REGION of this bust (area-weighted
# k-means, head_tones.py on regen bust v1), the only region that uses them -- body faces
# are pinned to their original slots.  The separator that matters is a*: the
# this bust's skin sits at a* 15-20 and its creams at a* 0-4.  Gold is seeded
# explicitly: no gold cluster surfaced in the head region, and without a seed
# the jewellery falls into skin.  Earlier lists put a
# single tone at a* 9 between the two, so the bride's lit cheek and the groom's
# shadowed kurta shared one entry and her face printed cream.
tones = ['#6C1111','#4C0B09','#580B0A','#C52620',
         '#2A2937','#0F2064',
         '#E9B230','#E0A62E',
         '#ECE3CA','#DFCFAA','#C8B286','#A0865A',
         '#C58643','#E3AA72','#975B20','#693910',
         '#251A10','#150C04','#42301F','#7E5A3E']
route = np.array([0,0,0,0, 1,1, 2,2, 3,3,3,3, 4,4,4,4, 5,5,5,5])
features = colorspace.srgb_to_lab(rgb)*[.5,1,1]
seed = colorspace.srgb_to_lab(hx(tones))*[.5,1,1]
cost = np.stack([np.linalg.norm(features[:,None]-seed[route==i][None], axis=2).min(1)
                 for i in range(6)], 1)
confidence = np.exp(-(dist/1.3)**2)*10
cost += confidence[:,None]*(np.arange(6)[None] != prior[:,None])
cost[body] = 1e7; cost[np.flatnonzero(body), prior[body]] = 0

area = meshutil.face_areas(v, f); U = cost*area[:,None]
mesh = trimesh.Trimesh(v, f, process=False)
adj = mesh.face_adjacency; ei, ej = adj.T
edges = mesh.face_adjacency_edges
length = np.linalg.norm(v[edges[:,0]] - v[edges[:,1]], axis=1)
angle = np.degrees(mesh.face_adjacency_angles)
weight = 2.2*length*np.exp(-(angle/35)**2)

lab = cost.argmin(1); n = len(f)
for it in range(3):
    changed = 0
    for alpha in range(6):
        li, lj = lab[ei], lab[ej]
        e00 = weight*(li!=lj); e01 = weight*(li!=alpha); e10 = weight*(lj!=alpha)
        edge = (e01 + e10 - e00)/2
        linear = U[:,alpha] - U[np.arange(n), lab]
        np.add.at(linear, ei, e10 - e00 - edge); np.add.at(linear, ej, e01 - e00 - edge)
        g = maxflow.Graph[float](n, len(ei)); g.add_nodes(n)
        g.add_edges(ei, ej, edge, edge)
        g.add_grid_tedges(np.arange(n), np.maximum(linear,0), np.maximum(-linear,0))
        g.maxflow()
        new = np.where(g.get_grid_segments(np.arange(n)), alpha, lab)
        new[body] = prior[body]; changed += int((new!=lab).sum()); lab = new
    print('colour pass', it+1, 'changed', changed, flush=True)
    if changed == 0: break
assert np.array_equal(lab[body], prior[body]), 'Body paint changed'

scale = 150/np.ptp(v[:,2]); v = v*scale
v[:,2] -= v[:,2].min(); v[:,:2] -= (v[:,:2].min(0) + v[:,:2].max(0))/2
name = 'couple_tripo_heads_joined_150mm'
mesh3mf.write_colorgroup_3mf(OUT/(name+'.3mf'), v, f, lab, palette,
                             name='Tripo heads joined to original bodies 150mm')
mesh3mf.write_obj_mtl(OUT/(name+'.obj'), v, f, lab, palette)
np.savez_compressed(JOB/'joined_colored.npz', vertices=v, triangles=f, labels=lab)
ar = meshutil.face_areas(v, f)
dist_pct = {palette[i]: round(100*ar[lab==i].sum()/ar.sum(), 2) for i in range(6)}
(JOB/'color_transfer.json').write_text(json.dumps({
    'palette': palette, 'body_faces_preserved': int(body.sum()),
    'head_colour_sample_median_mm': float(np.median(dd[~body,0])),
    'final_scale': float(scale), 'dimensions_mm': np.ptp(v, axis=0).tolist(),
    'area_percent_by_filament': dist_pct,
    'note': 'Colour is native to the Tripo bust -- geometry and texture are the '
            'same mesh, so no second registration and no hand-painted face repaint. '
            'Body faces below the per-figure neck cut keep their original slots verbatim.'},
    indent=2))
print('saved', OUT/(name+'.3mf'), flush=True)
print('area %:', dist_pct, flush=True)
