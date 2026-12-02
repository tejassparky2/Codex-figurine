"""Neutral geometry inspection and original Tripo texture; no source modifications."""
from pathlib import Path
import bpy,math,json
import numpy as np
from mathutils import Vector
JOB=Path(__file__).resolve().parent;OUT=JOB/'renders'
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
gray=bpy.data.materials.new('Neutral clay');gray.diffuse_color=(.43,.43,.43,1);gray.use_nodes=True
gray.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.43,.43,.43,1)
gray.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.7
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=20;scene.cycles.use_denoising=True
scene.render.resolution_x=800;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.world.color=(.3,.3,.3);scene.view_settings.view_transform='Standard';scene.render.image_settings.file_format='PNG'
def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
for name,loc,power,size in [('Key',(100,150,180),160000,110),('Fill',(-120,30,90),80000,100),('Rim',(0,-140,160),130000,100)]:
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.size=size;o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc;aim(o,(0,0,50))
d=bpy.data.cameras.new('Inspection camera');cam=bpy.data.objects.new('Inspection camera',d);scene.collection.objects.link(cam);scene.camera=cam;d.type='ORTHO';d.ortho_scale=150
inventory={}
for name in ['meshy','tripo']:
    if name=='meshy':
        a=np.load(JOB/'input/meshy_mesh.npz');mesh=bpy.data.meshes.new('Meshy supplied geometry');mesh.from_pydata(a['vertices'].tolist(),[],a['triangles'].tolist());mesh.update();obj=bpy.data.objects.new('Meshy head model',mesh);scene.collection.objects.link(obj);objects=[obj]
    else:
        before=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(JOB/'input/tripo_faces.glb'))
        objects=[o for o in bpy.data.objects if o not in before and o.type=='MESH']
    world=np.concatenate([np.array([o.matrix_world@Vector(c) for c in o.bound_box]) for o in objects])
    lo,hi=world.min(0),world.max(0);scale=100/(hi[2]-lo[2]);center=(lo+hi)/2;center[2]=lo[2]
    for o in objects:
        verts=np.array([o.matrix_world@v.co for v in o.data.vertices]);verts=(verts-center)*scale
        o.matrix_world.identity();o.data.vertices.foreach_set('co',verts.astype(np.float32).ravel());o.data.update()
        for p in o.data.polygons:p.use_smooth=True
    extent=(hi-lo)*scale;d.ortho_scale=max(125,float(extent[0])*1.15,float(extent[1])*1.15)
    inventory[name]={'native_blender_extents':(hi-lo).tolist(),'normalized_extents':extent.tolist(),'scale_to_100mm':float(scale)}
    old={o.name:list(o.data.materials) for o in objects}
    for o in objects:
        o.data.materials.clear();o.data.materials.append(gray)
        for p in o.data.polygons:p.material_index=0
    for label,angle in [('a90',90),('a0',0),('a270',270),('a180',180)]:
        a=math.radians(angle);cam.location=(230*math.cos(a),230*math.sin(a),72);aim(cam,(0,0,50));scene.render.filepath=str(OUT/f'{name}_clay_{label}.png');bpy.ops.render.render(write_still=True)
    if name=='tripo':
        for o in objects:
            o.data.materials.clear()
            for mat in old[o.name]:o.data.materials.append(mat)
        cam.location=(0,230,72);aim(cam,(0,0,50));scene.render.filepath=str(OUT/'tripo_textured_a90.png');bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(JOB/f'{name}_inspection.blend'))
    for o in objects:bpy.data.objects.remove(o,do_unlink=True)
(JOB/'render_normalization.json').write_text(json.dumps(inventory,indent=2))
