"""Four-side turnaround at hero quality: front, right, back, left.

One Blender session for all four, so the mesh loads once, and -- the point of
doing it this way -- ONE lens shared by every view. Fitting each angle
separately makes the figure a different size in each frame, which is useless as
a turnaround: the customer cannot compare the back to the front if the back is
8% bigger.

So: fit the lens on whichever angle is widest, then lock it and only recentre
per view.

blender -b -P sheet.py -- <npz> <labels.npy> <palette.json> <out_prefix>
"""
import bpy, sys, math, json, os
import numpy as np
from pathlib import Path
from mathutils import Vector
import bpy_extras

# OPTIX on the RTX if it is there. On CPU this scene is ~3 minutes a view at
# 1.89M triangles; on the GPU it is well under one.
def _use_gpu():
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX', 'CUDA'):
            prefs.compute_device_type = t
            prefs.get_devices()
            if any(d.type == t for d in prefs.devices):
                for d in prefs.devices: d.use = (d.type in (t, 'CPU'))   # GPU + CPU together (user, 2026-11-18)
                print('rendering on %s' % t, flush=True)
                return True
    except Exception as e:
        print('no GPU (%s), falling back to CPU' % e, flush=True)
    return False
GPU = _use_gpu()

a = sys.argv[sys.argv.index('--')+1:]
NPZ, LAB, PALJ, PREFIX = Path(a[0]), Path(a[1]), Path(a[2]), a[3]
ANGLES = [tuple([int(a.split(':')[0]), a.split(':')[1]]) for a in os.environ.get('SHEET_ANGLES', '0:front,90:right,180:back,270:left').split(',')]

d = np.load(NPZ); v = d['v'].astype(np.float64); f = d['f'].astype(np.int64)
lab = np.load(LAB); PAL = json.loads(PALJ.read_text())['palette']
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
# bulk numpy load: from_pydata(v.tolist()) spent minutes on the CPU at 2.6M faces, which is why the GPU
# never seemed to help; this takes ~2 s
me = bpy.data.meshes.new('M')
me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel())
me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel())
me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32))
me.update(calc_edges=True)
ob = bpy.data.objects.new('M', me); bpy.context.scene.collection.objects.link(ob)
for p in me.polygons: p.use_smooth = True
def s2l(x): return x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4
for h in PAL:
    m = bpy.data.materials.new(h); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[s2l(int(h[i:i+2],16)/255) for i in (1,3,5)], 1.0)
    b.inputs['Roughness'].default_value = 0.55
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.35
    me.materials.append(m)
me.polygons.foreach_set('material_index', lab.astype(np.int32)); me.update()

H = float(v[:,2].max())
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'GPU' if GPU else 'CPU'; sc.cycles.samples = int(os.environ.get('HERO_SAMPLES','380')); sc.cycles.use_denoising = True
sc.render.resolution_x = int(os.environ.get("SHEET_W","1200")); sc.render.resolution_y = int(os.environ.get("SHEET_H","1600"))
sc.view_settings.view_transform = 'Standard'
sc.world.use_nodes = True
wn = sc.world.node_tree
for nd in list(wn.nodes):
    if nd.type != 'OUTPUT_WORLD': wn.nodes.remove(nd)
bg = wn.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 1.0
ramp = wn.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position = 0.05
ramp.color_ramp.elements[0].color = (0.60, 0.615, 0.645, 1)
ramp.color_ramp.elements[1].position = 0.95
ramp.color_ramp.elements[1].color = (0.90, 0.905, 0.915, 1)
sep = wn.nodes.new('ShaderNodeSeparateXYZ'); tex = wn.nodes.new('ShaderNodeTexCoord')
wn.links.new(tex.outputs['Window'], sep.inputs['Vector'])
wn.links.new(sep.outputs['Y'], ramp.inputs['Fac'])
wn.links.new(ramp.outputs['Color'], bg.inputs['Color'])
wn.links.new(bg.outputs['Background'], wn.nodes['World Output'].inputs['Surface'])
_PLANE = float(os.environ.get('HERO_PLANE', '6000'))
_FLOOR = os.environ.get('HERO_FLOOR', 'catcher')    # catcher (default) | real | none
if _PLANE > 0: bpy.ops.mesh.primitive_plane_add(size=_PLANE, location=(0, 0, 0))
if _PLANE > 0:
    _fl = bpy.context.active_object
    if _FLOOR == 'catcher': _fl.is_shadow_catcher = True
    else:
        fm = bpy.data.materials.new('floor'); fm.use_nodes = True
        fb = fm.node_tree.nodes['Principled BSDF']
        fb.inputs['Base Color'].default_value = (0.62, 0.63, 0.65, 1)
        fb.inputs['Roughness'].default_value = 0.55
        _fl.data.materials.append(fm)

aim = Vector((0, 0, H*0.52))
LIGHTS = [('Key',  ( 210, -260,  290), 900000, 190),
          ('Fill', (-250, -150,  150), 260000, 260),
          ('Rim',  (  60,  250,  260), 520000, 160),
          ('Top',  ( -40,  -40,  420), 300000, 320)]
lamps = []
for nm, loc, pw, sz in LIGHTS:
    L = bpy.data.lights.new(nm, 'AREA'); L.energy = pw; L.size = sz
    o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o)
    lamps.append((o, Vector(loc)))
cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd)
sc.collection.objects.link(cam); sc.camera = cam
cd.type = 'PERSP'
cd.clip_start = 1.0; cd.clip_end = 200000.0   # scene is in mm: the 1000-unit default clipped the floor 100 mm behind the figure
dist = 900.0
_TILT = math.radians(float(os.environ.get('HERO_TILT_DEG', '2.5')))
CAM_Z = aim.z + dist*math.tan(_TILT)        # no horizon in frame: the floor IS the backdrop
pts = [Vector((float(x), float(y), float(z))) for x, y, z in v[::499]]

def place(yaw_deg):
    """Camera and lights orbit together, so every view is lit the same way."""
    y = math.radians(yaw_deg)
    cam.location = aim + Vector((dist*math.sin(y), -dist*math.cos(y), CAM_Z - aim.z))
    cam.rotation_euler = (math.pi/2 - math.atan2(CAM_Z - aim.z, dist), 0, y)
    for (o, loc), (nm, _, _, _) in zip(lamps, LIGHTS):
        o.location = Vector((loc.x*math.cos(y) - loc.y*math.sin(y),
                             loc.x*math.sin(y) + loc.y*math.cos(y), loc.z))
        o.rotation_euler = (aim - o.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()

def extent():
    bpy.context.view_layer.update()
    us = [bpy_extras.object_utils.world_to_camera_view(sc, cam, p) for p in pts]
    return (min(u.x for u in us), max(u.x for u in us),
            min(u.y for u in us), max(u.y for u in us))

MARGIN = 0.05
lens = 1e9
for deg, _ in ANGLES:                       # tightest lens across all four views
    place(deg); cd.shift_x = cd.shift_y = 0.0
    lo, hi = 40.0, 320.0
    for _ in range(30):
        mid = (lo+hi)/2; cd.lens = mid
        x0, x1, y0, y1 = extent()
        if (x1-x0) <= 1-2*MARGIN and (y1-y0) <= 1-2*MARGIN: lo = mid
        else: hi = mid
    lens = min(lens, lo)
cd.lens = lens
print('locked lens %.1f mm for all four views' % lens, flush=True)

asp = sc.render.resolution_y / sc.render.resolution_x
for deg, name in ANGLES:
    place(deg); cd.shift_x = cd.shift_y = 0.0
    for _ in range(14):
        x0, x1, y0, y1 = extent()
        dx, dy = 0.5 - (x0+x1)/2, 0.5 - (y0+y1)/2
        if abs(dx) < 0.0015 and abs(dy) < 0.0015: break
        cd.shift_x -= dx/asp; cd.shift_y -= dy
        bpy.context.view_layer.update()
    out = '%s_%s.png' % (PREFIX, name)
    sc.render.filepath = out; sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    print('wrote %s' % out, flush=True)
