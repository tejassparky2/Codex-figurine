from pathlib import Path
import bpy
from mathutils import Vector
JOB=Path(__file__).resolve().parent;OUT=JOB/'renders'
for name in ['meshy','tripo']:
    bpy.ops.wm.open_mainfile(filepath=str(JOB/f'{name}_inspection.blend'))
    scene=bpy.context.scene;cam=scene.camera
    scene.render.resolution_x=1200;scene.render.resolution_y=1100;scene.cycles.samples=28
    cam.data.ortho_scale=73
    cam.location=(0,-230,78);cam.rotation_euler=(Vector((0,0,62))-cam.location).to_track_quat('-Z','Y').to_euler()
    if name=='tripo':
        scene.render.filepath=str(OUT/'tripo_textured_faces.png');bpy.ops.render.render(write_still=True)
        gray=bpy.data.materials.get('Neutral clay')
        if gray is None:
            gray=bpy.data.materials.new('Neutral clay');gray.diffuse_color=(.43,.43,.43,1)
        for o in scene.objects:
            if o.type=='MESH':
                o.data.materials.clear();o.data.materials.append(gray)
                for p in o.data.polygons:p.material_index=0
    scene.render.filepath=str(OUT/f'{name}_clay_faces.png');bpy.ops.render.render(write_still=True)
    cam.location=(0,230,78);cam.rotation_euler=(Vector((0,0,62))-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(OUT/f'{name}_clay_faces_other.png');bpy.ops.render.render(write_still=True)
