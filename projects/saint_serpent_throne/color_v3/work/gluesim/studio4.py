"""couple_green_saree copy of projects/barista/hero.py with a light backdrop (owner: "Add lights so it looks like art").
Presentation render -- one hero image per variant, for the customer.

Different job from render_lab.py. That one is a flat, even, orthographic light
whose purpose is to let me see which filament a face is in. This one is a
three-quarter perspective on a studio floor with a soft contact shadow, and its
purpose is to make the thing look like an object you would want on a shelf.
Never judge colour from this render -- the falloff hides exactly the speckle
the flat render exists to show.

blender -b -P hero.py -- <npz> <labels.npy> <palette.json> <out.png> [yaw]
"""
import bpy, sys, math, json, os
import numpy as np
from pathlib import Path
from mathutils import Vector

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
GPU = False if os.environ.get('HERO_CPU') == '1' else _use_gpu()   # HERO_CPU=1: 4 GB GPU ran out of memory (2026-11-18)

a = sys.argv[sys.argv.index('--')+1:]
NPZ, LAB, PALJ, OUT = Path(a[0]), Path(a[1]), Path(a[2]), Path(a[3])
YAW = math.radians(float(a[4]) if len(a) > 4 else 26.0)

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
me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); me.set_sharp_from_angle(angle=math.radians(50))
def s2l(x): return x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4
for h in PAL:
    m = bpy.data.materials.new(h); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[s2l(int(h[i:i+2],16)/255) for i in (1,3,5)], 1.0)
    b.inputs['Roughness'].default_value = 0.55          # printed PLA, not plastic toy
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.35
    if h.upper() == "#D4AF37":   # silk gold: metallic sheen (owner: gold must read gold, not yellow)
        b.inputs["Metallic"].default_value = 0.8; b.inputs["Roughness"].default_value = 0.32
    me.materials.append(m)
me.polygons.foreach_set('material_index', lab.astype(np.int32)); me.update()

H = float(v[:,2].max())
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'GPU' if GPU else 'CPU'; sc.cycles.samples = int(os.environ.get('HERO_SAMPLES','420')); sc.cycles.use_denoising = True
if os.environ.get('HERO_DENOISE_CPU') == '1':
    sc.cycles.denoising_use_gpu = False      # 4 GB laptop GPU: OIDN on GPU ran out of memory on a 2M-face scene (2026-11-18)
sc.render.resolution_x = int(1600*float(os.environ.get('HERO_RES','1'))); sc.render.resolution_y = int(2000*float(os.environ.get('HERO_RES','1')))
sc.view_settings.view_transform = os.environ.get('HERO_VIEW', 'Standard')
if os.environ.get('HERO_LOOK'): sc.view_settings.look = os.environ['HERO_LOOK']
sc.view_settings.exposure = float(os.environ.get('HERO_EXPOSURE', '0'))
# Backdrop: a vertical gradient in the world, and a floor that is a SHADOW
# CATCHER rather than a surface. Every version of a real floor -- a plane, then
# a cyclorama at three radii -- left a hard tonal seam just behind the feet,
# because the curve meant to hide it subtends almost no screen space from a
# camera this close. Catching only the shadow removes the seam by removing the
# floor: what grounds the figure is the contact shadow, which was doing the
# work anyway.
sc.world.use_nodes = True
wn = sc.world.node_tree
for nd in list(wn.nodes):
    if nd.type != 'OUTPUT_WORLD': wn.nodes.remove(nd)
bg = wn.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 1.0
ramp = wn.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position = 0.05
ramp.color_ramp.elements[0].color = (0.80, 0.80, 0.81, 1)   # light backdrop like the customer art
ramp.color_ramp.elements[1].position = 0.95
ramp.color_ramp.elements[1].color = (0.97, 0.97, 0.975, 1)
sep = wn.nodes.new('ShaderNodeSeparateXYZ')
tex = wn.nodes.new('ShaderNodeTexCoord')
wn.links.new(tex.outputs['Window'], sep.inputs['Vector'])
wn.links.new(sep.outputs['Y'], ramp.inputs['Fac'])
wn.links.new(ramp.outputs['Color'], bg.inputs['Color'])
wn.links.new(bg.outputs['Background'], wn.nodes['World Output'].inputs['Surface'])

_PLANE = float(os.environ.get('HERO_PLANE', '6000'))
_FLOOR = os.environ.get('HERO_FLOOR', 'catcher')    # catcher (default) | real | none
if _PLANE > 0: bpy.ops.mesh.primitive_plane_add(size=_PLANE, location=(0, 0, 0))
if _PLANE > 0:
    floor = bpy.context.active_object
    if _FLOOR == 'catcher': floor.is_shadow_catcher = True
    else:
        fm = bpy.data.materials.new('floor'); fm.use_nodes = True
        fb = fm.node_tree.nodes['Principled BSDF']
        fb.inputs['Base Color'].default_value = (0.62, 0.63, 0.65, 1)
        fb.inputs['Roughness'].default_value = 0.55
        floor.data.materials.append(fm)

aim = Vector((0, 0, H*0.52))
for nm, loc, pw, sz in [('Key',  ( 210, -260,  290), 900000, 190),
                        ('Fill', (-250, -150,  150), 260000, 260),
                        ('Rim',  (  60,  250,  260), 520000, 160),
                        ('Cove', (   0,  620,  520), 700000, 700),
                        ('Top',  ( -40,  -40,  420), 300000, 320)]:
    L = bpy.data.lights.new(nm, 'AREA'); L.energy = pw * float(os.environ.get('HERO_LIGHT', '1')) * (float(os.environ.get('HERO_KEY', '1')) if nm == 'Key' else 1.0); L.size = sz
    o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(aim) - o.location).to_track_quat('-Z','Y').to_euler()

cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd)
sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 1.0; cd.clip_end = 200000.0   # scene is in mm: the 1000-unit default clipped the floor 100 mm behind the figure
cd.type = 'PERSP'; cd.lens = 110                       # long lens: no caricature distortion
dist = 900.0
# Camera near the figure's own eye height, tilted a little down. Low to the
# ground the floor compresses to a sliver and the cove's base lands right at
# the feet as a hard line; from up here the floor opens into a soft band.
_TILT = math.radians(float(os.environ.get('HERO_TILT_DEG', '2.5')))
CAM_Z = aim.z + dist*math.tan(_TILT)        # look down past the frame's half-height, so no horizon
cam.location = aim + Vector((dist*math.sin(YAW), -dist*math.cos(YAW), CAM_Z - aim.z))
cam.rotation_euler = (math.pi/2 - math.atan2(CAM_Z - aim.z, dist), 0, YAW)
# Frame it: fit the lens so the silhouette fills the height, then centre with
# sensor shift rather than by moving the camera, so the three-quarter angle and
# the perspective stay exactly as set.
import bpy_extras
pts = [Vector((float(x), float(y), float(z))) for x, y, z in v[::499]]
# HERO_SHOTS="name:yaw:x0,x1,y0,y1,z0,z1;..." = close-ups (one face per shot) instead of the 4 sides; the model turns by yaw, the box is in model mm
SHOTS = [q.split(':') for q in os.environ.get('HERO_SHOTS', '').split(';') if q]
def shot_pts(y, b):
    b = [float(q) for q in b.split(',')]; m = (v[:, 0] > b[0]) & (v[:, 0] < b[1]) & (v[:, 1] > b[2]) & (v[:, 1] < b[3]) & (v[:, 2] > b[4]) & (v[:, 2] < b[5]); c, n = math.cos(math.radians(float(y))), math.sin(math.radians(float(y)))
    return [Vector((float(c*q[0] - n*q[1]), float(n*q[0] + c*q[1]), float(q[2]))) for q in v[m][::97]]
def extent():
    bpy.context.view_layer.update()
    us = [bpy_extras.object_utils.world_to_camera_view(sc, cam, p) for p in pts]
    return (min(u.x for u in us), max(u.x for u in us),
            min(u.y for u in us), max(u.y for u in us))
MARGIN = 0.075
def fit():
  global pts
  for _ in range(5):
      lo, hi = 40.0, 1500.0 if SHOTS else 320.0
      for _ in range(30):
          mid = (lo + hi)/2; cd.lens = mid
          x0, x1, y0, y1 = extent()
          w, h = x1 - x0, y1 - y0
          if w <= 1 - 2*MARGIN and h <= 1 - 2*MARGIN: lo = mid
          else: hi = mid
      cd.lens = lo
      for _ in range(12):
          x0, x1, y0, y1 = extent()
          dx, dy = 0.5 - (x0+x1)/2, 0.5 - (y0+y1)/2
          if abs(dx) < 0.0015 and abs(dy) < 0.0015: break
          asp = sc.render.resolution_y / sc.render.resolution_x
          cd.shift_x -= dx/asp if asp > 1 else dx
          cd.shift_y -= dy if asp > 1 else dy*asp
fit()
x0, x1, y0, y1 = extent()
print('frame: lens %.1f mm  shift %.3f %.3f  x %.3f..%.3f  y %.3f..%.3f'
      % (cd.lens, cd.shift_x, cd.shift_y, x0, x1, y0, y1), flush=True)
sc.render.image_settings.file_format = 'PNG'
if 'HERO_BOUNCE' in os.environ: sc.cycles.diffuse_bounces = int(os.environ['HERO_BOUNCE'])      # 0 = no coloured light from one garment onto the next (looks like a colour leak)
for nm, y, b in SHOTS:
    pts = shot_pts(y, b); cd.shift_x = cd.shift_y = 0; fit(); ob.rotation_euler = (0, 0, math.radians(float(y))); sc.render.filepath = str(OUT.resolve()) + f'_{nm}.png'; bpy.ops.render.render(write_still=True); print('wrote', nm, 'lens', round(cd.lens), flush=True)
for nm, y in () if SHOTS else (('front', 0), ('right', 90), ('back', 180), ('left', -90)):      # the model turns, camera + lens + lights stay locked
    ob.rotation_euler = (0, 0, math.radians(y)); sc.render.filepath = str(OUT.resolve()) + f'_{nm}.png'; bpy.ops.render.render(write_still=True); print('wrote', nm, flush=True)
