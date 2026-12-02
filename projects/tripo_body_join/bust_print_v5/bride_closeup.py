"""Close-up of the bride in filament colours (GPU). blender -b -P bride_closeup.py -- <npz> <labels> <color.json> <out_prefix>"""
import bpy, sys, json, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; NPZ, LAB, PALJ, OUT = a
bpy.ops.wm.read_factory_settings(use_empty=True)
d = np.load(NPZ); v = d['v'].astype(np.float32); f = d['f'].astype(np.int32); lab = np.load(LAB).astype(np.int32)
PAL = json.load(open(PALJ))['palette']
me = bpy.data.meshes.new('M')
me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32))
me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
s2l = lambda x: x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4
for h in PAL:
    m = bpy.data.materials.new(h); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[s2l(int(h[i:i+2],16)/255) for i in (1,3,5)], 1); b.inputs['Roughness'].default_value = 0.5
    me.materials.append(m)
me.polygons.foreach_set('material_index', lab); me.update()
ob = bpy.data.objects.new('M', me); bpy.context.scene.collection.objects.link(ob)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.refresh_devices()
for dv in pr.devices: dv.use = dv.type == 'OPTIX'
sc.cycles.device = 'GPU'; sc.cycles.samples = 256; sc.cycles.use_denoising = True
sc.render.resolution_x = 1400; sc.render.resolution_y = 1400; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.88,0.88,0.9,1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
T = Vector((-9, -1, 55))
for nm, d_, pw, sz in (('K', (-0.7,-1,0.8), 9000, 120), ('F', (1,-0.8,0.2), 3500, 160), ('R', (0.2,1,0.7), 5000, 100)):
    L = bpy.data.lights.new(nm, 'AREA'); L.energy = pw; L.size = sz
    o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o); o.location = T + Vector(d_).normalized()*220
    o.rotation_euler = (T - o.location).to_track_quat('-Z','Y').to_euler()
cd = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.type = 'ORTHO'; cd.clip_start = 1; cd.clip_end = 100000
for name, dirv, scale in (('profile', (0,-1,0.05), 52), ('three_quarter', (-0.75,-1,0.1), 52), ('other_side', (0,1,0.05), 52)):
    cd.ortho_scale = scale; cam.location = T + Vector(dirv).normalized()*600
    cam.rotation_euler = (T - cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath = '%s_%s.png' % (OUT, name); bpy.ops.render.render(write_still=True); print('wrote', name, flush=True)
