"""Render a vertex-coloured npz (v, f, c 0-255) from a few angles, Cycles.
blender -b -P render_vc.py -- <npz> <out_prefix>"""
import bpy, sys, math, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; NPZ, OUT = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
d = np.load(NPZ); v = d['v'].astype(np.float32); f = d['f'].astype(np.int32); c = np.clip(d['c']/255.0, 0, 1)
me = bpy.data.meshes.new('M')
me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32))
me.update(calc_edges=True)
me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
s2l = lambda x: np.where(x <= 0.04045, x/12.92, ((x+0.055)/1.055)**2.4)
col = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
col.data.foreach_set('color', np.concatenate([s2l(c), np.ones((len(c),1))], 1).astype(np.float32).ravel())
ob = bpy.data.objects.new('M', me); bpy.context.scene.collection.objects.link(ob)
m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree
at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'Col'
nt.links.new(at.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.6
me.materials.append(m)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.use_denoising = True
sc.render.resolution_x = 1000; sc.render.resolution_y = 1000; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.9,0.9,0.92,1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.4
for nm, loc, pw in (('K', (-150,-300,250), 60000), ('F', (250,-200,150), 30000), ('B', (0,300,200), 30000)):
    L = bpy.data.lights.new(nm, 'AREA'); L.energy = pw; L.size = 250
    o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0,0,60)) - o.location).to_track_quat('-Z','Y').to_euler()
cd = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.type = 'ORTHO'; cd.clip_start = 1; cd.clip_end = 100000
for name, tgt, scale, dirv in (('hero', (0,0,60), 125, (-0.45,-1,0.12)), ('faces', (-6,-2,72), 46, (-0.35,-1,0.08)),
                              ('back', (0,0,60), 125, (0,1,0.05)), ('bride_side', (0,0,70), 70, (-1,0,0.05))):
    cd.ortho_scale = scale; t = Vector(tgt); cam.location = t + Vector(dirv).normalized()*500
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath = '%s_%s.png' % (OUT, name); bpy.ops.render.render(write_still=True); print('wrote', name, flush=True)
