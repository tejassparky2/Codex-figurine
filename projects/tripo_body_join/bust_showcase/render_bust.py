"""Customer turnaround + hero of the Tripo bust v1 (regen/v1/bust.glb) with its own texture.
One locked orthographic frame for all four sides. CPU until the NVIDIA driver is >= 580.
blender -b -P render_bust.py -- <glb> <out_dir>"""
import bpy, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; GLB, OUT = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in objs:
    for p in o.data.polygons: p.use_smooth = True
if os.environ.get('CLAY'):
    clay = bpy.data.materials.new('clay'); clay.use_nodes = True
    clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.75, 0.75, 0.75, 1)
    for o in objs:
        o.data.materials.clear(); o.data.materials.append(clay)
pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
mid = (lo + hi)/2; H = hi.z - lo.z; R = max(hi.x - lo.x, hi.y - lo.y, H)
print('bbox', tuple(round(x, 3) for x in lo), tuple(round(x, 3) for x in hi), flush=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.refresh_devices()
    for d in pr.devices: d.use = d.type in ('OPTIX', 'CPU')   # GPU + CPU together (user, 2026-11-18)
    sc.cycles.device = 'GPU' if pr.has_active_device() else 'CPU'
except Exception: sc.cycles.device = 'CPU'
print('cycles device', sc.cycles.device, flush=True)
sc.cycles.samples = int(os.environ.get('SAMPLES', '96')); sc.cycles.use_denoising = True
sc.render.resolution_x = int(os.environ.get('RES', '1200')); sc.render.resolution_y = int(os.environ.get('RES', '1200'))
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.86, 0.87, 0.89, 1); bg.inputs[1].default_value = 0.9
for nm, d, pw, sz in (('Key', (-0.8, -1.0, 0.9), 5.0, 1.2), ('Fill', (1.0, -0.6, 0.3), 2.2, 1.6), ('Rim', (0.3, 1.0, 0.8), 3.0, 1.0)):
    L = bpy.data.lights.new(nm, 'AREA'); L.energy = pw*R*R*25*(0.35 if os.environ.get('CLAY') else 1.0);  # CLAYK L.size = sz*R
    o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o)
    o.location = mid + Vector(d).normalized()*R*2.5
    o.rotation_euler = (mid - o.location).to_track_quat('-Z', 'Y').to_euler()
cd = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.type = 'ORTHO'; cd.clip_start = 0.001*R; cd.clip_end = 100*R
cd.ortho_scale = 1.12*R
VIEWS = os.environ.get('VIEWS', 'front,right,back,left,hero').split(',')
PRE = os.environ.get('PREFIX', 'bust')
for ang, name in ((0, 'front'), (90, 'right'), (180, 'back'), (270, 'left'), (-28, 'hero')):
    if name not in VIEWS: continue
    t = math.radians(ang); el = math.radians(8 if name == 'hero' else 0)
    dirv = Vector((math.sin(t)*math.cos(el), -math.cos(t)*math.cos(el), math.sin(el)))
    cam.location = mid + dirv*R*4
    cam.rotation_euler = (mid - cam.location).to_track_quat('-Z', 'Y').to_euler()
    if name == 'hero':
        sc.cycles.samples = int(os.environ.get('HERO_SAMPLES', '160')); sc.render.resolution_y = 1400; cd.ortho_scale = 1.02*R
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (PRE, name))
    bpy.ops.render.render(write_still=True); print('wrote', name, flush=True)
