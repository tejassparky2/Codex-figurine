"""Cycles render of the quantised model with one flat material per filament.
Usage: blender -b -P render_lab.py -- <npz> <labels.npy> <palette.json> <out.png> <mode> [yaw]"""
import bpy, sys, math, json
import numpy as np
from pathlib import Path
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]
NPZ, LAB, PALJ, OUT, MODE = Path(a[0]), Path(a[1]), Path(a[2]), Path(a[3]), a[4]
YAW = math.radians(float(a[5])) if len(a) > 5 else 0.0
d = np.load(NPZ); v = d['v'].astype(np.float64); f = d['f'].astype(np.int64)
lab = np.load(LAB); PAL = json.loads(PALJ.read_text())['palette']
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
me = bpy.data.meshes.new('M'); me.from_pydata(v.tolist(), [], f.tolist()); me.update()
ob = bpy.data.objects.new('M', me); bpy.context.scene.collection.objects.link(ob)
for p in me.polygons: p.use_smooth = True
def s2l(x): return x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4
for h in PAL:
    m = bpy.data.materials.new(h); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    rgb = [s2l(int(h[i:i+2],16)/255) for i in (1,3,5)]
    b.inputs['Base Color'].default_value = (*rgb, 1.0)
    b.inputs['Roughness'].default_value = 0.68
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.22
    me.materials.append(m)
me.polygons.foreach_set('material_index', lab.astype(np.int32))
me.update()
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 110; sc.cycles.use_denoising = True
sc.render.resolution_x = 1100; sc.render.resolution_y = 1100
sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.9,0.9,0.9,1)
sc.view_settings.view_transform = 'Standard'
for nm, loc, pw, sz in [('Key',(120,-160,210),150000,140),('Fill',(-150,-90,140),60000,160),
                        ('Rim',(40,170,190),90000,120)]:
    L = bpy.data.lights.new(nm,'AREA'); L.energy = pw; L.size = sz
    o = bpy.data.objects.new(nm,L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0,0,110)) - o.location).to_track_quat('-Z','Y').to_euler()
cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd)
sc.collection.objects.link(cam); sc.camera = cam; cd.type = 'ORTHO'
H = v[:,2].max()
if MODE == 'head':
    ctr = Vector((0.0, 0.0, H - 0.145*H)); cd.ortho_scale = 0.30*H
elif MODE == 'torso':
    ctr = Vector((0.0, 0.0, H*0.60)); cd.ortho_scale = 0.56*H
else:
    ctr = Vector((0.0, 0.0, H/2)); cd.ortho_scale = H*1.05
cam.location = ctr + Vector((600*math.sin(YAW), -600*math.cos(YAW), 0))
cam.rotation_euler = (math.pi/2, 0, YAW)
sc.render.filepath = str(OUT); sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
