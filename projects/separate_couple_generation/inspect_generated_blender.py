from pathlib import Path
import bpy, math, json
import numpy as np
from mathutils import Vector, Matrix

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'renders'
OUT.mkdir(exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=16
scene.cycles.use_denoising=True
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.8,.8,.8,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.7
scene.view_settings.view_transform='Standard'
scene.render.film_transparent=False

def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

for name,loc,power,size in [('Key',(-80,-120,210),190000,100),('Fill',(100,-40,100),90000,100),('Rim',(0,90,180),100000,100)]:
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.size=size
    o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc;aim(o,(0,0,90))
camdata=bpy.data.cameras.new('Review camera');cam=bpy.data.objects.new('Review camera',camdata)
scene.collection.objects.link(cam);scene.camera=cam;camdata.type='ORTHO';camdata.clip_end=1000
clay=bpy.data.materials.new('Neutral geometry review');clay.use_nodes=True
clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.42,.42,.42,1)
clay.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.75

for person in ['bride','groom']:
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT/'models'/f'{person}_textured.glb'))
    added=[o for o in bpy.data.objects if o not in before]
    meshes=[o for o in added if o.type=='MESH']
    bounds=np.concatenate([np.array([o.matrix_world@Vector(c) for c in o.bound_box]) for o in meshes])
    lo,hi=bounds.min(0),bounds.max(0)
    center=(lo+hi)/2;center[2]=lo[2]
    scale=150/(hi[2]-lo[2])
    norm=Matrix.Scale(scale,4)@Matrix.Translation(Vector(-center))
    old=[(o,o.matrix_world.copy()) for o in meshes]
    for o,matrix in old:
        o.parent=None;o.matrix_world=norm@matrix
        for p in o.data.polygons:p.use_smooth=True
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
    camdata.ortho_scale=170
    scene.render.resolution_x=640;scene.render.resolution_y=960
    cam.location=(0,-280,85);aim(cam,(0,0,75))
    scene.render.filepath=str(OUT/f'{person}_actual_front.png');bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/f'{person}_inspection.blend'))
    z=135 if person=='bride' else 123
    scene.render.resolution_x=1000;scene.render.resolution_y=1000
    camdata.ortho_scale=32
    cam.location=(65,-190,z+8);aim(cam,(0,-2,z))
    scene.render.filepath=str(OUT/f'{person}_actual_face.png');bpy.ops.render.render(write_still=True)
    scene.view_layers[0].material_override=clay
    scene.render.filepath=str(OUT/f'{person}_clay_face.png');bpy.ops.render.render(write_still=True)
    scene.view_layers[0].material_override=None
    for o in added:
        bpy.data.objects.remove(o,do_unlink=True)
print('Saved actual GLB full-body and face reviews; normalized inspection scenes are 150 mm each, not final assembled scale.',flush=True)
