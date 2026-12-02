"""Cycles render of the finished model, as an independent visual check.

Worth doing for one reason only: the repo's own rasteriser draws flat filament
colour with a weak shading term, which is the right tool for judging WHICH slot
a face is in but a poor one for judging whether the thing looks like the client's
photo. Cycles with real lights shows the form.
"""
import bpy, sys, math
from pathlib import Path
from mathutils import Vector
JOB = Path(bpy.path.abspath('//')) if bpy.data.filepath else Path('projects/tripo_body_join')
OBJ = Path('projects/tripo_body_join/output/couple_tripo_final_150mm.obj').resolve()

bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
try:
    bpy.ops.wm.obj_import(filepath=str(OBJ), forward_axis='Y', up_axis='Z')
except (AttributeError, TypeError):
    bpy.ops.import_scene.obj(filepath=str(OBJ), axis_forward='Y', axis_up='Z')
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
print('imported %d mesh object(s), %d materials' % (len(objs), len(bpy.data.materials)), flush=True)
for o in objs:
    for p in o.data.polygons: p.use_smooth = True

def s2l(c):
    # the MTL stores sRGB; Blender's shader wants linear, or everything washes out
    return c/12.92 if c <= 0.04045 else ((c + 0.055)/1.055) ** 2.4
for m in bpy.data.materials:
    if not m.use_nodes: m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        r, g, bb, al = bsdf.inputs['Base Color'].default_value
        bsdf.inputs['Base Color'].default_value = (s2l(r), s2l(g), s2l(bb), al)
        bsdf.inputs['Roughness'].default_value = 0.62
        if 'Specular IOR Level' in bsdf.inputs: bsdf.inputs['Specular IOR Level'].default_value = 0.25
        print('  %-14s -> %.3f %.3f %.3f' % (m.name, s2l(r), s2l(g), s2l(bb)), flush=True)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 110; sc.cycles.use_denoising = True
sc.render.resolution_x = 1100; sc.render.resolution_y = 1100
sc.render.film_transparent = False
sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.92, 0.92, 0.92, 1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value = 1.0
sc.view_settings.view_transform = 'Standard'

for name, loc, power, size in [('Key',(120,-160,210),150000,140),
                               ('Fill',(-150,-90,140),60000,160),
                               ('Rim',(40,170,190),90000,120)]:
    d = bpy.data.lights.new(name,'AREA'); d.energy = power; d.size = size
    o = bpy.data.objects.new(name,d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0,0,125)) - o.location).to_track_quat('-Z','Y').to_euler()

cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd)
sc.collection.objects.link(cam); sc.camera = cam; cd.type = 'ORTHO'

# aim at whatever actually landed in the scene, rather than assumed coordinates
import numpy as _np
pts = [o.matrix_world @ Vector(cnr) for o in objs for cnr in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
print('imported bbox %.1f..%.1f  %.1f..%.1f  %.1f..%.1f' % (lo.x,hi.x,lo.y,hi.y,lo.z,hi.z), flush=True)
H = hi.z - lo.z; mid = (lo + hi) / 2
R = max(H, hi.x-lo.x) * 2.5
for name, lamp in [(o.name, o) for o in bpy.context.scene.objects if o.type=='LIGHT']:
    lamp.location = (lamp.location.x/150*H, lamp.location.y/150*H, lo.z + lamp.location.z/150*H)
    lamp.rotation_euler = (mid - lamp.location).to_track_quat('-Z','Y').to_euler()

for label, ang, target, scale in [('faces', 235, lo.z + 0.845*H, 0.31*H), ('full', 200, mid.z, 1.10*H)]:
    a = math.radians(ang)
    cam.location = (mid.x + R*math.cos(a), mid.y + R*math.sin(a), target)
    cam.rotation_euler = (Vector((mid.x, mid.y, target)) - cam.location).to_track_quat('-Z','Y').to_euler()
    cd.ortho_scale = scale
    sc.render.filepath = str(Path('projects/tripo_body_join/blender_%s.png' % label).resolve())
    bpy.ops.render.render(write_still=True)
    print('rendered', label, flush=True)
