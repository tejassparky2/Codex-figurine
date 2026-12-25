"""mock.py (Blender) : the black box with sticker, name seal and card on a plain light sweep.  blender -b --factory-startup -P mock.py -- OUT.png"""
import bpy, math, sys; from pathlib import Path; from mathutils import Vector
W = Path(__file__).resolve().parent / 'w'; OUT = sys.argv[-1]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; k = .01      # 1 unit = 100 mm
def mat(n, col, rough, spec=.5, img=None, metal=0.):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Specular IOR Level'].default_value = spec
    if img: t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(img)); m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m
def slab(n, x, y, z, m, bev=.0, loc=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.name = n; o.scale = (x, y, z); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(m)
    if bev: q = o.modifiers.new('b', 'BEVEL'); q.width = bev; q.segments = 4; bpy.ops.object.shade_smooth(); o.modifiers.new('w', 'WEIGHTED_NORMAL')
    return o
def sheet(n, w, h, img, rough, circle=False, bleed=3., thick=.12):
    """a print of w x h mm lying in XY, face up, centred at 0; its UV leaves the bleed out"""
    N = 96; P = [(math.cos(2 * math.pi * i / N) * w / 2, math.sin(2 * math.pi * i / N) * h / 2) for i in range(N)] if circle else [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    me = bpy.data.meshes.new(n); me.from_pydata([(x * k, y * k, 0) for x, y in P], [], [list(range(len(P)))]); uv = me.uv_layers.new(name='u')
    for i, l in enumerate(me.loops): x, y = P[l.vertex_index]; uv.data[i].uv = ((x + w / 2 + bleed) / (w + 2 * bleed), (y + h / 2 + bleed) / (h + 2 * bleed))
    o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); me.materials.append(mat(n, (1, 1, 1), rough, .4, img)); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = thick * k; s.offset = 1; return o
S = 228 * k; blk = mat('black paper', (.010, .010, .011), .72, .22); seam = mat('seam', (.002, .002, .002), .9, 0.)
slab('box', S, S, S, blk, .018, (0, 0, S / 2)); slab('seam', S * .996, .008, .006, seam, 0, (0, 0, S - .0022))
for s_ in (-1, 1): slab('edge', .006, S * .002 + .004, S, seam, 0, (s_ * S / 2 * .985, -S / 2 + .001, S / 2)) if 0 else None
st = sheet('sticker', 80, 80, W / 'Yours3D-sticker-round-80mm-1.png', .42, True); st.location = (0, 0, S + .0012)
se = sheet('seal', 90, 34, W / 'Seal-Arjun-1.png', .42); se.rotation_euler = (math.pi / 2, 0, 0); se.location = (0, -S / 2 - .0012, S * .5)
c1 = sheet('card back', 139, 107, W / 'Card-Arjun-2.png', .55, thick=.4); c1.rotation_euler = (math.radians(76), 0, math.radians(-14)); c1.location = (2.35, -1.05, .535 * math.sin(math.radians(76)) + .004)
pr = slab('prop', .9, .02, .9, mat('w', (.8, .78, .74), .8), 0, (0, 0, 0)); bpy.data.objects.remove(pr)
c2 = sheet('card front', 139, 107, W / 'Card-Arjun-1.png', .38, thick=.4); c2.rotation_euler = (0, 0, math.radians(9)); c2.location = (1.42, -2.32, .006)
# sweep
import bmesh; me = bpy.data.meshes.new('sweep'); bm = bmesh.new(); prof = [(-9, 0), (5, 0)] + [(5 + 3 * math.sin(a), 3 - 3 * math.cos(a)) for a in [i * math.pi / 24 for i in range(1, 13)]] + [(8, 14)]
v = [[bm.verts.new((x, y, z)) for y, z in prof] for x in (-22, 22)]; [bm.faces.new((v[0][i], v[1][i], v[1][i + 1], v[0][i + 1])) for i in range(len(prof) - 1)]; bm.to_mesh(me); sw = bpy.data.objects.new('sweep', me); sc.collection.objects.link(sw); me.materials.append(mat('sweep', (.80, .785, .76), .9, .1)); [setattr(p, 'use_smooth', True) for p in me.polygons]
def area(loc, at, size, e, col=(1, 1, 1)):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.size = size; l.color = col; o = bpy.data.objects.new('a', l); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
area((-6.5, -6, 7), (0, 0, 1), 4, 1150, (1, .97, .92)); area((7, -4, 5), (0, 0, 1), 5, 260, (.93, .96, 1)); area((1.5, 5.5, 7), (1.5, 0, 0), 5, 70)
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.9, .9, .92, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .35
cam = bpy.data.cameras.new('c'); cam.lens = 62; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; co.location = (-3.1, -9.6, 6.0); co.rotation_euler = (Vector((.95, -.55, .88)) - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.clip_end = 100
sc.render.engine = 'CYCLES'; sc.cycles.samples = 110; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .55
try:
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices(); [setattr(d, 'use', d.type != 'CPU') for d in pf.devices]; sc.cycles.device = 'GPU'
except Exception as e: print('CPU', e)
sc.render.resolution_x, sc.render.resolution_y = 1800, 1350; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
