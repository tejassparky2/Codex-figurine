"""Aeternum clock, built to the customer's picture. Unit = hour-mark radius (x 67 = mm at 200 mm). blender -b -P clock.py -- VIEW OUT [samples] [scale]"""
import bpy, bmesh, json, math, sys, os
import numpy as np
from mathutils import Matrix, Vector
H=os.path.dirname(os.path.abspath(__file__)); a=sys.argv[sys.argv.index('--')+1:]; VIEW,OUT=a[0],a[1]; SPP=int(a[2]) if len(a)>2 else 128; SC=float(a[3]) if len(a)>3 else 1
cam=json.load(open(H+'/cam.json')); C=np.array(cam['C'])
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; COL=S.collection
def on(P,h):   # traced on the dial plane -> true place at height h
    P=np.c_[np.array(P,float),np.zeros(len(P))]; return (C+(P-C)*((C[2]-h)/C[2]))[:,:2]
def z1(L,h): L=np.array(L,float); return on(np.c_[L[:,0]/1133.33-1,.58-L[:,1]/1133.33],h)
# ---------- materials
def mat(n,c,rough=.3,metal=0,coat=0,emit=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; I=b.inputs
    I['Base Color'].default_value=(*c,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.06
    return m
def srgb(h): h=h.lstrip('#'); v=[int(h[i:i+2],16)/255 for i in (0,2,4)]; return [x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v]
RED=mat('red',srgb('#B01018'),.30,.35,.35); REDH=mat('red_housing',srgb('#B0121A'),.36,.25,.25); WHITE=mat('white',srgb('#F1F1EF'),.38,0,.25); DIAL=mat('dial',srgb('#EFF0F3'),.5)
BLK=mat('black',srgb('#161214'),.25,.6,.4); INK=mat('ink',srgb('#08080B'),.5); REDI=mat('red_ink',srgb('#A8101A'),.5); GUN=mat('gun',srgb('#4A4B4E'),.25,.9); WALL=mat('wall',srgb('#A83A3E'),.12,.2,.8); PIN=mat('pin',srgb('#77767A'),.35,.9); HUB=mat('hub',srgb('#2A272A'),.35,.7)
LOGO=mat('logo',(.5,0,0),.34,.25,.12); N=LOGO.node_tree; gt=N.nodes.new('ShaderNodeNewGeometry'); sx=N.nodes.new('ShaderNodeSeparateXYZ'); mr=N.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=-.36; mr.inputs['From Max'].default_value=.42; cr=N.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(*srgb('#5A050B'),1); cr.color_ramp.elements[1].color=(*srgb('#F0142A'),1); e=cr.color_ramp.elements.new(.45); e.color=(*srgb('#B80A14'),1)
N.links.new(gt.outputs['Position'],sx.inputs[0]); N.links.new(sx.outputs['Y'],mr.inputs[0]); N.links.new(mr.outputs[0],cr.inputs[0]); N.links.new(cr.outputs[0],N.nodes['Principled BSDF'].inputs['Base Color'])
HU=mat('hand_up',srgb('#DC1A26'),.34,.25,.15); HD=mat('hand_dn',srgb('#4A0509'),.4,.2,.1); BR=mat('black_up',srgb('#6A2028'),.35,.2,.1); BK=mat('black_dn',srgb('#0A0607'),.4,.2,.1)
# ---------- geometry helpers
def obj(n,v,f,m,smooth=None):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(map(float,x)) for x in v],[],[tuple(map(int,x)) for x in f]); me.update(); o=bpy.data.objects.new(n,me); COL.objects.link(o); 
    if m: me.materials.append(m)
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    if smooth: 
        me.shade_smooth(); 
        with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o],selected_editable_objects=[o]): bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth))
    return o
def rev(n,prof,m,a0=0,a1=360,smooth=28,seg=None):
    full=a1-a0>=360; k=seg or int(round((a1-a0)*2)); k=max(k,2); A=np.radians(np.linspace(a0,a1,k+1)); A=A[:-1] if full else A; P=len(prof); v=[(r*math.cos(t),r*math.sin(t),z) for t in A for r,z in prof]; f=[]; M=len(A)
    for i in range(M if full else M-1):
        j=(i+1)%M
        for q in range(P): w=(q+1)%P; f.append((i*P+q,j*P+q,j*P+w,i*P+w))
    if not full: f+= [tuple(range(P)),tuple(range((M-1)*P,M*P))]
    return obj(n,v,f,m,smooth)
def plate(n,polys,h0,h1,m,bev=.004):   # filled outline(s), rounded edge
    cu=bpy.data.curves.new(n,'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'
    for P in polys:
        s=cu.splines.new('POLY'); s.points.add(len(P)-1); s.use_cyclic_u=True
        for q,(x,y) in zip(s.points,P): q.co=(x,y,0,1)
    cu.extrude=max((h1-h0)/2-bev,1e-4); cu.bevel_depth=bev; cu.bevel_resolution=3; cu.offset=-bev; cu.materials.append(m); o=bpy.data.objects.new(n,cu); o.location.z=(h0+h1)/2; COL.objects.link(o); return o
def roof(n,U,L,G,h0,hs,hr,m,m2):  # blade: upper edge U, lower edge L, ridge G (same count, first = tip)
    k=len(U); e=1; v=[]; 
    for P,h in ((U,h0),(U,hs),(G,hr),(L,hs),(L,h0)): v+=[(x,y,h) for x,y in P]
    f=[]
    for i in range(k-1):
        for r in range(4): f.append((r*k+i,r*k+i+1,(r+1)*k+i+1,(r+1)*k+i))
        f.append((i,4*k+i,4*k+i+1,i+1))
    f+=[(0,k,2*k,3*k,4*k),(k-1,2*k-1,3*k-1,4*k-1,5*k-1)]
    o=obj(n,v,f,m); o.data.materials.append(m2)
    for q in o.data.polygons: q.material_index=int(q.index<5*(k-1) and q.index%5 in (2,3))
    b=o.modifiers.new('b','BEVEL'); b.width=.0025; b.segments=2; b.limit_method='ANGLE'; b.angle_limit=math.radians(12); return o
def smooth_poly(P,keep):   # Catmull-Rom through the traced points, corners (indices in keep) stay sharp
    P=np.array(P,float); n=len(P); out=[]
    for i in range(n):
        p1,p2=P[i],P[(i+1)%n]; p0=p1-(p2-p1) if i in keep else P[i-1]; p3=p2+(p2-p1) if (i+1)%n in keep else P[(i+2)%n]
        for t in np.linspace(0,1,9)[:-1]: out.append(.5*((2*p1)+(p2-p0)*t+(2*p0-5*p1+4*p2-p3)*t*t+(3*p1-p0-3*p2+p3)*t**3))
    return np.array(out)
def arc(cx,cy,r,a0=0,a1=360,n=96): t=np.radians(np.linspace(a0,a1,n,endpoint=False)); return np.c_[cx+r*np.cos(t),cy+r*np.sin(t)]
# ---------- case
rev('housing',[(0.2,-.06),(1.485,-.06),(1.4935,-.068),(1.4935,-.10),(1.486,-.112),(1.483,-.13),(1.493,-.50),(1.484,-.54),(1.456,-.565),(0.2,-.565)],REDH)
def bezel():   # white ring as one height field over (angle, radius): no booleans, every edge rounded by its distance to the outline
    ss=lambda x: np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); HW=.35
    wins=[(20.5,64.5),(118.5,159.5),(200.5,242.5),(297.5,339.5)]; RI,RW,RO,RA=1.202,1.338,1.4975,1.346
    ac=[(-15,15),(69.5,113.5),(165,195),(248,292)]; t=[np.arange(-90,270,.4)]
    for q in wins+ac:
        for e in q: e=(e+90)%360-90; t.append(np.arange(e-1.6,e+1.6,.03))
    t=np.unique(np.round(np.concatenate(t),3)); t=t[(t>=-90)&(t<270)]
    def inside(a,q): return max(ss((x-q[0]+HW)/(2*HW))*ss((q[1]-x+HW)/(2*HW)) for x in (a-360,a,a+360))
    W=np.array([max(inside(a,q) for q in wins) for a in t]); A=np.array([max(inside(a,q) for q in ac) for a in t])
    ri=RI+(RW-RI)*W; ro=RO-(RO-RA)*A; th=np.radians(t); u=np.linspace(0,1,61); u=.5-.5*np.cos(np.pi*u); u=.45*u+.55*np.linspace(0,1,61)
    rr=ri[:,None]+(ro-ri)[:,None]*u[None]; X=rr*np.cos(th)[:,None]; Y=rr*np.sin(th)[:,None]
    from mathutils.kdtree import KDTree
    def dens(R): P=np.c_[R*np.cos(th),R*np.sin(th)]; P=np.r_[P,P[:1]]; o=[]; [o.append(a+(b-a)*np.linspace(0,1,max(2,int(np.linalg.norm(b-a)/.0015)+1))[:-1,None]) for a,b in zip(P,P[1:])]; return np.concatenate(o)
    arcs=np.concatenate([np.c_[RW*np.cos(q),RW*np.sin(q)] for q in (np.radians(np.arange(a+.5,b-.5,.05)) for a,b in wins)])
    def near(P):
        kd=KDTree(len(P)); [kd.insert((x,y,0),n) for n,(x,y) in enumerate(P)]; kd.balance(); return np.array([kd.find((x,y,0))[2] for x,y in zip(X.ravel(),Y.ravel())]).reshape(X.shape)
    d=near(np.concatenate([dens(ri),dens(ro)])); dw=near(arcs)
    pr=np.array([(1.19,.146),(1.205,.152),(1.258,.166),(1.30,.160),(1.346,.142),(1.40,.112),(1.45,.076),(1.483,.044),(1.5,.020)]); z=np.interp(rr,pr[:,0],pr[:,1]); z=np.mean([np.interp(rr+o,pr[:,0],pr[:,1]) for o in np.linspace(-.016,.016,9)],0)
    z-=.75*np.maximum(0,.056-dw)                     # chamfer round each window
    b=.009; q=np.clip(b-d,0,b); z-=b-np.sqrt(b*b-q*q)    # rounded edge
    n,m=X.shape; v=np.c_[X.ravel(),Y.ravel(),z.ravel()]; f=[]
    B0=np.c_[X[:,0],Y[:,0],0*t-.05]; B1=np.c_[X[:,-1],Y[:,-1],0*t-.05]; v=np.r_[v,B0,B1]; b0=n*m; b1=b0+n
    for a in range(n):
        c=(a+1)%n; f+=[(a*m+g,a*m+g+1,c*m+g+1,c*m+g) for g in range(m-1)]; f+=[(b0+a,a*m,c*m,b0+c),(a*m+m-1,b1+a,b1+c,c*m+m-1),(b0+a,b0+c,b1+c,b1+a)]
    return obj('bezel',v,f,WHITE,50)
bezel()
rev('ledge',[(1.285,-.05),(1.285,.052),(1.345,.052),(1.345,-.05)],WHITE)
acc=[(-15,15),(69.5,113.5),(165,195),(248,292)]
for i,(s,e) in enumerate(acc):
    o=rev('accent%d'%i,[(1.349,-.055),(1.349,.110),(1.38,.106),(1.42,.088),(1.450,.062),(1.464,.038),(1.467,.018),(1.467,-.055)],RED,s+.2,e-.2,smooth=None); b=o.modifiers.new('b','BEVEL'); b.width=.006; b.segments=4; b.limit_method='ANGLE'; b.angle_limit=math.radians(35)
    with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o],selected_editable_objects=[o]): bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30))
def bead(n,r0,r1,z0,zt,m):   # rounded ring
    t=np.linspace(0,np.pi,17); cx,rr=(r0+r1)/2,(r1-r0)/2; rev(n,[(cx-rr*abs(math.cos(x))**.75*np.sign(math.cos(x)),z0+(zt-z0)*math.sin(x)**.75) for x in t]+[(r1,-.06),(r0,-.06)],m,smooth=50,seg=360)
bead('ring1',1.146,1.206,.135,.172,RED); bead('ring2',1.214,1.288,.07,.116,RED)
rev('gunlip',[(1.108,.10),(1.110,.122),(1.116,.134),(1.124,.139),(1.138,.136),(1.150,.126),(1.150,0),(1.108,0)],GUN,smooth=60)
rev('wall',[(1.073,-.02),(1.073,.002),(1.1085,.118),(1.12,.118),(1.12,-.02)],WALL,smooth=60)
rev('dial',[(.001,-.03),(1.10,-.03),(1.10,0),(.001,0)],DIAL)
# ---------- dial print
K=z1
C1=[(1540,243),(1490,180),(1420,120),(1335,70),(1250,41),(1165,30),(1080,38),(990,75),(910,130),(842,210),(800,285),(778,358),(710,395),(100,768),(250,708),(500,600),(800,482),(870,455),(905,432),(915,395),(938,348),(978,293),(1030,246),(1090,215),(1150,203),(1212,212),(1280,245),(1335,283),(1385,315)]
L2=[(225,978),(500,885),(760,800),(905,748),(935,810),(975,865),(1030,918),(1090,951),(1160,967),(1235,961),(1318,938),(1280,985),(1230,1025),(1165,1062),(1105,1082),(1050,1080),(980,1057),(910,1012),(850,957),(805,904),(760,906),(550,932)]
R3=[(1605,400),(1622,470),(1628,560),(1618,660),(1590,760),(1545,850),(1480,930),(1400,1000),(1305,1054),(1205,1088),(1280,1043),(1340,990),(1390,928),(1430,850),(1458,770),(1472,680),(1472,580),(1460,495)]
S4=[(318,556),(440,492),(560,422),(645,386),(655,390),(560,444),(450,506)]; F5=[(730,568),(758,527),(792,504),(850,494),(960,500),(960,540),(850,528),(800,540)]
TL=.030
for n,P,kp in (('logo_top',C1,{0,11,12,13,14,17,18,28}),('logo_low',L2,{0,1,2,3,10,14,19,20,21}),('logo_right',R3,{0,9,17}),('logo_small',S4,{0,3,4}),('logo_fin',F5,{0,4,5})):
    plate(n,[K(smooth_poly(P,kp),TL if n!='logo_small' else .02)],0,TL if n!='logo_small' else .02,LOGO,.0035 if n not in('logo_small','logo_fin') else .002)
roof('logo_black',K([(15,965),(400,780),(700,640),(880,555),(1060,470)],.03),K([(15,966),(250,893),(600,792),(920,700),(1060,662)],.03),K([(15,965.5),(330,838),(650,715),(900,627),(1060,568)],.05),0,.012,.052,BR,BK)
def box(n,cx,cy,L,W,ang,h,m): c,s=math.cos(ang),math.sin(ang); plate(n,[[(cx+x*c-y*s,cy+x*s+y*c) for x,y in ((-L/2,-W/2),(L/2,-W/2),(L/2,W/2),(-L/2,W/2))]],0,h,m,.0012)
for h in range(12): t=math.radians(90-30*h); box('tick%d'%h,math.cos(t),math.sin(t)+.006,.076,.0205,t,.008,INK)
for h in range(12):
    if h in (2,8,9,10): continue
    t=math.radians(90-30*h); box('small%d'%h,.004+.497*math.cos(t),.090+.529*math.sin(t),.050,.0145,t,.006,INK)
# ---------- lettering
F7=bpy.data.fonts.load(H+'/font/mi700.ttf'); F5f=bpy.data.fonts.load(H+'/font/mi500.ttf'); F4f=bpy.data.fonts.load(H+'/font/mi440.ttf')
def bbox(o): bpy.context.view_layer.update(); q=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); M=q.to_mesh(); V=np.array([v.co[:] for v in M.vertices]); return V.min(0),V.max(0)
def text(n,s,font,x0,x1,y0,y1,m,sp=1,h=.006):
    c=bpy.data.curves.new(n,'FONT'); c.body=s; c.font=font; c.size=.1; c.space_character=sp; c.extrude=h/2; c.materials.append(m); o=bpy.data.objects.new(n,c); COL.objects.link(o); a,b=bbox(o); sx,sy=(x1-x0)/(b[0]-a[0]),(y1-y0)/(b[1]-a[1]); o.scale=(sx,sy,1); o.location=(x0-a[0]*sx,y0-a[1]*sy,h/2)
X=lambda p:(p-900)/782.6
plate('AETERNUM_A',[[(-.623,-.597),(-.5486,-.492),(-.5156,-.492),(-.4735,-.597),(-.5145,-.597),(-.5375,-.524),(-.590,-.597)]],0,.006,INK,.0005)
for ch,x0,x1 in (('E',556,645),('T',673,760),('E',775,864),('R',885,980),('N',1006,1110),('U',1145,1250),('M',1258,1384)): text('AET_'+ch+str(x0),ch,F7,X(x0),X(x1),-.5985 if ch=='U' else -.597,-.492,INK)
for ch,x0,x1 in (('R',627,680),('A',730,778),('C',836,880),('I',935,956),('N',1010,1060),('G',1118,1165)): text('RAC_'+ch,ch,F5f,X(x0),X(x1),-.706,-.650,REDI)
text('tagline','FOREVER IN MOTION.',F4f,X(568),X(1224),-.801,-.751,INK,1.16)
plate('line_l',[[(X(380),-.6755),(X(588),-.669),(X(588),-.684)]],0,.005,REDI,.0004); plate('line_r',[[(X(1415),-.6775),(X(1208),-.671),(X(1208),-.686)]],0,.005,REDI,.0004)
# ---------- hands
rev('hub',[(.001,0),(.095,0),(.095,.055),(.088,.062),(.001,.062)],HUB,seg=64).location=(0,.062,0)
h1=.075; roof('hand_hour',K([(508,227),(800,372),(1050,502),(1205,618),(1250,711)],h1),K([(508,228),(700,386),(960,600),(1060,645),(1250,712)],h1),K([(508,227.5),(760,380),(1005,556),(1085,618),(1250,711.5)],h1+.022),.058,.068,.098,HU,HD)
h2=.115; roof('hand_minute',K([(2084,18),(1700,214),(1180,478),(1040,535),(1000,588),(912,706)],h2),K([(2084,20),(1700,264),(1212,606),(1150,655),(1030,684),(912,707)],h2),K([(2084,19),(1700,238),(1170,536),(1085,592),(1020,634),(912,706.5)],h2+.025),.100,.108,.142,HU,HD)
pc=K([(1062,611)],.14)[0]; o=rev('pin',[(.001,.10),(.027,.10),(.027,.138),(.022,.144),(.001,.144)],PIN,seg=48); o.location=(pc[0],pc[1],0)
# ---------- glass: clear, mirrors a softbox whose edge falls where the picture has it
g=bpy.data.materials.new('glass'); g.use_nodes=True; N=g.node_tree; N.nodes.clear(); o_=N.nodes.new('ShaderNodeOutputMaterial'); mx=N.nodes.new('ShaderNodeMixShader'); tr=N.nodes.new('ShaderNodeBsdfTransparent'); gl=N.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=0.004; mx.inputs[0].default_value=.012
N.links.new(tr.outputs[0],mx.inputs[1]); N.links.new(gl.outputs[0],mx.inputs[2]); N.links.new(mx.outputs[0],o_.inputs[0])
GZ=.150; glass=obj('glass',[(1.13*math.cos(t),1.13*math.sin(t),GZ) for t in np.radians(np.arange(0,360,2))],[tuple(range(180))],g); glass.visible_shadow=False
for p in glass.data.polygons: pass
def emit(n,v,f,strength,col=(1,1,1),fade=None):
    m=bpy.data.materials.new(n); m.use_nodes=True; N=m.node_tree; N.nodes.clear(); o_=N.nodes.new('ShaderNodeOutputMaterial'); e=N.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=strength
    if fade is not None:
        at=N.nodes.new('ShaderNodeAttribute'); at.attribute_name='fade'; mu=N.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=strength; N.links.new(at.outputs['Fac'],mu.inputs[0]); N.links.new(mu.outputs[0],e.inputs[1])
    N.links.new(e.outputs[0],o_.inputs[0]); o=obj(n,v,f,m)
    if fade is not None: at=o.data.attributes.new('fade','FLOAT','POINT'); at.data.foreach_set('value',fade)
    return o
# the pale sheen of the picture, as a film on the glass: straight edge on the right, fading to the lower left
ed=on([(.309,1.2),(.199,1.0),(.089,.8),(-.021,.6),(-.131,.4),(-.241,.2),(-.35,0),(-.46,-.2),(-.57,-.4)],GZ); st=[.20,.19,.17,.13,.085,.05,.03,.012,0]
fv,fa,ff=[],[],[]; ys=1.128*np.cos(np.linspace(.004,2.05,90)); ys=ys[ys>ed[-1,1]]; o_=np.argsort(ed[:,1])
for y in ys:
    x=np.interp(y,ed[o_,1],ed[o_,0]); a=np.interp(y,ed[o_,1],np.array(st)[o_]); H2=math.sqrt(1.128**2-y*y); x=min(x,H2)
    for k in range(9): fv.append((x+(-H2-x)*k/8,y,GZ+.001)); fa.append(a*(1-.35*k/8))
for i in range(len(ys)-1): ff+=[(i*9+k,i*9+k+1,i*9+k+10,i*9+k+9) for k in range(8)]
m=bpy.data.materials.new('sheen'); m.use_nodes=True; N=m.node_tree; N.nodes.clear(); oo=N.nodes.new('ShaderNodeOutputMaterial'); ad=N.nodes.new('ShaderNodeAddShader'); tt=N.nodes.new('ShaderNodeBsdfTransparent'); e=N.nodes.new('ShaderNodeEmission'); at=N.nodes.new('ShaderNodeAttribute'); at.attribute_name='fade'
N.links.new(at.outputs['Fac'],e.inputs[1]); N.links.new(tt.outputs[0],ad.inputs[0]); N.links.new(e.outputs[0],ad.inputs[1]); N.links.new(ad.outputs[0],oo.inputs[0])
o=obj('sheen',fv,ff,m); o.data.attributes.new('fade','FLOAT','POINT').data.foreach_set('value',fa); o.visible_shadow=False; o.visible_diffuse=False; o.visible_glossy=False
# ---------- light, background
def area(n,loc,size,power,col=(1,1,1),sy=None,at=(0,0,0)):
    l=bpy.data.lights.new(n,'AREA'); l.energy=power; l.size=size; l.color=col
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=bpy.data.objects.new(n,l); COL.objects.link(o); o.location=loc; o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.visible_glossy=n not in('fill','low','key'); return o
area('key',(-1.6,3.6,8.5),2.4,330); area('fill',(-5,0,5),4,60); area('strip',(-6,3.5,4),1.2,70,sy=7); area('top',(-1.3,6,3.7),2.4,260); area('rim',(6.0,3.0,1.6),1.0,240,sy=5); area('low',(3,-5,5),3,30)
W=bpy.data.worlds.new('w'); S.world=W; W.use_nodes=True; N=W.node_tree; tc=N.nodes.new('ShaderNodeTexCoord'); sp=N.nodes.new('ShaderNodeSeparateXYZ'); ra=N.nodes.new('ShaderNodeValToRGB'); ma=N.nodes.new('ShaderNodeMapRange'); ma.inputs['From Min'].default_value=-.7; ma.inputs['From Max'].default_value=.9
N.links.new(tc.outputs['Generated'],sp.inputs[0]); N.links.new(sp.outputs['Y'],ma.inputs[0]); N.links.new(ma.outputs[0],ra.inputs[0]); ra.color_ramp.elements[0].color=(.015,.015,.017,1); ra.color_ramp.elements[1].color=(.62,.63,.65,1); N.links.new(ra.outputs[0],N.nodes['Background'].inputs[0]); N.nodes['Background'].inputs[1].default_value=.62
cb=mat('carbon',(.05,.05,.055),.35,.4,.25); N=cb.node_tree; im=N.nodes.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(H+'/carbon.png'); im.image.colorspace_settings.name='Non-Color'; tc=N.nodes.new('ShaderNodeTexCoord'); mp=N.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(6.5,6.5,1); N.links.new(tc.outputs['Object'],mp.inputs[0]); N.links.new(mp.outputs[0],im.inputs[0])
rp=N.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color=(.004,.004,.005,1); rp.color_ramp.elements[1].color=(.060,.061,.065,1); rp.color_ramp.elements[1].position=.75; N.links.new(im.outputs[0],rp.inputs[0]); N.links.new(rp.outputs[0],N.nodes['Principled BSDF'].inputs['Base Color'])
bg=obj('back',[(-12,-12,-.575),(12,-12,-.575),(12,12,-.575),(-12,12,-.575)],[(0,1,2,3)],cb)
if VIEW=='match': area('glow',(2.05,-.1,-.36),.12,14,(1,.05,.04),sy=2.2,at=(2.3,-.1,-.575))
# ---------- camera
cd=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cd); COL.objects.link(co); S.camera=co; cd.sensor_width=36; cd.sensor_fit='HORIZONTAL'
if VIEW=='match':
    M=np.eye(4); M[:3,:3]=np.diag([1,-1,-1])@np.array(cam['R']); M[:3,3]=np.diag([1,-1,-1])@np.array(cam['t']); co.matrix_world=Matrix(np.linalg.inv(M).tolist()); cd.lens=cam['f']/750*36; S.render.resolution_x,S.render.resolution_y=int(750*SC),int(563*SC)
else:
    az,el={'front':(0,0),'angle':(28,8),'left':(-30,8)}[VIEW]; d=11; az,el=math.radians(az),math.radians(el); co.location=(d*math.sin(az)*math.cos(el),d*math.sin(el),d*math.cos(az)*math.cos(el)); zc=(co.location-Vector((0,0,-.1))).normalized(); xc=Vector((0,1,0)).cross(zc).normalized(); co.rotation_euler=Matrix((xc,zc.cross(xc),zc)).transposed().to_euler(); cd.lens=36*d/3.6; S.render.resolution_x=S.render.resolution_y=int(1000*SC)
S.render.engine='CYCLES'; S.cycles.samples=SPP; S.cycles.use_denoising=True; S.cycles.max_bounces=8; S.view_settings.view_transform='Standard'; S.view_settings.exposure=-.42; S.render.image_settings.file_format='PNG'
pr=bpy.context.preferences.addons['cycles'].preferences
for k in ('OPTIX','CUDA'):
    try: pr.compute_device_type=k; pr.get_devices(); [setattr(q,'use',q.type!='CPU') for q in pr.devices]; S.cycles.device='GPU'; break
    except Exception as e: print(k,e)
S.render.filepath=H+'/'+OUT; bpy.ops.wm.save_as_mainfile(filepath=H+'/clock_'+VIEW+'.blend'); bpy.ops.render.render(write_still=True)
