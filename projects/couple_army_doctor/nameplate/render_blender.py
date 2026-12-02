"""Photo-style render of the name plate in a plain light studio (Blender Cycles; owner: no wood). Run:
blender --background --python render_blender.py  -> out/Nameplate-desk.png, out/Nameplate-desk-front.png"""
import bpy, math, os
D = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(D, 'out', 'blend')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:
    pref = bpy.context.preferences.addons['cycles'].preferences; pref.compute_device_type = 'OPTIX'; pref.get_devices()
    for d in pref.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('GPU setup failed', e)
sc.cycles.samples = 160; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 2000, 1250
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast' if False else 'None'
def mat(name, rgb, rough=0.42, spec=0.4):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = spec
    return m
def srgb(h): return [((int(h[i:i+2], 16)/255 + 0.055)/1.055)**2.4 for i in (1, 3, 5)]
M = {'body': mat('blue', srgb('#1E4FA8')), 'plaque_blue': mat('blue2', srgb('#1E4FA8')),
     'plaque_white': mat('white', srgb('#F1ECE1'), 0.38), 'plaque_red': mat('red', srgb('#BB1E10'), 0.38)}
for nm, m in M.items():
    bpy.ops.wm.obj_import(filepath=os.path.join(B, nm + '.obj'), forward_axis='Y', up_axis='Z')
    ob = bpy.context.selected_objects[0]; ob.data.materials.append(m)
    ob.scale = (0.001, 0.001, 0.001)                       # mm -> m
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
# plain studio backdrop (owner 2026-11-28: no wood): one light grey sweep, floor curving up into the wall
import bmesh
me = bpy.data.meshes.new('sweep'); bm = bmesh.new(); R = 0.25; prof = []
for i in range(25):
    t = i / 24 * (math.pi / 2); prof.append((0.25 - R * math.sin(t) * 0 + 0.0, 0.25 + R * math.sin(t), R - R * math.cos(t)))
prof = [(-0.8, 0.0)] + [(0.25 + R * math.sin(i / 24 * math.pi / 2), R - R * math.cos(i / 24 * math.pi / 2)) for i in range(25)] + [(0.5, 1.0)]
rows = []
for x in (-1.0, 1.0):
    rows.append([bm.verts.new((x, y, z)) for y, z in prof])
for j in range(len(prof) - 1):
    bm.faces.new((rows[0][j], rows[1][j], rows[1][j + 1], rows[0][j + 1]))
bm.to_mesh(me); bm.free(); sweep = bpy.data.objects.new('sweep', me); bpy.context.collection.objects.link(sweep)
sweep.data.materials.append(mat('backdrop', srgb('#E7E7E9'), 0.85, 0.15))
bpy.context.view_layer.objects.active = sweep; bpy.ops.object.shade_smooth()
# lights: big soft key from front-left above, fill from right, rim from behind
def area(loc, rot, power, size, col=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot); l = bpy.context.active_object
    l.data.energy = power; l.data.size = size; l.data.color = col; return l
area((-0.35, -0.45, 0.45), (math.radians(55), 0, math.radians(-35)), 9, 0.6, (1, 0.97, 0.92))
area((0.45, -0.3, 0.25), (math.radians(65), 0, math.radians(55)), 3, 0.5, (0.92, 0.95, 1))
area((0.0, 0.35, 0.4), (math.radians(-50), 0, 0), 2.5, 0.4)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.12
def shot(name, loc, target, lens, fstop):
    bpy.ops.object.camera_add(location=loc); cam = bpy.context.active_object; sc.camera = cam; cam.data.lens = lens
    bpy.ops.object.empty_add(location=target); tg = bpy.context.active_object
    c = cam.constraints.new('TRACK_TO'); c.target = tg; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    cam.data.dof.use_dof = True; cam.data.dof.focus_object = tg; cam.data.dof.aperture_fstop = fstop
    sc.render.filepath = os.path.join(D, 'out', name); bpy.ops.render.render(write_still=True)
shot('Nameplate-desk.png', (-0.22, -0.45, 0.16), (0.0, -0.005, 0.022), 70, 5.6)
shot('Nameplate-desk-front.png', (0.0, -0.62, 0.15), (0.0, -0.005, 0.022), 85, 8.0)
print('rendered')
