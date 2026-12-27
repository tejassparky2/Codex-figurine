import bpy,json,sys,numpy as np,mathutils
a=sys.argv[sys.argv.index('--')+1:]; OUT,SAMP=a[0],int(a[1]); R='C:/Users/tejas/Documents/figurines/projects/studio_wall/'; S=json.load(open(R+'hc/places.json')); q=np.array(json.load(open(R+'w/s/cam5.json'))['q']); W,H=1500,2000
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences
for t in('OPTIX','CUDA'):
    try: pr.compute_device_type=t; pr.get_devices(); break
    except Exception: pass
for d in pr.devices: d.use=d.type!='CPU'
sc.cycles.device='GPU'; sc.cycles.samples=SAMP; sc.cycles.use_denoising=True; sc.cycles.denoiser='OPENIMAGEDENOISE'; sc.render.film_transparent=True; sc.view_settings.view_transform='Standard'
lin=lambda h:[(c/12.92 if c<=.04045 else((c+.055)/1.055)**2.4) for c in(int(h.lstrip('#')[i:i+2],16)/255 for i in(0,2,4))]
def mat(n,h,rough,metal=0.):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*lin(h),1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; return m
def mesh(n,v,f,ms,l=None,smooth=False):                      # v = blender metres/100: x right, y into the wall, z up
    me=bpy.data.meshes.new(n); me.vertices.add(len(v)); me.vertices.foreach_set('co',(v/100.).astype(np.float32).ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32))
    for m in ms: me.materials.append(m)
    if l is not None: me.polygons.foreach_set('material_index',l.astype(np.int32))
    me.polygons.foreach_set('use_smooth',np.full(len(f),smooth))
    me.update(); me.validate(); o=bpy.data.objects.new(n,me); sc.collection.objects.link(o); return o
B,G=mat('b','#17171A',.42),mat('g','#EDBF22',.33,.35); sh={c:np.load(R+f'hc/shelf_{c}.npz') for c in('black','gold')}; Z=np.load(R+'w/parts.npz'); pals=json.load(open(R+'w/pals.json')); A=121*np.cos(np.pi/6)
for k,s in enumerate(S):
    for c,m in(('black',B),('gold',G)): v=sh[c]['v']; mesh(f's{k}{c}',np.c_[v[:,0]+s['x'],-v[:,2],v[:,1]-s['y']],sh[c]['f'],[m])
    g=s['fig']; v=Z[f'g{g}_v'].astype(float); v=v-[(v[:,0].min()+v[:,0].max())/2,v[:,1].min(),(v[:,2].min()+v[:,2].max())/2]; v*=s['h']/v[:,1].max(); mesh(f'f{k}',np.c_[v[:,0]+s['x'],-(v[:,2]+52),v[:,1]-s['y']-A+1.7],Z[f'g{g}_f'],[mat(f'f{k}_{i}',h,.45) for i,h in enumerate(pals[g])],Z[f'g{g}_l'],True)
w=mesh('wall',np.array([(-300,0,300),(1900,0,300),(1900,0,-1900),(-300,0,-1900)],float),np.array([(0,1,2),(0,2,3)]),[mat('w','#1B1C1E',.8)]); w.is_shadow_catcher=True
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; wd.node_tree.nodes['Background'].inputs[0].default_value=(.95,.98,1,1); wd.node_tree.nodes['Background'].inputs[1].default_value=.55
def area(p,to,size,e,c=(1,1,1)): L=bpy.data.lights.new('a','AREA'); L.energy=e; L.size=size; L.color=c; o=bpy.data.objects.new('a',L); sc.collection.objects.link(o); o.location=p; o.rotation_euler=(mathutils.Vector(to)-mathutils.Vector(p)).to_track_quat('-Z','Y').to_euler()
area((-7,-9,-3),(7,0,-6),6,1500,(1,.98,.95)); area((14,-14,6),(8,0,-6),6,900)                          # window on the left, room light
r=q[:3]; th=np.linalg.norm(r); K=r/th; X=np.array([[0,-K[2],K[1]],[K[2],0,-K[0]],[-K[1],K[0],0]]); Rm=np.eye(3)+np.sin(th)*X+(1-np.cos(th))*X@X
M=np.array([[1,0,0],[0,0,-1],[0,1,0]],float); Rw=Rm@M; t=Rm@np.array([-650.,-600.,0])+q[3:6]; C=-Rw.T@t/100.; Bm=Rw.T@np.diag([1.,-1,-1]); c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o; o.matrix_world=mathutils.Matrix([[*Bm[i],C[i]] for i in range(3)]+[[0,0,0,1]]); c.sensor_fit='HORIZONTAL'; c.sensor_width=36; c.lens=36*q[6]/W; c.clip_end=1000
sc.render.resolution_x,sc.render.resolution_y=1659,2212; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; sc.render.image_settings.color_depth='16'; sc.render.filepath=OUT; bpy.ops.render.render(write_still=True)
