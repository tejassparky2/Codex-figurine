"""Why did the bust cut leave 7018 boundary edges?  Try the variants."""
from pathlib import Path
import bpy, bmesh, json
import numpy as np
from mathutils.kdtree import KDTree
JOB = Path(__file__).resolve().parent
a = np.load(JOB/'aligned.npz')
bv = a['body_v']; bp = bv[:,2] + .35*bv[:,0]

def blended():
    hv = a['tripo_v'].copy(); hp = hv[:,2] + .35*hv[:,0]
    sel = (hp > 107) & (hp < 112)
    target = bv[(bp > 103) & (bp < 110.2)]
    tree = KDTree(len(target))
    for i, p in enumerate(target): tree.insert(p, i)
    tree.balance()
    hits = [tree.find(p) for p in hv[sel]]
    nearest = np.array([h[1] for h in hits]); distance = np.array([h[2] for h in hits])
    delta = target[nearest] - hv[sel]
    w = np.clip((112-hp[sel])/4,0,1) * np.minimum(1, 2/np.maximum(distance,1e-8))
    hv[sel] += delta*w[:,None]
    return hv

def probe(v, f, z, label):
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    m = bpy.data.meshes.new('p'); m.from_pydata(v.tolist(), [], f.tolist()); m.update()
    o = bpy.data.objects.new('p', m); bpy.context.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data)
    pre_b = sum(e.is_boundary for e in bm.edges); pre_n = sum(len(e.link_faces)!=2 for e in bm.edges)
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces), dist=1e-6,
                           plane_co=(0,0,z), plane_no=(.35,0,1), clear_inner=True, clear_outer=False)
    cut_b = sum(e.is_boundary for e in bm.edges)
    bd = [e for e in bm.edges if e.is_boundary]
    if bd: bmesh.ops.holes_fill(bm, edges=bd, sides=0)
    post_b = sum(e.is_boundary for e in bm.edges); post_n = sum(len(e.link_faces)!=2 for e in bm.edges)
    print("%-26s pre b=%d n=%d | after cut b=%d | after fill b=%d n=%d"
          % (label, pre_b, pre_n, cut_b, post_b, post_n), flush=True)
    bm.free()

raw = a['tripo_v']; f = a['tripo_f']
probe(raw, f, 108, 'raw, cut 108')
probe(raw, f, 110, 'raw, cut 110')
probe(raw, f, 112, 'raw, cut 112')
probe(blended(), f, 108, 'blended, cut 108')
