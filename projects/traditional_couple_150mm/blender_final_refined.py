import bpy,sys,math,argparse
from pathlib import Path
from mathutils import Vector
import numpy as np
JOB=Path(__file__).resolve().parent;ROOT=JOB.parents[1];OUT=JOB/'models/final_refined'
ap=argparse.ArgumentParser();ap.add_argument('--source');ap.add_argument('--out');ap.add_argument('--stem',default='traditional_couple_150mm_refined')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if args.out:OUT=Path(args.out).resolve()
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'scripts'))
import mesh3mf
bpy.ops.wm.open_mainfile(filepath=str(JOB/'models/traditional_couple_150mm_closed_eyes.blend'))
t=mesh3mf.read_3mf(Path(args.source).resolve() if args.source else OUT/'traditional_couple_150mm_refined.3mf')
obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
mesh=bpy.data.meshes.new('Reference refined colored surface')
mesh.from_pydata(t.mesh.vertices.tolist(),[],t.mesh.triangles.tolist());mesh.update();obj.data=mesh
def linear(c):return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
for i,h in enumerate(t.colorgroup):
    mat=bpy.data.materials.new(f'Filament {i+1} {h[:7]}');mat.use_nodes=True
    rgb=tuple(linear(int(h[j:j+2],16)/255) for j in [1,3,5]);mat.diffuse_color=(*rgb,1)
    node=mat.node_tree.nodes.get('Principled BSDF');node.inputs['Base Color'].default_value=(*rgb,1)
    node.inputs['Roughness'].default_value=.55;mesh.materials.append(mat)
mesh.polygons.foreach_set('material_index',np.asarray(t.mesh.face_color_index,dtype=np.int32))
for p in mesh.polygons:p.use_smooth=True
scene=bpy.context.scene;cam=scene.camera
def render(name,loc,target,scale,res):
    cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
    scene.render.resolution_x,scene.render.resolution_y=res
    scene.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
render('face_closeup',(5,260,135),(0,0,123),39,(1200,1100))
render('groom_eyes',(260,8,135),(0,0,123),39,(1100,1000))
render('jewelry_closeup',(5,260,111),(8,0,109),23,(1100,1100))
for name,angle in [('front',90),('back',270),('side',0),('other_side',180)]:
    a=math.radians(angle)
    render(name,(260*math.cos(a),260*math.sin(a),100),(0,0,75),175,(720,960))
cam.location=(0,260,100);cam.rotation_euler=(Vector((0,0,75))-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(args.stem+'.blend')))
