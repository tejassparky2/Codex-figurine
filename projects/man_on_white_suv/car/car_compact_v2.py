"""car.py : the white SUV built in code, no Tripo (owner 2026-12-29 "Can you make car in blender or our engine rather then tripo?").
Every outline is read off the picture art/suv_car_flat1.png (px), mirrored left/right; the depth comes from a side profile.  Each colour is its own closed body with exact borders.
x = across (0 = middle), y = depth (0 = front of the bumper, + = back), z = up (0 = ground), mm.  K = mm per picture pixel (0.1345 = 18 cm with the head 60 % bigger)."""
import numpy as np, manifold3d as mf, sys, time, math
from scipy.ndimage import gaussian_filter, distance_transform_edt as edt
from skimage.measure import marching_cubes
K=0.1345; D='projects/man_on_white_suv/car/w/'; M=mf.Manifold; CS=mf.CrossSection; mf.set_circular_segments(72); t0=time.time()
BACK=250.0; H=.45
X=lambda x:(np.asarray(x,float)-512)*K; Z=lambda y:(1455-np.asarray(y,float))*K
# ---- outline of the body seen from the front (left half, px)
OUT=[(512,564),(400,565),(320,567),(290,571),(265,575),(250,583),(235,597),(225,612),(215,635),(200,672),(190,705),(180,735),(170,765),(165,785),(160,806),(152,832),(140,843),(120,857),(100,877),(85,900),(74,920),(60,946),(48,975),(39,1002),(34,1040),(31,1090),(30,1150),(32,1200),(36,1225),(42,1250),(50,1275),(62,1297),(75,1310),(90,1320),(110,1326),(150,1334),(190,1339),(240,1342),(265,1337),(290,1332),(512,1331)]
oy=np.array([p[1] for p in OUT[:-6]],float); ox=np.array([p[0] for p in OUT[:-6]],float)
def halfw(z):                                   # half width at height z, mm
    y=1455-z/K; return np.where(y<564,0,np.interp(y,oy,(512-ox)*K))
# ---- side profile: depth of the front in the middle, by height
PZ=np.array([12,16.5,19,24,30,36,40,44,56,66,70,72.5,74.2,76.4,78.8,81.0,83.2,85.4,86.8,89,96,104,112,114.6,116.4,118,119.2,119.9,120.2])
PY=np.array([6.,3.6,2.,.4,0.,.4,1.4,2.2,3.2,4.4,5.2,7.,11.,18.,28.,39.,51.,62.,67.,70.,78.5,88.,97.5,101,106,113,120,127,135])
# ---- the back (picture art/suv_car_back1.png): how far the skin lies in front of the last millimetre, by height
QZ=np.array([12,17,24,30,34,40,45,60,76,83.5,90,112,114.4,116.4,118,119.2,119.9,120.2]); QY=np.array([5.,3.,1.,0.,0.,1.5,4.,4.5,5.,7.,9.2,17.,19.,23.,29.,36.,43.,52.])
def bulge(q): return np.interp(q,[0,.35,.55,.7,.8,.88,.94,.98,1.0],[0,.5,1.7,4.0,7.2,11.5,16.,20.5,26.])
xs=np.arange(-68,68+H,H); ys=np.arange(-4,BACK+6,H); zs=np.arange(8,124,H)
W=np.maximum(halfw(zs),1e-3); P=np.interp(zs,PZ,PY)
xx=np.abs(xs)[:,None,None]; yy=ys[None,:,None]; ww=W[None,None,:]; s=np.interp(zs,[0,34,50,66,86,92,115],[.7,.7,1,1.05,.8,.45,.45])[None,None,:]
q=np.clip(xx/ww,0,1.2); low=np.interp(np.abs(xs),(512-np.array([p[0] for p in OUT[-9:]])[::-1])*K,(1455-np.array([p[1] for p in OUT[-9:]])[::-1])*K)[:,None,None]
Q=np.interp(zs,QZ,QY)[None,None,:]; f=np.maximum(np.maximum(np.maximum(xx-ww,(yy-(BACK-Q-bulge(q)*s*.8))*.8),(P[None,None,:]+bulge(q)*s-yy)*.8),low-zs[None,None,:]).astype(np.float32)
# smooth field, no steps of the grid: blur the outline functions (rounds the edges about 1.5 mm), then divide by the slope = distance to the skin
f=gaussian_filter(np.clip(f,-9,9),2.4/H*.5); g3=np.gradient(f,H); gm=np.sqrt(sum(q*q for q in g3)); del g3; sd=f/np.maximum(gaussian_filter(gm,1.5),.35); sd=gaussian_filter(np.clip(sd,-9,9),1.2).astype(np.float32); del f,gm; print('body field',sd.shape,'%.0f s'%(time.time()-t0))
CACHE={}
def L(h):                                        # the body grown (+) or shrunk (-) by h mm
    if h not in CACHE:
        g=np.pad(sd,1,constant_values=9.); v,fc,_,_=marching_cubes(g,h); v=(v-1)*H+np.array([xs[0],ys[0],zs[0]]); m=M(mf.Mesh(v.astype(np.float32),fc[:,::-1].astype(np.uint32)))
        if m.volume()<0 or m.is_empty(): m=M(mf.Mesh(v.astype(np.float32),fc.astype(np.uint32)))
        CACHE[h]=m.simplify(.006)
    return CACHE[h]
def poly(pts,mirror=True,grow=0.):               # px outline of the left half -> outline in mm on both sides
    c=CS([np.stack([X([p[0] for p in pts]),Z([p[1] for p in pts])],1)],mf.FillRule.NonZero)
    if grow: c=c.offset(grow*K,mf.JoinType.Round)
    return c+c.mirror((1,0)) if mirror else c
def ell(cx,cy,rx,ry,mirror=True): t=np.linspace(0,2*math.pi,96,endpoint=False); return poly([(cx+rx*math.cos(a),cy+ry*math.sin(a)) for a in t],mirror)
def along_y(c,y0,y1): return M.extrude(c,y1-y0).rotate((90,0,0)).translate((0,y1,0))       # (x,z) outline pushed through the car from the front
def along_x(pts,u0,u1):                          # (y,z) outline on both flanks, mm
    c=CS([np.array(pts,float)],mf.FillRule.NonZero); m=M.extrude(c,u1-u0).rotate((90,0,90)).translate((u0,0,0)); return m+m.mirror((1,0,0))
WHITE,BLACK,SILVER,ORANGE=0,1,2,3
parts=[[WHITE,L(0.)]]
def put(P,hin,hout,col):                         # inside the prism P: everything above depth hin goes, a layer hin..hout of the new colour comes
    cut=P-L(hin)
    for q in parts: q[1]=q[1]-cut
    if col is not None: parts.append([col,(P^L(hout))-L(hin)])
F0,F1=-15,30
frame=[(512,920),(275,920),(262,922),(250,929),(238,940),(225,960),(212,982),(205,997),(206,1010),(214,1017),(231,1020),(234,1008),(243,993),(255,975),(266,958),(276,948),(290,943),(512,943)]
grille=[(512,940),(290,940),(270,950),(252,975),(238,995),(229,1012),(229,1022),(238,1035),(250,1065),(265,1105),(276,1146),(285,1156),(512,1158)]
strip=[(90,1013),(96,1008),(230,1023),(236,1032),(250,1070),(262,1105),(273,1142),(271,1150),(262,1152),(250,1144),(232,1112),(216,1080),(204,1057),(194,1049),(175,1045),(96,1035),(90,1028)]
hl=[(84,914),(100,921),(235,941),(236,946),(222,965),(208,990),(203,1013),(197,1017),(100,1006),(64,1001),(57,992),(57,975),(63,950),(70,930),(77,918)]
orange=[(53,985),(60,1002),(68,1006),(86,1010),(88,1030),(91,1054),(86,1059),(60,1053),(47,1045),(40,1030),(39,1008),(44,993)]
under=[(94,1034),(175,1045),(196,1050),(206,1062),(214,1077),(206,1079),(95,1061)]
fogb=[(90,1153),(155,1160),(165,1165),(172,1180),(180,1197),(190,1202),(240,1209),(400,1212),(512,1212),(512,1268),(250,1265),(200,1259),(95,1246),(82,1240),(74,1225),(73,1180),(78,1160),(84,1154)]
fogs=[(95,1166),(150,1174),(158,1180),(185,1240),(183,1246),(175,1248),(92,1235),(83,1225),(81,1180),(86,1168)]
wind=[(512,602),(400,603),(263,608),(275,587),(263,584),(250,600),(240,625),(225,665),(210,710),(197,755),(188,790),(187,800),(192,808),(205,811),(512,808)]
crease=[(109,918),(110,900),(115,881),(130,860),(150,842),(166,827),(182,814)]
def line(pts,w): c=CS.circle(w/2); p=np.stack([X([a for a,_ in pts]),Z([b for _,b in pts])],1); g=CS.batch_boolean([CS.batch_hull([c.translate(p[i]),c.translate(p[i+1])]) for i in range(len(p)-1)],mf.OpType.Add); return g+g.mirror((1,0))
y=along_y; g=4.5
put(y(line(crease,.9),F0,72),-.7,None,None)
put(y(poly(wind),50,BACK-8),-1.6,-.4,BLACK)
bk=poly(frame,grow=g)+poly(grille,grow=1.5)+poly(strip,grow=g)+poly(hl,grow=g)+poly(under,grow=1)+poly(orange,grow=2.5)
put(y(bk,F0,F1),-2.4,-.7,BLACK)
put(y(poly(grille),F0,F1),-3.8,-2.2,BLACK)
for b in ([(260,973),(512,974),(512,1009),(250,1008),(243,1002),(254,978)],[(249,1046),(512,1052),(512,1083),(263,1080),(256,1074),(246,1050)],[(272,1112),(512,1116),(512,1146),(286,1145),(280,1139),(270,1116)]): put(y(poly(b),F0,F1),-3.8,-.6,SILVER)
put(y(poly(frame),F0,F1),-2.4,.35,SILVER); put(y(poly(strip),F0,F1),-2.4,.25,SILVER)
put(y(poly(hl),F0,F1),-2.4,.0,SILVER); put(y(poly(orange),F0,F1),-2.4,.0,ORANGE)
for cx,cy in ((106,970),(172,980)): put(y(ell(cx,cy,28,28),F0,F1),-2.4,-.5,BLACK); put(y(ell(cx,cy,22,22),F0,F1),-2.4,.45,SILVER)
put(y(ell(512,1016,75,55,False),F0,F1),-3.8,.1,BLACK)
ring=lambda cx,cy,rx,ry,w: ell(cx,cy,rx,ry,False)-ell(cx,cy,rx-w,ry-w,False)
put(y(ring(512,1016,67,47,11)+ring(512,1016,17,39,8)+ring(512,997,43,20,8),F0,F1),-3.8,.8,SILVER)
put(y(poly(fogb),F0,F1),-3.,-1.5,BLACK); put(y(poly(fogs),F0,F1),-3.,-.3,SILVER); put(y(ell(115,1200,26,26),F0,F1),-3.,-.9,BLACK); put(y(ell(115,1200,20.5,20.5),F0,F1),-3.,.2,SILVER)
pl=CS.square((224*K-2.4,110*K-2.4),True).offset(1.2,mf.JoinType.Round).translate((0,float(Z(1229)))); put(y(pl,F0,F1),-3.,1.,WHITE)
# ---- flanks: window, door gap, wheel arch
A2=190.; WL,WH=89,110.5
for w in ([(80,WL),(124.5,WL),(124.5,WH),(104.5,WH)],[(129,WL),(176,WL),(176,WH),(129,WH)],[(180.5,WL),(232,WL),(224,WH),(180.5,WH)]): put(along_x(w,25,70),-1.6,-.4,BLACK)
gr=lambda y0,z0,y1,z1,w=.75: along_x([(y0-w/2,z0-(w/2 if z0==z1 else 0)),(y1-w/2 if z0!=z1 else y1,z1-(w/2 if z0==z1 else 0)),(y1+w/2 if z0!=z1 else y1,z1+(w/2 if z0==z1 else 0)),(y0+w/2 if z0!=z1 else y0,z0+(w/2 if z0==z1 else 0))],30,70)
for q in (gr(77,28,79,87.5),gr(126.7,28,126.7,87.5),gr(178.2,53,178.2,87.5),gr(77,28,163,28)): put(q,-.6,None,None)
for y0 in (111,162): put(along_x([(y0,77),(y0+11,77),(y0+11,80),(y0,80)],30,70),-1.,.9,WHITE)
put(along_x([(68,8),(172,8),(172,23),(68,23)],30,70),-1.6,-.2,BLACK)
# ---- the back
B0,B1=BACK-30,BACK+15
tl=[(118,884),(185,888),(191,895),(191,1085),(130,1081),(100,1077),(84,1065),(76,1045),(75,1010),(78,970),(84,935),(92,905),(102,890)]
rw=[(512,623),(260,626),(240,632),(230,645),(215,680),(198,735),(183,790),(178,810),(180,822),(190,829),(215,833),(512,834)]
rb_=[(512,1203),(125,1203),(108,1210),(98,1222),(88,1242),(75,1247),(50,1245),(50,1360),(512,1360)]
put(y(poly(rw),BACK-45,B1),-1.6,-.4,BLACK); put(y(line([(191,1085),(193,1100),(203,1115),(225,1127),(300,1130),(512,1130)],.75),B0,B1),-.6,None,None)
pn=CS.square((514*K-6,155*K-6),True).offset(3,mf.JoinType.Round).translate((0,float(Z(1000)))); put(y(pn,B0,B1),-.6,None,None)
put(y(poly(tl),B0,B1),-2.4,-.5,BLACK)
for c,q in ((SILVER,[(105,900),(118,894),(180,896),(184,901),(184,952),(180,956),(95,954),(88,948),(92,925)]),(SILVER,[(92,962),(180,964),(184,969),(184,1015),(180,1019),(88,1015),(81,1005),(84,975)]),(ORANGE,[(84,1023),(180,1025),(184,1030),(184,1074),(180,1078),(120,1075),(100,1070),(86,1058),(81,1040)])): put(y(poly(q),B0,B1),-2.4,.25,c)
put(y(poly(rb_),B0,B1),-2.2,-.2,BLACK); put(y(poly([(130,1225),(225,1224),(228,1228),(222,1258),(215,1263),(120,1263),(117,1258),(124,1230)]),B0,B1),-2.2,.2,SILVER)
pl2=CS.square((308*K-2.4,92*K-2.4),True).offset(1.2,mf.JoinType.Round).translate((0,float(Z(1258)))); put(y(pl2,B0,B1),-2.2,.9,WHITE)
AX,AZ,R=48.,25.,25.; tu0,tu1=(512-207)*K,(512-36)*K
def cyl(r,u0,u1,y=AX,z=AZ): m=M.cylinder(u1-u0,r,r).rotate((0,90,0)).translate((u0,y,z)); return m+m.mirror((1,0,0))
arch=sum((cyl(R+2.6,tu0-1.5,90,a)+along_x([(a-R-2.6,-5),(a+R+2.6,-5),(a+R+2.6,AZ),(a-R-2.6,AZ)],tu0-1.5,90) for a in (AX,A2)),M())
for q in parts: q[1]=q[1]-arch
prof=lambda rr,w,c:[(0,0),(rr-c,0),(rr-.3*c,.3*c),(rr,c),(rr,w-c),(rr-.3*c,w-.3*c),(rr-c,w),(0,w)]
wd=tu1-tu0; tyre=M.revolve(CS([np.array(prof(R,wd,4.2))]),120)
for q in (.27,.42,.57,.72): tyre-=M.cylinder(.9,R+1,R+1).translate((0,0,q*wd-.45))-M.cylinder(3,R-.9,R-.9).translate((0,0,q*wd-1.5))
rim=M.cylinder(1.4,16.5,16.5); sp=M.cylinder(3,16.5,16.5)-M.cylinder(3,14.6,14.6)+M.cylinder(3,4.2,4.2)
for i in range(5): sp+=M.cube((13,3.6,3)).translate((2.5,-1.8,0)).rotate((0,0,72*i+18))
tyre-=M.cylinder(4,16.5,16.5).translate((0,0,wd-3.)); rb=rim.translate((0,0,wd-3.)); rs=sp.translate((0,0,wd-3.)); rs=rs^M.cylinder(3-.5,16.5,16.5).translate((0,0,wd-3.)); rb=rb-rs
def wheel(m): m=m.rotate((0,90,0)).translate((tu0,0,AZ)); m=m+m.mirror((1,0,0)); return m.translate((0,AX,0))+m.translate((0,A2,0))
parts+= [[BLACK,wheel(tyre+rb)],[SILVER,wheel(rs)]]
axle=cyl(9,tu0-6,tu0+3)+cyl(9,tu0-6,tu0+3,A2); parts.append([BLACK,axle-L(0.)-wheel(tyre)])
skid=[(195,1330),(512,1326),(512,1362),(385,1365),(375,1360),(360,1360),(345,1365),(212,1363),(200,1350)]
parts.append([BLACK,along_y(poly(skid),7,60)-L(0.)-arch]); parts.append([BLACK,along_y(poly([(215,1330),(512,1326),(512,1342),(215,1342)]),BACK-40,BACK-5)-L(0.)-arch])
rail=[(265,583),(272,566),(285,555),(305,549),(318,551),(325,560),(326,572),(300,590),(270,590)]
rm=along_y(poly(rail),103,BACK-17); rm=rm-M.cube((200,60,60),True).translate((0,30,30)).rotate((50,0,0)).translate((0,BACK-17,float(Z(585)))); rm=rm-M.cube((200,60,60),True).translate((0,-30,30)).rotate((-50,0,0)).translate((0,103,float(Z(585)))); 
for q in parts: q[1]=q[1]-rm if q[0]==WHITE else q[1]
parts.append([BLACK,rm])
# ---- mirrors
def slab(pts,y0,y1,r):                           # convex cap, edges rounded to the front: hull of thin slices
    n=10; one=CS([np.stack([X([p[0] for p in pts]),Z([p[1] for p in pts])],1)],mf.FillRule.NonZero).offset(1.2*r*.5,mf.JoinType.Round).offset(-1.2*r*.5,mf.JoinType.Round)
    m=M.batch_hull([along_y(one.offset(-r*(1-math.sin(a)),mf.JoinType.Round),y0+r*(1-math.cos(a)),y1 if a>1.5 else y0+r*(1-math.cos(a))+.02) for a in np.linspace(0,math.pi/2,n+1)]); return m+m.mirror((1,0,0))
mw=[(50,785),(51,768),(59,743),(75,731),(100,728),(135,729),(148,735),(154,746),(156,790),(152,803),(140,808),(100,806),(56,800),(51,795)]
mb=[(51,794),(100,790),(150,742),(158,748),(162,775),(180,796),(180,834),(150,834),(100,827),(70,822),(56,812)]
wm=slab(mw,69,81,4.5); bm=slab(mb,71.5,83,2.)-wm-L(0.); sg=along_y(poly([(46,770),(82,775),(87,783),(84,787),(46,783)]),60,76)
parts+= [[BLACK,bm],[WHITE,wm-sg],[SILVER,wm^sg]]
print('parts',len(parts),'%.0f s'%(time.time()-t0))
names=['white','black','silver','orange']; v,fa,la=[],[],[]; n0=0
for c in range(4):
    m=M.batch_boolean([q[1] for q in parts if q[0]==c],mf.OpType.Add); m=M.compose([q for q in m.decompose() if q.volume()>.05]); u=m.to_mesh(); a=np.asarray(u.vert_properties)[:,:3].astype(np.float64); b=np.asarray(u.tri_verts).astype(np.int64); np.savez(D+f'c_{names[c]}.npz',v=a,f=b,l=np.full(len(b),c)); v.append(a); fa.append(b+n0); la.append(np.full(len(b),c)); n0+=len(a)
    bb=m.bounding_box(); print(names[c],'%.1f cm3'%(m.volume()/1000),'faces',len(b),'pieces',len(m.decompose()),'box',[round(q,1) for q in bb])
np.savez(D+'car.npz',v=np.concatenate(v),f=np.concatenate(fa),l=np.concatenate(la)); print('done %.0f s'%(time.time()-t0))
