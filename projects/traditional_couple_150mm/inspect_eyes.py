import bpy, math
from pathlib import Path
from mathutils import Vector
JOB=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(JOB/'models/traditional_couple_150mm.blend'))
scene=bpy.context.scene
cam=scene.camera
cam.data.ortho_scale=39
scene.render.resolution_x=1100
scene.render.resolution_y=1000
for name,loc in [('eyes_front',(5,260,135)),('eyes_side',(260,8,135)),('eyes_other',(-260,4,135))]:
    cam.location=loc
    cam.rotation_euler=(Vector((0,0,123))-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(JOB/'models'/f'{name}_before.png')
    bpy.ops.render.render(write_still=True)
