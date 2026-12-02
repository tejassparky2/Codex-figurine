"""Build an editable Blender scene from the actual output's per-face materials."""
import bpy, sys, math
from pathlib import Path
import numpy as np
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf
JOB = ROOT/'projects/traditional_couple_150mm'
OUT = JOB/'models'
tm = mesh3mf.read_3mf(OUT/'traditional_couple_150mm_6color.3mf')
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
mesh = bpy.data.meshes.new('Verified 3MF geometry')
mesh.from_pydata(tm.mesh.vertices.tolist(), [], tm.mesh.triangles.tolist())
mesh.update()
obj = bpy.data.objects.new('Traditional couple - six filament colors', mesh)
bpy.context.collection.objects.link(obj)
def linear(c):
    return c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4
for i,h in enumerate(tm.colorgroup):
    rgb = tuple(linear(int(h[j:j+2],16)/255) for j in (1,3,5))
    mat = bpy.data.materials.new(f'T{i+1} {h[:7]}')
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*rgb,1)
    bsdf.inputs['Roughness'].default_value = .5
    obj.data.materials.append(mat)
mesh.polygons.foreach_set('material_index', np.asarray(tm.mesh.face_color_index, dtype=np.int32))
for p in mesh.polygons:
    p.use_smooth = True
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = .001
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.resolution_x = 720
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.world.color = (.4,.4,.4)
scene.view_settings.view_transform = 'Standard'
def aim(ob, xyz):
    ob.rotation_euler = (Vector(xyz)-ob.location).to_track_quat('-Z','Y').to_euler()
for name, loc, power, size in [('Key',(100,-150,220),1300000,160),('Fill',(-130,-60,120),700000,150),('Rim',(20,120,200),1200000,120)]:
    data = bpy.data.lights.new(name, 'AREA'); data.energy=power*.18; data.shape='DISK'; data.size=size
    ob = bpy.data.objects.new(name,data); scene.collection.objects.link(ob); ob.location=loc; aim(ob,(0,0,80))
camdata=bpy.data.cameras.new('Inspection camera'); cam=bpy.data.objects.new('Inspection camera',camdata)
scene.collection.objects.link(cam); scene.camera=cam
camdata.type='ORTHO'; camdata.ortho_scale=175
scene.render.image_settings.file_format='PNG'
for label, angle in [('front',270),('right',0),('back',90),('left',180)]:
    a=math.radians(angle); cam.location=(260*math.cos(a),260*math.sin(a),100); aim(cam,(0,0,75))
    scene.render.filepath=str(OUT/f'blender_{label}.png')
    bpy.ops.render.render(write_still=True)
cam.location=(0,-260,100); aim(cam,(0,0,75))
bpy.context.view_layer.objects.active=obj; obj.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'traditional_couple_150mm.blend'))
