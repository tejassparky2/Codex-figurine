"""Side views of the kiss and the hands, both figures textured.
blender -b -P render_kiss.py -- <suffix> <out_prefix>"""
import bpy, sys, math
import numpy as np
from pathlib import Path
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; SUF, OUT = a[0], a[1]
J = Path(__file__).resolve().parent
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def s2l(x): return np.where(x <= 0.04045, x/12.92, ((x+0.055)/1.055)**2.4)
import os
for who in os.environ.get('WHO', 'bride,groom').split(','):
    d = np.load(J/('%s%s.npz' % (who, SUF))); v, f, c = d['v'], d['f'], np.clip(d['c']/255.0, 0, 1)
    me = bpy.data.meshes.new(who); me.from_pydata(v.tolist(), [], f.tolist()); me.update()
    ob = bpy.data.objects.new(who, me); bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    col = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    col.data.foreach_set('color', np.concatenate([s2l(c), np.ones((len(c),1))], 1).ravel())
    m = bpy.data.materials.new(who); m.use_nodes = True; nt = m.node_tree
    bs = nt.nodes['Principled BSDF']; at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'Col'
    nt.links.new(at.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.6
    me.materials.append(m)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.render.resolution_x = 800; sc.render.resolution_y = 800
sc.view_settings.view_transform = 'Standard'
sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.85,0.85,0.87,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value = 1.3
for nm, loc, pw in [('K', (60,-250,260), 90000), ('F', (60,250,200), 60000), ('T', (50,0,400), 60000)]:
    L = bpy.data.lights.new(nm, 'AREA'); L.energy = pw; L.size = 200
    o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((50,0,100)) - o.location).to_track_quat('-Z','Y').to_euler()
cd = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.type = 'ORTHO'; cd.clip_start = 1; cd.clip_end = 100000
import os
VIEWS = os.environ.get('VIEWS', 'kiss_A,kiss_B,hands_A,hands_B,full_A').split(',')
ALL = {'kiss_A': ((49, 0, 123), 28, (0,-1,0)), 'kiss_B': ((49, 0, 123), 28, (0,1,0)),
       'hands_A': ((51, 0, 69), 32, (0,-1,0)), 'hands_B': ((51, 0, 69), 32, (0,1,0)),
       'full_A': ((51, 0, 75), 165, (0,-1,0)), 'mid_A': ((51, 0, 72), 60, (0,-1,0)),
       'hands_top': ((51, 0, 69), 34, (0.0001, 0, 1)),
       'hands_low': ((51, 0, 69), 32, (0.0, -0.8, -0.35)), 'hands_front': ((51, 0, 69), 40, (-1, -0.0001, 0)),
       'hands_q1': ((51, 0, 69), 34, (0.0, -0.7, 0.7)), 'hands_q2': ((51, 0, 69), 34, (0.0, 0.7, 0.7))}
for name in VIEWS:
    tgt, scale, dirv = ALL[name]
    cd.ortho_scale = scale; t = Vector(tgt); cam.location = t + Vector(dirv).normalized()*400
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath = '%s_%s.png' % (OUT, name); bpy.ops.render.render(write_still=True)
    print('wrote', sc.render.filepath, flush=True)
