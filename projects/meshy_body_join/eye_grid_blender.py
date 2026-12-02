import bpy,json
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
JOB=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(JOB/'preview_output/joined_preview.blend'))
s=bpy.context.scene;cam=s.camera;s.render.resolution_x=1200;s.render.resolution_y=1000;s.cycles.samples=20
gray=bpy.data.materials.new('Clay eye inspection');gray.diffuse_color=(.45,.45,.45,1);gray.use_nodes=True;gray.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.45,.45,.45,1)
s.view_layers[0].material_override=gray
meta={}
for name,loc in [('front',(0,260,126)),('groom',(260,0,126))]:
    cam.location=loc;cam.rotation_euler=(Vector((0,0,126))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=46
    s.render.filepath=str(JOB/f'grid_{name}_clay.png');bpy.ops.render.render(write_still=True)
    lines=[]
    for u in range(-30,31):
        p=world_to_camera_view(s,cam,Vector((-u,0,126) if name=='front' else (0,u,126)))
        lines.append({'kind':'u','value':u,'pixel':p.x*1200})
    for z in range(105,150):
        p=world_to_camera_view(s,cam,Vector((0,0,z)));lines.append({'kind':'z','value':z,'pixel':(1-p.y)*1000})
    meta[name]=lines
(JOB/'grid_lines.json').write_text(json.dumps(meta))
