"""blender -b -P scene.py -- OUT.png WIDTH SAMPLES : "2027" printed layer by layer, the nozzle lays the last line.  Block digits in the style of the Yours3D Y; 9:16 picture, poster.py crops and adds the words."""
import bpy, sys, math, random, numpy as np
from mathutils import Vector
OUT, W, SPP = sys.argv[-3], int(sys.argv[-2]), int(sys.argv[-1]); random.seed(7); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; C = bpy.context
H, w, s, c, q, LAY = 1.25, .62, .2, .15, .06, .025
lin = lambda h: tuple(((v / 255) / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for v in bytes.fromhex(h)) + (1,)
def mat(n, col, rough=.4, metal=0, emit=None, coat=0, bump=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .15
    if emit: b.inputs['Emission Color'].default_value = lin(emit[0]); b.inputs['Emission Strength'].default_value = emit[1]
    if bump: t = m.node_tree.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 90; t.inputs['Detail'].default_value = 4; k = m.node_tree.nodes.new('ShaderNodeBump'); k.inputs['Strength'].default_value = bump; k.inputs['Distance'].default_value = .01; m.node_tree.links.new(t.outputs[0], k.inputs['Height']); m.node_tree.links.new(k.outputs[0], b.inputs['Normal'])
    return m
GOLD = mat('gold', 'D9A441', .27, .82, coat=.35); BRASS = mat('brass', 'C98F2E', .22, 1); DARK = mat('dark', '17171A', .45, .3); STEEL = mat('steel', '8C9096', .28, 1); PLATE = mat('plate', '08080A', .33, 0, bump=.3); HOT = mat('hot', 'FFB54A', .4, emit=('FF8A1E', 14)); LINE = mat('line', 'C9A96E', .5, .2)
# ---- digits -------------------------------------------------------------------------------------------------------------------
Z = [[(c, 0), (w - c, 0), (w, c), (w, H - c), (w - c, H), (c, H), (0, H - c), (0, c)], [(s + q, s), (s, s + q), (s, H - s - q), (s + q, H - s), (w - s - q, H - s), (w - s, H - s - q), (w - s, s + q), (w - s - q, s)]]
two = [[(0, 0), (w, 0), (w, s), (s + .07, s), (w, H * .565), (w, H - c), (w - c, H), (c, H), (0, H - c), (0, H * .68), (s, H * .68), (s, H - s - q), (s + q, H - s), (w - s - q, H - s), (w - s, H - s - q), (w - s, H * .615), (0, .235)]]
sev = [[(0, H), (w, H), (w, H - s - .05), (.36, 0), (.12, 0), (w - .25, H - s), (0, H - s)]]
def digit(polys, x0, cut=None):
    cu = bpy.data.curves.new('d', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = .19; cu.bevel_depth = .018; cu.bevel_resolution = 3; cu.offset = -.018
    for p in polys: sp = cu.splines.new('POLY'); sp.points.add(len(p) - 1); [sp.points[i].co.__setitem__(slice(0, 4), (x, y, 0, 1)) for i, (x, y) in enumerate(p)]; sp.use_cyclic_u = True
    o = bpy.data.objects.new('d', cu); sc.collection.objects.link(o); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (x0, 0, 0); C.view_layer.update(); dg = C.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); bpy.data.objects.remove(o); o = bpy.data.objects.new('digit', me); sc.collection.objects.link(o)
    if cut: bpy.ops.mesh.primitive_cube_add(size=1, location=(cut + 1, 0, H - LAY * 1.5 + 1)); k = C.object; k.scale = (2, 2, 2); b = o.modifiers.new('b', 'BOOLEAN'); b.object = k; b.operation = 'DIFFERENCE'; k.hide_render = True; k.hide_set(True)
    r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = .0042; r.use_smooth_shade = True; C.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(C.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; n = len(me.vertices)
    v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); nn = np.empty(n * 3, np.float32); me.vertex_normals.foreach_get('vector', nn); nn = nn.reshape(-1, 3).copy(); nn[:, 2] = 0; f = np.mod(v[:, 2] / LAY, 1); d = .0085 * (1 - np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1))); v -= nn * d[:, None]; me.vertices.foreach_set('co', v.ravel()); me.update(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.clear(); me.materials.append(GOLD); return o
G = .1; TW = 4 * w + 3 * G; X = [-TW / 2 + i * (w + G) for i in range(4)]; TIP = X[3] + w * .60
digit(two, X[0]); digit(Z, X[1]); digit(two, X[2]); digit(sev, X[3], cut=TIP)
# ---- build plate ----------------------------------------------------------------------------------------------------------------
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0)); C.object.data.materials.append(PLATE)
for i in range(-18, 19):
    for a in (0, 1): bpy.ops.mesh.primitive_cube_add(size=1, location=(i * .5, 0, .0008) if a else (0, i * .5, .0008)); o = C.object; o.scale = (.004, 22, .001) if a else (22, .004, .001); o.data.materials.append(LINE)
# ---- print head -------------------------------------------------------------------------------------------------------------------
def turn(pr, m, seg=96, z=0):
    vs, fs = [], []; n = len(pr)
    for i in range(seg): a = 2 * math.pi * i / seg; vs += [(TIP + r * math.cos(a), r * math.sin(a), z + y) for r, y in pr]
    for i in range(seg):
        for j in range(n - 1): k = (i + 1) % seg; fs.append((i * n + j, k * n + j, k * n + j + 1, i * n + j + 1))
    me = bpy.data.meshes.new('t'); me.from_pydata(vs, [], fs); me.polygons.foreach_set('use_smooth', [seg > 12] * len(fs)); me.materials.append(m); o = bpy.data.objects.new('t', me); sc.collection.objects.link(o); return o
def box(l, d, m, b=.012): bpy.ops.mesh.primitive_cube_add(size=1, location=l); o = C.object; o.scale = d; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); k = o.modifiers.new('b', 'BEVEL'); k.width = b; k.segments = 4; o.data.materials.append(m); return o
z0 = H - .004
turn([(0, 0), (.018, 0), (.022, .006), (.07, .075), (.07, .078)], BRASS, z=z0); turn([(0, .078), (.088, .078), (.094, .085), (.094, .135), (.088, .142), (0, .142)], BRASS, 6, z0); turn([(.05, .14), (.05, .17)], BRASS, z=z0)
box((TIP, 0, z0 + .255), (.34, .30, .17), DARK); turn([(.045, .34), (.045, .42)], STEEL, z=z0)
fin = [(.05, .41)]; 
for i in range(9): y = .42 + i * .052; fin += [(.06, y), (.165, y), (.17, y + .004), (.17, y + .018), (.165, y + .022), (.06, y + .022)]
turn(fin + [(.06, .90), (.085, .90), (.085, .98), (.05, .985), (.03, .985)], STEEL, z=z0)
def tube(P, r, m): cu = bpy.data.curves.new('s', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 6; cu.resolution_u = 24; sp = cu.splines.new('NURBS'); sp.points.add(len(P) - 1); [sp.points[i].co.__setitem__(slice(0, 4), (*p, 1)) for i, p in enumerate(P)]; sp.use_endpoint_u = True; sp.order_u = 4; cu.materials.append(m); o = bpy.data.objects.new('s', cu); sc.collection.objects.link(o); return o
t = z0 + .9; tube([(TIP, 0, t), (TIP, 0, t + .35), (TIP, 0, t + .7), (TIP + .1, .1, t + 1.2), (TIP - .55, .5, t + 1.7), (TIP + .3, 1, t + 2.6), (TIP + 1, 1.5, t + 3.4)], .022, GOLD)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.016, location=(TIP, 0, H - LAY * .6)); C.object.scale = (1.5, 1, .8); C.object.data.materials.append(HOT)
L = bpy.data.lights.new('g', 'POINT'); L.energy = 1.6; L.color = (1, .5, .15); L.shadow_soft_size = .03; o = bpy.data.objects.new('g', L); o.location = (TIP + .03, -.27, H + .02); sc.collection.objects.link(o)
# ---- spools behind, curls of filament on the plate, gold dust -------------------------------------------------------------------
def spool(x, y, col, r=.62, rot=0):
    m = mat('f' + col, col, .32, .0, coat=.3); P = bpy.data.objects.new('sp', None); sc.collection.objects.link(P)
    for a, rr, d, mm in ((-.2, r, .035, DARK), (.2, r, .035, DARK), (0, r * .34, .4, DARK)): bpy.ops.mesh.primitive_cylinder_add(radius=rr, depth=d, vertices=96, location=(0, a, 0), rotation=(math.pi / 2, 0, 0)); C.object.parent = P; C.object.data.materials.append(mm); C.object.data.polygons.foreach_set('use_smooth', [len(p.vertices) == 4 for p in C.object.data.polygons])
    for i in range(12): bpy.ops.mesh.primitive_torus_add(major_radius=r * .82, minor_radius=.0165, major_segments=96, minor_segments=10, location=(0, -.18 + i * .0327, 0), rotation=(math.pi / 2, 0, 0)); C.object.parent = P; C.object.data.materials.append(m)
    bpy.ops.mesh.primitive_cylinder_add(radius=r * .82, depth=.36, vertices=96, rotation=(math.pi / 2, 0, 0)); C.object.parent = P; C.object.data.materials.append(m); P.location = (x, y, r); P.rotation_euler = (0, 0, rot)
spool(-1.55, 2.5, 'B3161B', .66, 1.0); spool(-.35, 3.3, '0E4FA8', .66, -1.15); spool(1.15, 3.0, '0B6B45', .66, .95)
MS = [GOLD, GOLD, GOLD, mat('iv', 'F8F4EC', .4), mat('rd', 'C4161C', .35, coat=.3), mat('bl', '1557B8', .35, coat=.3), mat('gr', '0E8A57', .35, coat=.3)]
for i in range(70):
    x, y = random.uniform(-2.1, 2.1), random.uniform(-2.2, 1.6)
    if abs(x) < 1.6 and -.35 < y < .35: continue
    a0, R, n = random.uniform(0, 6.3), random.uniform(.03, .075), random.choice((3, 4, 5, 7)); tube([(x + R * math.cos(a0 + k * .9), y + R * math.sin(a0 + k * .9), .011 + k * .004) for k in range(n)], .0095, random.choice(MS))
for i in range(46): bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=random.uniform(.006, .016), location=(random.uniform(-2, 2), random.uniform(.8, 3.2), random.uniform(.9, 4.6))); C.object.data.materials.append(GOLD)
# ---- light, camera ----------------------------------------------------------------------------------------------------------------
def area(loc, tgt, size, e, col=(1, 1, 1), sy=None): L = bpy.data.lights.new('a', 'AREA'); L.energy = e; L.color = col; L.size = size; L.shape = 'RECTANGLE'; L.size_y = sy or size; o = bpy.data.objects.new('a', L); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
area((-3.2, -3.2, 3.4), (0, 0, .6), 2.2, 230, (1, .93, .82)); area((3.6, -1.6, 2.2), (0, 0, .7), 1.2, 110, (1, .86, .68), 2.6); area((0, 3.6, 4.6), (0, 0, .6), 3, 215, (1, .82, .58)); area((0, -3.4, 4.2), (0, 0, .5), 1.6, 60, (1, .93, .84), .6)
area((0, 7.2, 1.3), (0, 9, 1.0), 2.2, 150, (1, .60, .26)); bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 9, 0), rotation=(math.pi / 2, 0, 0)); C.object.data.materials.append(mat('wall', '141214', .9))
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.012, .011, .012, 1)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; D = 11; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36; cam.lens = 36 * D / 3.22; co.location = (-.9, -D, 2.05); tgt = Vector((.0, 0, 1.28)); co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.dof.use_dof = True; cam.dof.focus_distance = (Vector((0, -.19, .7)) - co.location).length; cam.dof.aperture_fstop = .55
sc.render.engine = 'CYCLES'; p = C.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); [setattr(d, 'use', d.type == 'OPTIX') for d in p.devices]; sc.cycles.device = 'GPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 8
sc.render.resolution_x = W; sc.render.resolution_y = W * 16 // 9; sc.render.resolution_percentage = 100; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .25; sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True); print('DONE', OUT)
