"""Union the two closed solids.  Nothing is cut: the bust's chest already sits
inside the body (conform2) and the body's old head already sits inside the bust
(sink_head), so the envelope is the body's shoulders plus the bust's heads."""
from pathlib import Path
import bpy, bmesh, json
import numpy as np
JOB = Path(__file__).resolve().parent
a = np.load(JOB/'ready.npz')
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)

def mesh_object(name, v, f):
    m = bpy.data.meshes.new(name); m.from_pydata(v.tolist(), [], f.tolist()); m.update()
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    st = {'vertices': len(bm.verts), 'faces': len(bm.faces),
          'boundary': sum(e.is_boundary for e in bm.edges),
          'nonmanifold': sum(len(e.link_faces) != 2 for e in bm.edges),
          'volume_mm3': float(bm.calc_volume())}
    bm.to_mesh(o.data); bm.free(); print(name, st, flush=True); return o, st

body, sb = mesh_object('body', a['body_v'], a['body_f'])
head, sh = mesh_object('bust', a['tripo_v'], a['tripo_f'])
(JOB/'solid_stats.json').write_text(json.dumps({'body': sb, 'bust': sh}, indent=2))

bpy.context.view_layer.objects.active = body
mod = body.modifiers.new('union', 'BOOLEAN')
mod.operation = 'UNION'; mod.solver = 'EXACT'; mod.object = head; mod.use_hole_tolerant = True
bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.data.objects.remove(head, do_unlink=True)
bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.triangulate(bm, faces=list(bm.faces))
bm.to_mesh(body.data); bm.free()
v = np.empty(len(body.data.vertices)*3); body.data.vertices.foreach_get('co', v); v = v.reshape(-1,3)
f = np.array([p.vertices[:] for p in body.data.polygons], dtype=np.int64)
np.savez_compressed(JOB/'joined_raw.npz', vertices=v, triangles=f)
print('JOINED', v.shape, f.shape, flush=True)
