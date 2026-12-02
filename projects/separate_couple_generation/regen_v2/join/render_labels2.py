"""Close-ups of the QUANTISED couple (flat filament colour per face), Cycles.
blender -b -P render_labels.py -- <labels.npy> <out_prefix> [views]"""
import bpy, sys, os, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; LAB, OUT = a[0], a[1]
VIEWS = (a[2] if len(a) > 2 else 'kissA,kissB,bfaceQ,gfaceQ,handsA').split(',')
from pathlib import Path
J = Path(__file__).resolve().parent
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
d = np.load(J/os.environ.get('NPZ','couple_fused.npz')); v, f = d['v'], d['f']; lab = np.load(LAB)
import os
if os.environ.get('ONLY'):
    w = int(os.environ['ONLY']); fw = np.load(J/os.environ['FW']) if os.environ.get('FW') else np.round(d['who'][f].mean(1)).astype(int); keep = fw == w
    f, lab = f[keep], lab[keep]
PAL = ['#F4F2ED', '#3B281D', '#B5212B', '#1E3A9E', '#E8A87C', '#D4A72C']
me = bpy.data.meshes.new('c'); me.from_pydata(v.tolist(), [], f.tolist()); me.update()
ob = bpy.data.objects.new('c', me); bpy.context.scene.collection.objects.link(ob)
def s2l(x): return x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4
for h in PAL:
    m = bpy.data.materials.new(h); m.use_nodes = True
    rgb = [s2l(int(h[i:i+2], 16)/255) for i in (1,3,5)]
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rgb, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.55
    me.materials.append(m)
me.polygons.foreach_set('material_index', lab.astype(np.int32))
me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.cycles.use_denoising = True
sc.render.resolution_x = 800; sc.render.resolution_y = 800; sc.view_settings.view_transform = 'Standard'
sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.85,0.85,0.87,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value = 1.3
for nm, loc, pw in [('K', (60,-250,260), 90000), ('F', (60,250,200), 60000), ('T', (50,0,400), 60000), ('X', (-250,0,200), 50000), ('X2', (350,0,200), 50000)]:
    L = bpy.data.lights.new(nm, 'AREA'); L.energy = pw; L.size = 200
    o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((50,0,100)) - o.location).to_track_quat('-Z','Y').to_euler()
cd = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.type = 'ORTHO'; cd.clip_start = 1; cd.clip_end = 100000
ALL = {'kissA': ((50, 0, 128), 34, (0,-1,0)), 'kissB': ((50, 0, 128), 34, (0,1,0)),
       'bfaceQ': ((46, 0, 120), 24, (0.7,-0.7,0.05)), 'gfaceQ': ((54, 0, 133), 26, (-0.7,-0.7,0.05)),
       'bfaceQ2': ((46, 0, 120), 24, (0.7,0.7,0.05)), 'gfaceQ2': ((54, 0, 133), 26, (-0.7,0.7,0.05)),
       'handsA': ((51, 0, 72), 60, (0,-1,0)), 'gfront': ((48, 0, 130), 16, (-1,0.0001,0)), 'geyes': ((48, 0, 128.8), 9, (-1,0.0001,0.15)), 'beyes': ((46, 0, 116.2), 9, (1,0.0001,0.15)), 'gside': ((48, 0, 130), 16, (0,-1,0)), 'bfront': ((46, 0, 119), 16, (1,0.0001,0))}
for name in VIEWS:
    tgt, scale, dirv = ALL[name]
    cd.ortho_scale = scale; t = Vector(tgt); cam.location = t + Vector(dirv).normalized()*400
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath = '%s_%s.png' % (OUT, name); bpy.ops.render.render(write_still=True)
    print('wrote', sc.render.filepath, flush=True)
