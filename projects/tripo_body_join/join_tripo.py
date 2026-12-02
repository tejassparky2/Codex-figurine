"""Cut, locally repair and unite the registered Tripo bust with the original lower body.

Same cut geometry as the Meshy job (tilted plane p = z + 0.35x, body kept below
110, bust kept above 108) because that band is where the two surfaces agree best
-- see seam_check.py.  The bust's lowest band is blended onto the body first so
the boolean has coincident surfaces to work with rather than a 0.7 mm step.
"""
from pathlib import Path
import bpy, bmesh, json, sys, math
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

JOB = Path(__file__).resolve().parent
a = np.load(JOB/'aligned.npz')

hv = a['tripo_v'].copy(); bv = a['body_v']
hp = hv[:,2] + .35*hv[:,0]; bp = bv[:,2] + .35*bv[:,0]
sel = (hp > 107) & (hp < 112)
target = bv[(bp > 103) & (bp < 110.2)]
tree = KDTree(len(target))
for i, p in enumerate(target): tree.insert(p, i)
tree.balance()
hits = [tree.find(p) for p in hv[sel]]
nearest = np.array([h[1] for h in hits]); distance = np.array([h[2] for h in hits])
delta = target[nearest] - hv[sel]
weight = np.clip((112 - hp[sel])/4, 0, 1) * np.minimum(1, 2/np.maximum(distance, 1e-8))
hv[sel] += delta * weight[:,None]
print('neck blend: %d verts moved, median %.3f mm' % (sel.sum(), float(np.median(np.linalg.norm(delta*weight[:,None],axis=1)))), flush=True)

bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)

def mesh_object(name, v, f):
    m = bpy.data.meshes.new(name); m.from_pydata(v.tolist(), [], f.tolist()); m.update()
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o); return o

def cut_repair(obj, z, upper):
    bm = bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                           dist=1e-6, plane_co=(0,0,z), plane_no=(.35,0,1),
                           clear_inner=upper, clear_outer=not upper)
    boundary = [e for e in bm.edges if e.is_boundary]
    if boundary: bmesh.ops.holes_fill(bm, edges=boundary, sides=0)
    repairs = []
    for _ in range(8):
        short = [e for e in bm.edges if len(e.link_faces) > 2 and e.calc_length() < .18]
        if not short: break
        e = min(short, key=lambda e: e.calc_length()); repairs.append(float(e.calc_length()))
        verts = list(e.verts); mid = (verts[0].co + verts[1].co)*.5
        bmesh.ops.pointmerge(bm, verts=verts, merge_co=mid)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=list(bm.edges))
    for _ in range(5):
        flaps = [f for f in bm.faces if any(len(e.link_faces)==1 for e in f.edges)
                 and all(len(e.link_faces)!=2 for e in f.edges)]
        if not flaps: break
        bmesh.ops.delete(bm, geom=flaps, context='FACES_ONLY')
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    boundary = [e for e in bm.edges if e.is_boundary]
    if boundary: bmesh.ops.holes_fill(bm, edges=boundary, sides=0)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    stats = {'vertices': len(bm.verts), 'faces': len(bm.faces),
             'boundary': sum(e.is_boundary for e in bm.edges),
             'nonmanifold': sum(len(e.link_faces)!=2 for e in bm.edges),
             'collapsed_edge_lengths_mm': repairs, 'volume_mm3': float(bm.calc_volume())}
    bm.to_mesh(obj.data); bm.free(); print(obj.name, stats, flush=True); return stats

body = mesh_object('Original bodies retained', a['body_v'], a['body_f'])
head = mesh_object('Tripo upper heads', hv, a['tripo_f'])
stats = {'body': cut_repair(body, 110, False), 'tripo': cut_repair(head, 108, True)}
(JOB/'cut_mesh_stats.json').write_text(json.dumps(stats, indent=2))

def material(name, color):
    m = bpy.data.materials.new(name); m.diffuse_color = (*color,1); m.use_nodes = True
    n = m.node_tree.nodes['Principled BSDF']
    n.inputs['Base Color'].default_value = (*color,1); n.inputs['Roughness'].default_value = .65
    return m
body.data.materials.append(material('Body clay', (.42,.42,.42)))
head.data.materials.append(material('New head clay', (.35,.53,.62)))
for obj in (body, head):
    for p in obj.data.polygons: p.use_smooth = True

scene = bpy.context.scene
scene.render.engine = 'CYCLES'; scene.cycles.samples = 18; scene.cycles.use_denoising = True
scene.render.resolution_x = 720; scene.render.resolution_y = 960
scene.render.resolution_percentage = 100; scene.world.color = (.3,.3,.3)
scene.view_settings.view_transform = 'Standard'
for name, loc, power, size in [('Key',(100,150,220),220000,160),('Fill',(-120,40,100),100000,130),('Rim',(0,-140,180),170000,130)]:
    d = bpy.data.lights.new(name,'AREA'); d.energy = power; d.size = size
    o = bpy.data.objects.new(name,d); scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0,0,80)) - o.location).to_track_quat('-Z','Y').to_euler()
d = bpy.data.cameras.new('Camera'); cam = bpy.data.objects.new('Camera',d)
scene.collection.objects.link(cam); scene.camera = cam; d.type = 'ORTHO'; d.ortho_scale = 170
for label, angle in [('fit_front',90),('fit_back',270),('fit_side',0)]:
    ang = math.radians(angle)
    cam.location = (260*math.cos(ang), 260*math.sin(ang), 102)
    cam.rotation_euler = (Vector((0,0,73)) - cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath = str(JOB/(label+'.png')); bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(JOB/'fitted_before_union.blend'))

bpy.context.view_layer.objects.active = body
mod = body.modifiers.new('Permanent upper-body union','BOOLEAN')
mod.operation = 'UNION'; mod.solver = 'EXACT'; mod.object = head; mod.use_hole_tolerant = True
bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.data.objects.remove(head, do_unlink=True)
bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.triangulate(bm, faces=list(bm.faces))
bm.to_mesh(body.data); bm.free()
v = np.empty(len(body.data.vertices)*3); body.data.vertices.foreach_get('co', v); v = v.reshape(-1,3)
f = np.array([p.vertices[:] for p in body.data.polygons], dtype=np.int64)
np.savez_compressed(JOB/'joined_raw.npz', vertices=v, triangles=f)
bpy.ops.wm.save_as_mainfile(filepath=str(JOB/'joined_geometry.blend'))
print('JOINED', v.shape, f.shape, flush=True)
