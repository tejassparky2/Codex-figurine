"""Clock alone on white, all sides.  blender -b clock_front.blend -P sides.py -- OUT_DIR SPP SIZE yaw[,yaw..]   (yaw: 0 front, 90 right side, 180 back, 270 left side; the clock turns, lights and camera stay)
Back = our proposal: the customer's picture does not show it.  Standard quartz movement 56 x 56 x 16 mm in a pocket, hanger loop on top (1 unit = 67 mm)."""
import bpy, bmesh, math, sys; from mathutils import Vector, Matrix
a=sys.argv[sys.argv.index('--')+1:]; OUT,SPP,SZ=a[0],int(a[1]),int(a[2]); YAW=[float(x) for x in a[3].split(',')]; STAND=len(a)>4 and a[4]=='stand'; S=bpy.context.scene; COL=S.collection; D=bpy.data
for n in ('back','sheen'): D.objects.remove(D.objects[n])
for o in [o for o in D.objects if o.type=='LIGHT']: D.objects.remove(o)
clk=[o for o in D.objects if o.type in('MESH','CURVE','FONT')]
def mat(n,c,r,metal=0):
    m=D.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value=(*c,1); b['Roughness'].default_value=r; b['Metallic'].default_value=metal; return m
PL=mat('movement',(.012,.012,.013),.42); ST=mat('steel',(.62,.62,.64),.28,1); BR=mat('brass',(.62,.42,.14),.3,1)
def box(n,c,s,m,bev=.02):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); me=D.meshes.new(n); bm.to_mesh(me); bm.free(); me.transform(Matrix.Translation(c)@Matrix.Diagonal((*s,1))); o=D.objects.new(n,me); COL.objects.link(o); me.materials.append(m)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=4
    return o
def cyl(n,c,r,h,m,bev=.008,seg=72,axis='Z'):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r,depth=h); me=D.meshes.new(n); bm.to_mesh(me); bm.free(); me.transform(Matrix.Translation(c)@(Matrix.Rotation(math.pi/2,4,'Y') if axis=='X' else Matrix.Identity(4))); o=D.objects.new(n,me); COL.objects.link(o); me.materials.append(m); me.shade_smooth()
    b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3; b.limit_method='ANGLE'; return o
H=D.objects['housing']; zb=min((H.matrix_world@v.co).z for v in H.data.vertices); print('BACK z',zb)
red=H.data.materials[0]; new=[]      # housing again as one turned profile with a closed, recessed back (a boolean left wrinkles)
PR=[(.001,-.06),(1.485,-.06),(1.4935,-.068),(1.4935,-.10),(1.486,-.112),(1.483,-.13),(1.493,-.50),(1.484,-.54),(1.470,-.556),(1.452,-.565),(1.318,-.565),(1.306,-.560),(1.300,-.548),(1.300,-.46),(1.290,-.45),(.001,-.45)]
n=720; P=len(PR); v=[(r*math.cos(2*math.pi*k/n),r*math.sin(2*math.pi*k/n),z) for k in range(n) for r,z in PR]; f=[(k*P+q,((k+1)%n)*P+q,((k+1)%n)*P+q+1,k*P+q+1) for k in range(n) for q in range(P-1)]
me=D.meshes.new('h2'); me.from_pydata(v,[],f); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(red); H.data=me; H.modifiers.clear(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
mz=zb+.085
new+= [box('mv',(0,0,mz+.06),(.84,.84,.20),PL,.03), box('lid',(0,-.24,mz-.045),(.80,.24,.03),PL,.012)]
bat=cyl('bat',(0,-.24,mz-.035),.10,.70,ST,.01,48,'X'); new+= [bat, cyl('knob',(.22,.16,mz-.06),.10,.05,PL,.006,28), cyl('nut',(0,.16,mz-.05),.07,.03,BR,.004,6)]
# hanger loop on the movement, as on every standard clock movement
new.append(box('tab',(0,.50,mz+.02),(.30,.20,.03),ST,.012)); t=box('slot',(0,.53,mz+.02),(.14,.06,.2),ST,.02); b=new[-1].modifiers.new('c','BOOLEAN'); b.object=t; b.solver='EXACT'; t.hide_render=True
piv=D.objects.new('piv',None); COL.objects.link(piv); piv.location=(0,0,-.2); bpy.context.view_layer.update()
for o in clk+new+[t]: o.parent=piv; o.matrix_parent_inverse=piv.matrix_world.inverted()
if STAND:     # black wire plate stand with ball tips (owner's picture 2026-12-17): two bent wires, back bar, cross bar; the clock leans back 14 degrees
    TH=math.radians(14); r=.045; hw=.5; Y0=-1.495; BK=mat('stand',(.010,.010,.011),.36,.6)
    def wire(n,P,fil=.13):
        P=[Vector(p) for p in P]; Q=[P[0]]
        for p,q,s_ in zip(P,P[1:],P[2:]):
            u=(p-q).normalized(); w=(s_-q).normalized(); f=min(fil,(p-q).length*.45,(s_-q).length*.45); Q+=[(1-t)**2*(q+u*f)+2*t*(1-t)*q+t*t*(q+w*f) for t in [k/12 for k in range(13)]]
        Q.append(P[-1]); cu=D.curves.new(n,'CURVE'); cu.dimensions='3D'; sp=cu.splines.new('POLY'); sp.points.add(len(Q)-1)
        for a_,b_ in zip(sp.points,Q): a_.co=(b_.x,b_.y+Y0,b_.z,1)
        cu.bevel_depth=r; cu.bevel_resolution=10; cu.use_fill_caps=True; cu.materials.append(BK); o=D.objects.new(n,cu); COL.objects.link(o); o.parent=piv; o.matrix_parent_inverse=piv.matrix_world.inverted(); return o
    H_=2.15; top=(H_,-H_*math.tan(TH)); fz=.905; bz=-1.35
    wire('frame',[(-hw,.36,fz),(-hw,r,fz),(-hw,r,0),(-hw,top[0],top[1]),(-hw,r,bz),(hw,r,bz),(hw,top[0],top[1]),(hw,r,0),(hw,r,fz),(hw,.36,fz)]); wire('cross',[(-hw,r,-.045),(hw,r,-.045)])
    for x in (-hw,hw):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=.088,location=(x,.40+Y0,fz)); b=bpy.context.object; b.data.materials.append(BK); b.data.shade_smooth(); b.parent=piv; b.matrix_parent_inverse=piv.matrix_world.inverted()
    M=Matrix.Translation((0,1.604+Y0,.241))@Matrix.Rotation(-TH,4,'X')
    for o in clk+new+[t]: o.matrix_parent_inverse=o.matrix_parent_inverse@Matrix.Identity(4); o.matrix_world=M@o.matrix_world
def area(n,loc,size,power,sy=None):
    l=D.lights.new(n,'AREA'); l.energy=power; l.size=size
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=D.objects.new(n,l); COL.objects.link(o); o.location=loc; o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.visible_glossy=n!='front'; return o
area('key',(-3.2,5.2,6.5),3.2,330); area('front',(1.5,1.5,9),5,95); area('right',(6.5,2.2,2.5),1.6,200,6); area('left',(-6.5,1.5,1.5),1.6,130,6)
W=S.world.node_tree; [W.links.remove(l) for l in list(W.links) if l.to_node.type=='BACKGROUND']; bg=next(n for n in W.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(1,1,1,1); bg.inputs[1].default_value=.30
fl=box('floor',(0,-1.495-.01,0),(60,.02,60),WH:=mat('floor',(.8,.8,.8),.8),0); fl.is_shadow_catcher=True; fl.visible_glossy=False
c=S.camera; el=math.radians(5); d=11.5; c.location=(0,d*math.sin(el),d*math.cos(el)); zc=(c.location-Vector((0,-.02,-.15))).normalized(); xc=Vector((0,1,0)).cross(zc).normalized(); c.rotation_euler=Matrix((xc,zc.cross(xc),zc)).transposed().to_euler(); c.data.lens=36*d/3.75
S.render.film_transparent=True; S.render.image_settings.color_mode='RGBA'; S.render.resolution_x=S.render.resolution_y=SZ; S.cycles.samples=SPP; S.cycles.use_denoising=True; S.view_settings.exposure=-.30
pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='OPTIX'; pr.get_devices(); [setattr(q,'use',q.type!='CPU') for q in pr.devices]; S.cycles.device='GPU'
for y in YAW: piv.rotation_euler=(0,math.radians(-y),0); S.render.filepath=f'{OUT}/{"s" if STAND else "w"}_{int(y)}.png'; bpy.ops.render.render(write_still=True)
