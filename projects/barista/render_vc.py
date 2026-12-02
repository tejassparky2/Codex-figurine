"""Cycles render of a vertex-coloured npz mesh. Usage: blender -b -P render_vc.py -- <npz> <out.png> <mode>"""
import bpy, sys, math
import numpy as np
from pathlib import Path
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
NPZ, OUT, MODE = Path(argv[0]), Path(argv[1]), (argv[2] if len(argv) > 2 else 'full')
YAW = math.radians(float(argv[3])) if len(argv) > 3 else 0.0

d = np.load(NPZ); v = d['v'].astype(np.float64); f = d['f'].astype(np.int64); c = d['c'].astype(np.float64)/255.0
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
me = bpy.data.meshes.new('M'); me.from_pydata(v.tolist(), [], f.tolist()); me.update()
ob = bpy.data.objects.new('M', me); bpy.context.scene.collection.objects.link(ob)
for p in me.polygons: p.use_smooth = True
def s2l(x): return np.where(x <= 0.04045, x/12.92, ((x + 0.055)/1.055)**2.4)
lin = s2l(c)
col = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
col.data.foreach_set('color', np.concatenate([lin, np.ones((len(lin),1))], 1).ravel())
m = bpy.data.materials.new('vc'); m.use_nodes = True
nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'Col'
nt.links.new(at.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.62
if 'Specular IOR Level' in bsdf.inputs: bsdf.inputs['Specular IOR Level'].default_value = 0.25
me.materials.append(m)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 90; sc.cycles.use_denoising = True
sc.render.resolution_x = 1000; sc.render.resolution_y = 1000
sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.92,0.92,0.92,1)
sc.view_settings.view_transform = 'Standard'
for name, loc, power, size in [('Key',(120,-160,210),150000,140),
                               ('Fill',(-150,-90,140),60000,160),
                               ('Rim',(40,170,190),90000,120)]:
    L = bpy.data.lights.new(name,'AREA'); L.energy = power; L.size = size
    o = bpy.data.objects.new(name,L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0,0,110)) - o.location).to_track_quat('-Z','Y').to_euler()
cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd)
sc.collection.objects.link(cam); sc.camera = cam; cd.type = 'ORTHO'
H = v[:,2].max()
if MODE == 'head':
    ztop = H; zlo = H - 0.30*H
    ctr = Vector((0.0, 0.0, (ztop+zlo)/2)); cd.ortho_scale = 0.34*H
else:
    ctr = Vector((0.0, 0.0, H/2)); cd.ortho_scale = H*1.06
cam.location = ctr + Vector((600*math.sin(YAW), -600*math.cos(YAW), 0))
cam.rotation_euler = (math.pi/2, 0, YAW)
sc.render.filepath = str(OUT); sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print('wrote', OUT, flush=True)
