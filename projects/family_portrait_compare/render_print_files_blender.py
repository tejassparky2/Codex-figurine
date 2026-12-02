from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
root=Path(__file__).resolve().parent
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard'
scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.8,.8,.8,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.65
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
for name,loc,power,size in [('Key',(-90,-160,230),130000,130),('Fill',(130,-80,140),70000,110),('Rim',(0,150,190),90000,120)]:
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.size=size;o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc;aim(o,(0,0,80))
cd=bpy.data.cameras.new('Print file review');cam=bpy.data.objects.new('Print file review',cd);scene.collection.objects.link(cam);scene.camera=cam;cd.type='ORTHO';cd.clip_end=1200
def mat(hx):
    c=np.array([int(hx[i:i+2],16)/255 for i in [1,3,5]]);c=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
    m=bpy.data.materials.new('Filament '+hx);m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*c,1);m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.8;return m
for name in ['meshy','tripo']:
    a=np.load(root/'models'/f'{name}_6color_verified.npz');v=a['V'];f=a['F'];lab=a['labels'];pal=a['palette']
    mesh=bpy.data.meshes.new(name+' verified 3MF geometry');mesh.vertices.add(len(v));mesh.vertices.foreach_set('co',v.astype(np.float32).ravel());mesh.loops.add(f.size);mesh.loops.foreach_set('vertex_index',f.astype(np.int32).ravel());mesh.polygons.add(len(f));mesh.polygons.foreach_set('loop_start',np.arange(len(f),dtype=np.int32)*3);mesh.polygons.foreach_set('loop_total',np.full(len(f),3,dtype=np.int32));mesh.update()
    obj=bpy.data.objects.new(name+' family 150mm verified print colors',mesh);scene.collection.objects.link(obj)
    for hx in pal:mesh.materials.append(mat(str(hx)))
    mesh.polygons.foreach_set('material_index',lab.astype(np.int32));mesh.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
    cd.ortho_scale=max(180,float(np.ptp(v[:,0]))*1.17);scene.render.resolution_x=1000;scene.render.resolution_y=950
    for view,loc in [('front',(0,-350,92)),('back',(0,350,92)),('left',(-350,0,92)),('right',(350,0,92)),('threequarter',(140,-320,105))]:
        cam.location=loc;aim(cam,(0,0,75));scene.render.filepath=str(root/'renders'/f'{name}_6color_{view}.png');bpy.ops.render.render(write_still=True)
    cam.location=(0,-350,92);aim(cam,(0,0,75));bpy.ops.wm.save_as_mainfile(filepath=str(root/'output'/f'{name}_family_150mm_6color.blend'))
    cd.ortho_scale=175;scene.render.resolution_x=1200;scene.render.resolution_y=850;cam.location=(0,-350,116);aim(cam,(0,0,105));scene.render.filepath=str(root/'renders'/f'{name}_6color_faces.png');bpy.ops.render.render(write_still=True)
    b=np.load(root/'models'/f'{name}_4color_verified.npz');assert np.array_equal(b['F'],f)
    lab4=np.array([0,1,3,4],dtype=np.int32)[b['labels']];mesh.polygons.foreach_set('material_index',lab4)
    cd.ortho_scale=max(180,float(np.ptp(v[:,0]))*1.17);scene.render.resolution_x=1000;scene.render.resolution_y=950;cam.location=(0,-350,92);aim(cam,(0,0,75));scene.render.filepath=str(root/'renders'/f'{name}_4color_front.png');bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'output'/f'{name}_family_150mm_4color.blend'))
    bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh);a.close();b.close()
print('Rendered actual independently parsed 3MF colors for both versions.',flush=True)
