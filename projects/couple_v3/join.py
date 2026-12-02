"""Cut both solids on the per-figure neck field, then union.

Field carve (delete faces, refill) rather than bisect_plane, because the cut
surface follows each neck and is not a plane.  The bust is cut well below the
crossing so its rim is buried; the body is cut at the necks so its shawl and
braid survive.
"""
from pathlib import Path
import bpy, bmesh, json, sys
import numpy as np
JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(JOB))
from cutfield import r as rfield
a = np.load(JOB/'conformed.npz')
R_BODY, R_BUST = 0.0, -8.0
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)

def build(name, v, f, keep):
    f = f[keep]
    used, inv = np.unique(f, return_inverse=True)
    v = v[used]; f = inv.reshape(-1,3)
    m = bpy.data.meshes.new(name); m.from_pydata(v.tolist(), [], f.tolist()); m.update()
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data)
    pre = sum(e.is_boundary for e in bm.edges)
    for _ in range(4):
        bd = [e for e in bm.edges if e.is_boundary]
        if not bd: break
        bmesh.ops.holes_fill(bm, edges=bd, sides=0)
        flaps = [x for x in bm.faces if any(len(e.link_faces)==1 for e in x.edges)
                 and all(len(e.link_faces)!=2 for e in x.edges)]
        if flaps: bmesh.ops.delete(bm, geom=flaps, context='FACES_ONLY')
    for _ in range(8):
        short = [e for e in bm.edges if len(e.link_faces) > 2 and e.calc_length() < .18]
        if not short: break
        e = min(short, key=lambda e: e.calc_length()); vs = list(e.verts)
        bmesh.ops.pointmerge(bm, verts=vs, merge_co=(vs[0].co+vs[1].co)*.5)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=list(bm.edges))
    bd = [e for e in bm.edges if e.is_boundary]
    if bd: bmesh.ops.holes_fill(bm, edges=bd, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    st = {'vertices': len(bm.verts), 'faces': len(bm.faces), 'cut_boundary': pre,
          'boundary': sum(e.is_boundary for e in bm.edges),
          'nonmanifold': sum(len(e.link_faces)!=2 for e in bm.edges),
          'volume_mm3': float(bm.calc_volume())}
    bm.to_mesh(o.data); bm.free(); print(name, st, flush=True); return o, st

bv, bf = a['body_v'], a['body_f']
tv, tf = a['head_v'], a['head_f']
body, sb = build('body', bv, bf, rfield(bv[bf].mean(1)) < R_BODY)
bust, sh = build('bust', tv, tf, rfield(tv[tf].mean(1)) > R_BUST)
(JOB/'solid_stats.json').write_text(json.dumps({'body': sb, 'bust': sh}, indent=2))

bpy.context.view_layer.objects.active = body
mod = body.modifiers.new('union', 'BOOLEAN')
mod.operation = 'UNION'; mod.solver = 'EXACT'; mod.object = bust; mod.use_hole_tolerant = True
bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.data.objects.remove(bust, do_unlink=True)
bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.triangulate(bm, faces=list(bm.faces))
bm.to_mesh(body.data); bm.free()
v = np.empty(len(body.data.vertices)*3); body.data.vertices.foreach_get('co', v); v = v.reshape(-1,3)
f = np.array([p.vertices[:] for p in body.data.polygons], dtype=np.int64)
np.savez_compressed(JOB/'joined_raw.npz', vertices=v, triangles=f)
bpy.ops.wm.save_as_mainfile(filepath=str(JOB/'joined_geometry.blend'))
print('JOINED', v.shape, f.shape, flush=True)
