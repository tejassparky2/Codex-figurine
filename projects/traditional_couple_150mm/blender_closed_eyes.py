import bpy,sys
from pathlib import Path
from mathutils import Vector
import numpy as np
JOB=Path(__file__).resolve().parent;ROOT=JOB.parents[1];OUT=JOB/'models'
sys.path.insert(0,str(ROOT/'scripts'))
import mesh3mf
bpy.ops.wm.open_mainfile(filepath=str(OUT/'traditional_couple_150mm.blend'))
t=mesh3mf.read_3mf(OUT/'traditional_couple_150mm_closed_eyes.3mf')
obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
mats=list(obj.data.materials)
mesh=bpy.data.meshes.new('Locally refined closed eyelids')
mesh.from_pydata(t.mesh.vertices.tolist(),[],t.mesh.triangles.tolist());mesh.update()
obj.data=mesh
for mat in mats:mesh.materials.append(mat)
mesh.polygons.foreach_set('material_index',np.asarray(t.mesh.face_color_index,dtype=np.int32))
for p in mesh.polygons:p.use_smooth=True
scene=bpy.context.scene;cam=scene.camera
cam.data.ortho_scale=39;scene.render.resolution_x=1100;scene.render.resolution_y=1000
for name,loc in [('front',(5,260,135)),('side',(260,8,135)),('other',(-260,4,135))]:
    cam.location=loc;cam.rotation_euler=(Vector((0,0,123))-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(OUT/f'eyes_{name}_after.png');bpy.ops.render.render(write_still=True)
cam.data.ortho_scale=175;cam.location=(0,260,100)
cam.rotation_euler=(Vector((0,0,75))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=720;scene.render.resolution_y=960
scene.render.filepath=str(OUT/'closed_eyes_full.png');bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'traditional_couple_150mm_closed_eyes.blend'))
