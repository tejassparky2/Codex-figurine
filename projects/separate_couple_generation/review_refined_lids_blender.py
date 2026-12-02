from pathlib import Path
import bpy,sys
from mathutils import Vector
root=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(root/'bride_inspection.blend'))
scene=bpy.context.scene
old=[o for o in scene.objects if o.type=='MESH'];matrix=old[0].matrix_world.copy()
for o in old:bpy.data.objects.remove(o,do_unlink=True)
before=set(bpy.data.objects)
scene.unit_settings.scale_length=1
bpy.ops.import_scene.gltf(filepath=str(root/'models/bride_closed_lids_refined.glb'))
new=[o for o in bpy.data.objects if o not in before and o.type=='MESH']
for o in new:
    o.parent=None;o.matrix_world=matrix
    for p in o.data.polygons:p.use_smooth=True
scene.unit_settings.scale_length=.001
cam=scene.camera;cam.data.ortho_scale=32;z=135
cam.location=(65,-190,z+8);cam.rotation_euler=(Vector((0,-2,z))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=1000;scene.render.resolution_y=1000
if '--clay-only' not in sys.argv:
    scene.render.filepath=str(root/'renders/bride_refined_lids_face.png');bpy.ops.render.render(write_still=True)
clay=bpy.data.materials.get('Neutral geometry review')
if clay is None:
    clay=bpy.data.materials.new('Neutral geometry review');clay.use_nodes=True
    clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.42,.42,.42,1)
    clay.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.75
clay.use_fake_user=True
scene.view_layers[0].material_override=clay
scene.render.filepath=str(root/'renders/bride_refined_lids_clay.png');bpy.ops.render.render(write_still=True)
scene.view_layers[0].material_override=None
bpy.ops.wm.save_as_mainfile(filepath=str(root/'bride_refined_lids_inspection.blend'))
