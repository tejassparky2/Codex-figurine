import bpy, json, sys, numpy as np, mathutils
a=sys.argv[sys.argv.index('--')+1:]; OUT,MODE,SAMP=a[0],a[1],int(a[2])        # MODE empty | cream | dark | darkdim
D='C:/Users/tejas/Documents/figurines/projects/studio_wall/w/'; Z=np.load(D+'parts.npz'); cam=json.load(open(D+'cam.json')); pals=json.load(open(D+'pals.json'))
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'
pr=bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX','CUDA'):
    try: pr.compute_device_type=t; pr.get_devices(); break
    except Exception: pass
for d in pr.devices: d.use=d.type!='CPU'
sc.cycles.device='GPU'; sc.cycles.samples=SAMP; sc.cycles.use_denoising=True; sc.cycles.denoiser='OPENIMAGEDENOISE'; sc.cycles.denoising_use_gpu=False; sc.view_settings.view_transform='Raw'; sc.display_settings.display_device='sRGB'
lin=lambda h:[(c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4) for c in (int(h.lstrip('#')[i:i+2],16)/255 for i in (0,2,4))]
def mat(n,col,rough=.5,metal=0,emit=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if emit: b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=emit
    return m
def mesh(n,v,f,mats,l=None):
    v=np.c_[v[:,0],-v[:,2],v[:,1]]/100.; me=bpy.data.meshes.new(n); me.from_pydata([],[],[]); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.astype(np.float32).ravel())
    me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32))
    for m in mats: me.materials.append(m)
    if l is not None: me.polygons.foreach_set('material_index',l.astype(np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    me.update(); me.validate(); o=bpy.data.objects.new(n,me); sc.collection.objects.link(o); return o
def quad(n,p,m): return mesh(n,np.array(p,float),np.array([(0,1,2),(0,2,3)]),[m])
wall=mat('wall',lin('#D9D8CE'),.9); X1=cam['corner']
quad('wall',[(-1500,-1200,0),(X1,-1200,0),(X1,900,0),(-1500,900,0)],wall); quad('right',[(X1,-1200,0),(X1,-1200,1800),(X1,900,1800),(X1,900,0)],wall)
LED={'cream':9,'dark':26,'darkdim':16}.get(MODE,0); warm=(1.0,.60,.26)
if MODE!='empty':
    M=dict(black=mat('black',lin('#141416'),.45),gold=mat('gold',lin('#D9AE5C'),.3,.75),light=mat('light',lin('#F0D9A6'),.32,.6),dark=mat('dark',lin('#5A3C22'),.45,.2),back=mat('back',lin('#EFE6D2'),.8),led=mat('led',warm,.5,0,LED),strip=mat('strip',(1,.78,.52),.5,0,(14 if LED else 0)))
    for n,m in M.items(): mesh(n,Z[f'p_{n}_v'],Z[f'p_{n}_f'],[m])
    for i,pal in enumerate(pals): mesh(f'g{i}',Z[f'g{i}_v'],Z[f'g{i}_f'],[mat(f'g{i}_{k}',lin(h),.45) for k,h in enumerate(pal)],Z[f'g{i}_l'])
    if MODE.startswith('dark'):
        ch=mat('char',lin('#2A2B2F'),.85); y0=-322; quad('paint',[(-205,y0,.6),(X1,y0,.6),(X1,900,.6),(-205,900,.6)],ch)
        for x0,x1,ya,yb in ((-205,X1,y0-7,y0),(-212,-205,y0-7,900)): quad(f'trim{x0}',[(x0,ya,1.2),(x1,ya,1.2),(x1,yb,1.2),(x0,yb,1.2)],M['gold'])
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,.99,.96,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55
def area(p,to,size,e):
    L=bpy.data.lights.new('a','AREA'); L.energy=e; L.size=size; o=bpy.data.objects.new('a',L); sc.collection.objects.link(o); o.location=p; o.rotation_euler=(mathutils.Vector(to)-mathutils.Vector(p)).to_track_quat('-Z','Y').to_euler()
area((-6,-16,12),(4,0,0),7,2600)
R=np.array(cam['R']); t=np.array(cam['t']); F=np.array([[1,0,0],[0,0,-1],[0,1,0]],float)      # blender (x,y,z) -> wall (x, -z, y): wall y is down, z into the wall
Rw=R@np.array([[1,0,0],[0,0,-1],[0,1,0]],float); C=-Rw.T@t/100.; c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o
B=Rw.T@np.diag([1,-1,-1]); o.matrix_world=mathutils.Matrix([[*B[i],C[i]] for i in range(3)]+[[0,0,0,1]]); c.sensor_width=36; c.lens=36*cam['f']/cam['W']; c.clip_end=1000
sc.render.resolution_x,sc.render.resolution_y=cam['W'],cam['H']; sc.render.use_border=True; sc.render.use_crop_to_border=False
sc.render.border_min_x,sc.render.border_max_x,sc.render.border_min_y,sc.render.border_max_y=.10,1.,1-1000/1659,1.
sc.view_settings.exposure=-2; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'; sc.render.image_settings.color_depth='16'; sc.render.filepath=OUT; bpy.ops.render.render(write_still=True)
