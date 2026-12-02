from pathlib import Path
import bpy, numpy as np, math, json
from mathutils import Vector,Matrix

ROOT=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'groom_inspection.blend'))
scene=bpy.context.scene
groom=[o for o in scene.objects if o.type=='MESH']
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'models/bride_closed_lids_refined.glb'))
bride=[o for o in bpy.data.objects if o not in before and o.type=='MESH']

def place(objects,height,angle,offset,tag):
    bounds=np.concatenate([np.array([o.matrix_world@Vector(c) for c in o.bound_box]) for o in objects])
    lo,hi=bounds.min(0),bounds.max(0);center=(lo+hi)/2;center[2]=lo[2]
    s=height/(hi[2]-lo[2]);a=math.radians(angle)
    rot=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]])
    cache=[]
    for o in objects:
        v=np.empty((len(o.data.vertices),3),dtype=np.float32);o.data.vertices.foreach_get('co',v.ravel())
        m=np.array(o.matrix_world);v=(v@m[:3,:3].T+m[:3,3]-center)*s
        cache.append((o,v));o.parent=None;o.matrix_world=Matrix.Identity(4);o.name=tag
    return cache,rot,np.array(offset,float)

gc,gr,gt=place(groom,150,20,(0,0,0),'Groom - 150mm - editable draft')
bc,br,bt=place(bride,135,145,(.5,-18.5,0),'Bride - 135mm - editable draft')
gh=np.array([[-9,-16.5,70],[9,-16.5,70]],float)
bh=np.array([[-5,-16.5,70],[7,-16.5,70]],float)
gw=gh@gr.T+gt;bw=bh@br.T+bt
# Opposing bodies pair opposite anatomical hands. Fit palms gently; no destructive union.
targets=(gw+bw[::-1])/2
gd=targets-gw;bd=targets[::-1]-bw

def write_deformed(cache,rot,t,anchors,deltas):
    for o,v in cache:
        world=v@rot.T+t
        ds=np.linalg.norm(v[:,None,:]-anchors[None,:,:],axis=2)
        u=np.clip((26-ds)/20,0,1);w=u*u*(3-2*u)
        w/=np.maximum(w.sum(1,keepdims=True),1)
        world+=w@deltas
        o.data.vertices.foreach_set('co',world.astype(np.float32).ravel());o.data.update()
        for p in o.data.polygons:p.use_smooth=True

write_deformed(gc,gr,gt,gh,gd);write_deformed(bc,br,bt,bh,bd)
for objects,person in [(groom,'groom'),(bride,'bride')]:
    for o in objects:
        v=np.empty((len(o.data.vertices),3),dtype=np.float32);o.data.vertices.foreach_get('co',v.ravel())
        if person=='groom':
            local=(v-gt)@gr
            u=np.clip((local[:,2]-110)/10,0,1);w=u*u*(3-2*u)
            a=math.radians(8);pitch=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]])
            pivot=np.array([0,0,112]);moved=(local-pivot)@pitch.T+pivot
            local+=(moved-local)*w[:,None];v=local@gr.T+gt
        else:
            u=np.clip((v[:,2]-102)/12,0,1);w=u*u*(3-2*u);v[:,2]-=2.5*w
        o.data.vertices.foreach_set('co',v.astype(np.float32).ravel());o.data.update()
# Restore exactly 150 mm overall after the small neck/head pose adjustment.
all_meshes=groom+bride
bounds=[]
for o in all_meshes:
    coords=np.empty((len(o.data.vertices),3),dtype=np.float32);o.data.vertices.foreach_get('co',coords.ravel());bounds.append(coords)
bounds=np.concatenate(bounds)
lo,hi=bounds.min(0),bounds.max(0);rescale=150/(hi[2]-lo[2])
for o in all_meshes:
    v=np.empty((len(o.data.vertices),3),dtype=np.float32);o.data.vertices.foreach_get('co',v.ravel());v[:,2]-=lo[2];v*=rescale;o.data.vertices.foreach_set('co',v.ravel());o.data.update()
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
scene['status']='Assembly draft only: preserved textured meshes, closed-eye likeness and hand contact require review; not print-ready, no watertight union or filament mapping.'
scene['assembled_height_mm']=150
scene['source_bride_task']='a42451c7-4c9b-4d7b-9be1-7df59d3acc17'
scene['source_groom_task']='a8c75712-3f14-4c98-9041-4f0400b7d04c'
cam=scene.camera;cam.data.ortho_scale=175
def aim(target):cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=900;scene.render.resolution_y=1100
cam.location=(240,-10,95);aim((0,-9,75))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'couple_assembly_refined_v3.blend'))
scene.render.filepath=str(ROOT/'renders/couple_assembly_refined_v3.png');bpy.ops.render.render(write_still=True)
cam.data.ortho_scale=48;scene.render.resolution_x=1100;scene.render.resolution_y=900
cam.location=(180,-35,132);aim((0,-8,127))
scene.render.filepath=str(ROOT/'renders/couple_assembly_faces_v3.png');bpy.ops.render.render(write_still=True)
(ROOT/'assembly_refined_v3_notes.json').write_text(json.dumps({'status':scene['status'],'initial_groom_height_mm':150,'initial_bride_height_mm':135,'groom_yaw_degrees':20,'bride_yaw_degrees':145,'groom_additional_head_pitch_degrees':8,'bride_head_lowering_mm':2.5,'overall_final_height_mm':150,'global_final_rescale':float(rescale),'bride_initial_translation_mm':bt.tolist(),'groom_hand_displacements_mm':gd.tolist(),'bride_hand_displacements_mm':bd.tolist(),'bride_sculpt_source':'models/bride_closed_lids_refined.glb','notes':'Second pose with local upper-eyelid smoothing; not an exact reproduction or final printable union; source downloads preserved.'},indent=2))
print('Saved non-destructive assembly draft and two renders.',flush=True)
