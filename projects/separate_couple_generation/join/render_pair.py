"""Render both figures together, textured, close on the kiss, from several sides.

blender -b -P render_pair.py -- <suffix> <out_prefix> [cycles samples]
"""
import bpy, sys, math, json
import numpy as np
from pathlib import Path
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]
SUF, OUT = a[0], a[1]; SAMPLES = int(a[2]) if len(a) > 2 else 64
ONLY = a[3].split(',') if len(a) > 3 else None
J = Path(__file__).resolve().parent
lm = json.loads((J/'landmarks.json').read_text()); fg = np.array(lm['groom_facing'])
pk = json.loads((J/'picks.json').read_text())
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def s2l(x): return np.where(x <= 0.04045, x/12.92, ((x+0.055)/1.055)**2.4)
for who in ('bride', 'groom'):
    d = np.load(J/('%s%s.npz' % (who, SUF)))
    v, f, c = d['v'], d['f'], np.clip(d['c']/255.0, 0, 1)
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
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x = 760; sc.render.resolution_y = 760
sc.view_settings.view_transform = 'Standard'
sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.85,0.85,0.87,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value = 1.2
tgt = Vector(((np.array(pk['groom_lips_front']) + np.array(pk['bride_forehead']))/2).tolist()) + Vector((0,0,2.5))
for nm, loc, pw in [('K', (120,-160,260), 90000), ('F', (-200,120,200), 50000), ('T', (0,0,400), 60000)]:
    L = bpy.data.lights.new(nm, 'AREA'); L.energy = pw; L.size = 200
    o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (tgt - o.location).to_track_quat('-Z','Y').to_euler()
cd = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.type = 'ORTHO'; cd.ortho_scale = 26
side = Vector((fg[1], -fg[0], 0))          # perpendicular to the kiss line
views = {'sideA': side, 'sideB': -side, 'over': (side*0.6 + Vector((0,0,0.8))).normalized(),
         'threeq': (side*0.8 + Vector((-fg[0], -fg[1], 0))*0.6).normalized()}
for name, dirv in views.items():
    if ONLY and name not in ONLY: continue
    cam.location = tgt + dirv*300
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath = '%s_%s.png' % (OUT, name); bpy.ops.render.render(write_still=True)
    print('wrote', sc.render.filepath, flush=True)
