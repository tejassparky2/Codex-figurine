from pathlib import Path
import bpy,numpy as np,json
from mathutils import Vector,Matrix
root=Path(__file__).resolve().parent;out=root/'renders'
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.resolution_x=900;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard'
scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.8,.8,.8,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.7
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
for name,loc,power,size in [('Key',(-100,-160,220),190000,130),('Fill',(140,-90,130),90000,120),('Rim',(0,140,200),100000,130)]:
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.size=size;o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc;aim(o,(0,0,80))
d=bpy.data.cameras.new('Comparison camera');cam=bpy.data.objects.new('Comparison camera',d);scene.collection.objects.link(cam);scene.camera=cam;d.type='ORTHO';d.clip_end=2000
report={}
for name in ['tripo','meshy']:
    scene.unit_settings.scale_length=1
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(root/'input'/f'{name}_original.glb'))
    added=[o for o in bpy.data.objects if o not in before];meshes=[o for o in added if o.type=='MESH']
    b=np.concatenate([np.array([o.matrix_world@Vector(c) for c in o.bound_box]) for o in meshes]);lo,hi=b.min(0),b.max(0);center=(lo+hi)/2;center[2]=lo[2];scale=150/(hi[2]-lo[2]);norm=Matrix.Scale(scale,4)@Matrix.Translation(Vector(-center))
    for o in meshes:
        old=o.matrix_world.copy();o.parent=None;o.matrix_world=norm@old
        for p in o.data.polygons:p.use_smooth=True
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
    ext=(hi-lo)*scale;d.ortho_scale=max(175,float(ext[0])*1.18,float(ext[1])*1.18)
    report[name]={'height_mm':150,'extents_mm':ext.tolist(),'source_scale':float(scale)}
    for label,loc in [('front',(0,-320,92)),('back',(0,320,92)),('threequarter',(105,-300,100))]:
        cam.location=loc;aim(cam,(0,0,75));scene.render.filepath=str(out/f'{name}_{label}.png');bpy.ops.render.render(write_still=True)
    cam.location=(0,-320,92);aim(cam,(0,0,75));bpy.ops.wm.save_as_mainfile(filepath=str(root/f'{name}_inspection.blend'))
    for o in added:bpy.data.objects.remove(o,do_unlink=True)
(root/'render_normalization.json').write_text(json.dumps(report,indent=2))
