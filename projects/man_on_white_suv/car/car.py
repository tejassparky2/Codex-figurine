"""car.py : the white SUV built in code, no Tripo (owner 2026-12-29 "Can you make car in blender or our engine rather then tripo?").
Every outline is read off the picture art/suv_car_flat1.png (px), mirrored left/right; the depth comes from a side profile.  Each colour is its own closed body with exact borders.
x = across (0 = middle), y = depth (0 = front of the bumper, + = back), z = up (0 = ground), mm.  K = mm per picture pixel (0.1345 = 18 cm with the head 60 % bigger)."""
import numpy as np, manifold3d as mf, sys, time, math
from scipy.ndimage import gaussian_filter, distance_transform_edt as edt
from skimage.measure import marching_cubes
K=0.1345; D='projects/man_on_white_suv/car/w/'; M=mf.Manifold; CS=mf.CrossSection; mf.set_circular_segments(72); t0=time.time()
BACK=308.0; H=.48; YS=BACK/252.; SC=float(sys.argv[1]) if len(sys.argv)>1 and sys.argv[1][0]!='-' else 0.8333      # true proportions of the 4-view sheet (308 mm at the 18 cm size); SC scales the finished car: 0.9229 = 170 mm with the man on it, car 285 mm long (owner 29 Dec: "atlest 170mm"); 150/180 = 153.5 mm
X=lambda x:(np.asarray(x,float)-512)*K; Z=lambda y:(1455-np.asarray(y,float))*K
# ---- outline of the body seen from the front (left half, px)
OUT=[(512,564),(400,565),(320,567),(290,571),(265,575),(250,583),(235,597),(225,612),(215,635),(200,672),(190,705),(180,735),(170,765),(165,785),(160,806),(152,832),(140,843),(120,857),(100,877),(85,900),(74,920),(60,946),(48,975),(39,1002),(34,1040),(31,1090),(30,1150),(32,1200),(36,1225),(42,1250),(50,1275),(62,1297),(75,1310),(90,1320),(110,1326),(150,1334),(190,1339),(240,1342),(265,1337),(290,1332),(512,1331)]
oy=np.array([p[1] for p in OUT[:-6]],float); ox=np.array([p[0] for p in OUT[:-6]],float)
def halfw(z):                                   # half width at height z, mm
    y=1455-z/K; return np.where(y<564,0,np.interp(y,oy,(512-ox)*K))
# ---- side profile: depth of the front in the middle, by height
# read off the side view car/ref/side.png (ChatGPT, checked against real photos of the 2018 car); SY / SZ = its pixels -> mm, length squeezed 11 % so that it fits the 270 mm plate
SY=lambda x:(np.asarray(x,float)-16)*(BACK/1747.)
SZ=lambda y:np.interp(-np.asarray(y,float),[-860,-420,-387,-352,-202,-150,-110],[0,71.6,79.5,86.5,114.6,119.8,122])
PZ=np.array([12,16.5,19,24,30,36,40,44,56,66,70,72.2,75,77.7,81,83,84.8,86.2,87,90.6,99.6,107.8,114,115.9,118,119,119.5,119.9])
PY=YS*np.array([6.,3.6,2.,.4,0.,.4,1.2,2.2,2.8,3.2,4.2,7.5,9.5,12.5,18.,26.5,38.,52.5,65.,69.8,77.2,84.5,91.5,96.,102.,113.,127.5,156.])
# ---- the back (picture art/suv_car_back1.png): how far the skin lies in front of the last millimetre, by height
QZ=np.array([12,17,24,27,29,34,42,50,52,57,76,82.6,85.9,97,108,115,118,119.2,119.6,120.]); QY=YS*np.array([20.,12.,8.,5.,2.6,.6,0.,.3,.6,2.7,2.7,5.,7.,10.5,15.,18.,20.6,25.,38.,74.])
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
def Lc(h,a,b):                                   # the same skin, only the slice a < y < b of the car: several times faster
    h=round(h,2); k=(h,a,b)
    if k not in CACHE:
        i0,i1=max(int((a-ys[0])/H),0),min(int((b-ys[0])/H)+1,len(ys)); g=np.pad(sd[:,i0:i1],1,constant_values=9.); v,fc,_,_=marching_cubes(g,h); v=(v-1)*H+np.array([xs[0],ys[i0],zs[0]]); m=M(mf.Mesh(v.astype(np.float32),fc[:,::-1].astype(np.uint32)))
        if m.volume()<0 or m.is_empty(): m=M(mf.Mesh(v.astype(np.float32),fc.astype(np.uint32)))
        CACHE[k]=m.simplify(.006)
    return CACHE[k]
def poly(pts,mirror=True,grow=0.):               # px outline of the left half -> outline in mm on both sides
    c=CS([np.stack([X([p[0] for p in pts]),Z([p[1] for p in pts])],1)],mf.FillRule.NonZero)
    if grow: c=c.offset(grow*K,mf.JoinType.Round)
    return c+c.mirror((1,0)) if mirror else c
def ell(cx,cy,rx,ry,mirror=True): t=np.linspace(0,2*math.pi,96,endpoint=False); return poly([(cx+rx*math.cos(a),cy+ry*math.sin(a)) for a in t],mirror)
def along_y(c,y0,y1): return M.extrude(c,y1-y0).rotate((90,0,0)).translate((0,y1,0))       # (x,z) outline pushed through the car from the front
def along_x(pts,u0,u1,rnd=0):                          # (y,z) outline on both flanks, mm
    c=CS([np.array(pts,float)],mf.FillRule.NonZero); c=c.offset(-rnd,mf.JoinType.Round).offset(rnd,mf.JoinType.Round) if rnd else c; m=M.extrude(c,u1-u0).rotate((90,0,90)).translate((u0,0,0)); return m+m.mirror((1,0,0))
WHITE,BLACK,SILVER,ORANGE,RED=0,1,2,3,4
parts=[[WHITE,L(0.)]]
TAG={}                                          # name -> the lists of the parts that can be glued in instead of printed in (fewer colour changes)
SPLIT='--split' in sys.argv; INLAY='--inlay' in sys.argv;      # --inlay: tail lights, silver bar and badge are printed into the back half, written to w/in/
if INLAY: D=D+'in/'
INS={}; PLAY=.195; BGAP=.14      # model mm: 0.16 mm all round (our glue rule 0.16-0.25, 30 Dec; before 0.12) and 0.1 mm behind every glued-in part at the real size
LF=lambda h:Lc(-(.1+.4*np.ceil((-h-.1)/.4-1e-6)),-40.,60.); FBOX=M.cube((200,100,200)).translate((-100,-40,-20))
def shelf(C,hc,floor,region,hang=True,st=.4):          # black 45 deg fillet under a ledge in a black recess: black on black = not seen, but the ledge prints without support
    w=[]; k=1
    while hc-st*k>floor+.05: w.append(along_y((C.translate((0,-st*k)) if hang else region-region.translate((0,-st*k)))^region,F0,F1)^LF(hc-st*k)); k+=1
    m=M.batch_boolean(w,mf.OpType.Add)-LF(floor-.3)-M.batch_boolean([q[1]^FBOX for q in parts],mf.OpType.Add); parts.append([BLACK,m])
def alongx(c,u0,u1): m=M.extrude(c,u1-u0).rotate((90,0,90)).translate((u0,0,0)); return m+m.mirror((1,0,0))
def insert(name,C,prism,hout,col,depth,step=.44,back=True):       # pocket + part from ONE outline.  Pocket ceiling and part top slope 45 deg inwards in small steps: no support inside a pocket, the part slides straight in and stops flush
    n=int(np.ceil(depth/step)); d=np.round(np.linspace(0,depth,n+1),2); L=(lambda h:Lc(h,BACK-70*YS,BACK+30)) if name!='glass_side' else globals()['L']; Cs=C.offset(-PLAY,mf.JoinType.Round); tool,me=[],[]
    for k in range(n):
        a,b=C^C.translate((0,-d[k])),Cs^Cs.translate((0,-d[k])); tool.append(prism(a)-L(-d[k+1])); me.append((prism(b)^L(hout))-L(-(d[k+1]-BGAP)))
    tool=M.batch_boolean(tool,mf.OpType.Add)
    for q in parts: q[1]=q[1]-tool
    INS[name]=[col,M.batch_boolean(me,mf.OpType.Add)]; print('pocket',name,'%.0f s'%(time.time()-t0),flush=True)
def tag(name,k0): TAG.setdefault(name,[]).extend(q for q in parts[k0:] if q[0]!=WHITE)
def put(P,hin,hout,col):                         # inside the prism P: everything above depth hin goes, a layer hin..hout of the new colour comes
    cut=P-L(hin)
    for q in parts: q[1]=q[1]-cut
    if col is not None: parts.append([col,(P^L(hout))-L(hin)])
F0,F1=-15,36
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
put(y(line(crease,.9),F0,72*YS),-.7,None,None)
k_=len(parts); put(y(poly(wind),64.3*YS,64.3*YS+41.4),-1.8,-.4,BLACK)      # +48 left a thin black tail along the roof at both corners (30 Dec)
clip_=lambda q: along_x(np.stack([SY([a for a,_ in q]),SZ([b for _,b in q])],1),-1,70)
lampclip=clip_([(-150,380),(188,380),(187,425),(170,490),(-150,490)]); orclip=clip_([(-150,440),(182,440),(172,490),(160,520),(140,548),(-150,560)])
bk=poly(frame,grow=g)+poly(grille,grow=1.5)+poly(strip,grow=g)
put(y(bk,F0,F1),-2.4,-.7,BLACK); put((y(poly(hl,grow=g),F0,F1)^lampclip.translate((0,.5,0)))+(y(poly(under,grow=1)+poly(orange,grow=3.5),F0,F1)^orclip.translate((0,.5,0))),-2.4,-.7,BLACK)
put(y(poly(grille),F0,F1),-3.8,-2.2,BLACK)
BARS=([(260,973),(512,974),(512,1009),(250,1008),(243,1002),(254,978)],[(249,1046),(512,1052),(512,1083),(263,1080),(256,1074),(246,1050)],[(272,1112),(512,1116),(512,1146),(286,1145),(280,1139),(270,1116)])
for b in BARS: put(y(poly(b),F0,F1),-3.8,-.6,SILVER)
put(y(poly(frame),F0,F1),-2.4,.35,SILVER); put(y(poly(strip),F0,F1),-2.4,.25,SILVER)
put(y(poly(hl),F0,F1)^lampclip,-2.4,.0,SILVER); put(y(poly(orange),F0,F1)^orclip,-2.4,.0,ORANGE)
for cx,cy in ((106,970),(172,980)): put(y(ell(cx,cy,28,28),F0,F1),-2.4,-.5,BLACK); put(y(ell(cx,cy,22,22),F0,F1),-2.4,.45,SILVER)
put(y(ell(512,1016,75,55,False),F0,F1),-3.8,.1,BLACK)
ring=lambda cx,cy,rx,ry,w: ell(cx,cy,rx,ry,False)-ell(cx,cy,rx-w,ry-w,False)
put(y(ring(512,1016,67,47,11)+ring(512,1016,17,39,8)+ring(512,997,43,20,8),F0,F1),-3.8,.8,SILVER)
put(y(poly(fogb),F0,F1),-3.,-1.5,BLACK); put(y(poly(fogs),F0,F1),-3.,-.3,SILVER); put(y(ell(115,1200,26,26),F0,F1),-3.,-.9,BLACK); put(y(ell(115,1200,20.5,20.5),F0,F1),-3.,.2,SILVER)
gr=poly(grille); shelf(poly(frame)+poly(strip),.3,-2.2,gr); [shelf(poly(b),-.6,-2.2,gr) for b in BARS]; shelf(ell(512,1016,75,55,False),.1,-2.2,gr); fb=poly(fogb); shelf(fb,0.,-1.5,fb,False); shelf(poly(fogs),-.3,-1.5,fb)
pl=CS.square((224*K-2.4,110*K-2.4),True).offset(1.2,mf.JoinType.Round).translate((0,float(Z(1229)))); put(y(pl,F0,F1),-3.,1.,WHITE)
# ---- flanks: window, door gap, wheel arch
A2=float(SY(1375)); R2=25.5
WZ=lambda y:79.5+(387-np.asarray(y,float))/(387-172)*(111-79.5)
side=lambda pts,u0=30,u1=70,win=False,rnd=0: along_x(np.stack([SY([p[0] for p in pts]),(WZ if win else SZ)([p[1] for p in pts])],1),u0,u1,rnd)
def sline(pts,w,u0=30,u1=70):
    c=CS.circle(w/2); q=np.stack([SY([p[0] for p in pts]),SZ([p[1] for p in pts])],1); g=CS.batch_boolean([CS.batch_hull([c.translate(q[i]),c.translate(q[i+1])]) for i in range(len(q)-1)],mf.OpType.Add); m=M.extrude(g,u1-u0).rotate((90,0,90)).translate((u0,0,0)); return m+m.mirror((1,0,0))
band=[(527,385),(545,350),(570,315),(600,285),(640,245),(680,212),(720,195),(780,184),(900,178),(1100,173),(1250,172),(1400,174),(1490,177),(1520,185),(1540,205),(1560,250),(1578,300),(1575,318),(1550,345),(1520,360),(1480,364),(1250,370),(900,378),(530,387)]
PANES=([(548,378),(600,300),(650,250),(700,214),(780,196),(888,190),(872,376)],[(946,376),(958,188),(1194,184),(1190,370)],[(1212,370),(1214,184),(1245,184),(1268,369)],[(1292,368),(1272,180),(1480,182),(1515,192),(1535,222),(1565,300),(1560,318),(1535,342),(1510,355),(1470,359)])
if SPLIT:
    c_=lambda q,r:CS([np.stack([SY([p[0] for p in q]),WZ([p[1] for p in q])],1)],mf.FillRule.NonZero).offset(-r,mf.JoinType.Round).offset(r,mf.JoinType.Round)
    insert('glass_side',c_(band,1.5),lambda c:alongx(c,22,70),-.15,BLACK,2.64); INS['glass_side'][1]=INS['glass_side'][1]-M.batch_boolean([side(g_,22,70,True,1.) for g_ in PANES],mf.OpType.Add)+(INS['glass_side'][1]^L(-.75))
else:
    k_=len(parts); put(side(band,25,70,True,1.5),-1.8,-.15,BLACK)
    for g_ in PANES: put(side(g_,25,70,True,1.),-1.8,-.75,BLACK)
put(sline([(540,392),(525,430),(514,480),(512,530),(515,580),(525,630),(535,655),(550,668),(900,669),(1140,669),(1155,660),(1165,640),(1180,595),(1200,555),(1225,522),(1260,500),(1300,487),(1308,470),(1308,440),(1305,410),(1298,392)],.75),-.6,None,None)
put(sline([(908,392),(906,500),(908,600),(915,668)],.75),-.6,None,None); put(sline([(1490,526),(1630,517),(1650,500),(1660,480)],.75),-.6,None,None)
for x0,y0 in ((795,420),(1184,410)): put(side([(x0,y0),(x0+98,y0),(x0+98,y0+24),(x0,y0+24)]),-1.,1.,WHITE)
# ---- the back
B0,B1=BACK-34*YS,BACK+15      # car/ref/back2.png: the real 2016-2021 rear, its own scale -> px of the front picture
ZR=lambda z:np.interp(z,[0,24.2,30,36.9,53.6,60,76.8,81.4,110,122],[0,30.9,36,42.8,57.9,63.5,80.4,84,110,122])
b2=lambda pts:[(512+(a-510)*.974,1455-float(ZR((1464-b)*.974*K))/K) for a,b in pts]
rearg=poly(b2([(510,622),(430,622),(415,617),(330,617),(262,620),(235,628),(213,632),(205,660),(185,730),(165,800),(157,835),(158,843),(510,843)]))
if SPLIT: insert('glass_rear',rearg,lambda c:y(c,BACK-45*YS,B1),-.4,BLACK,2.2)
else: put(y(rearg,BACK-45*YS,B1),-1.6,-.4,BLACK)
put(y(line(b2([(160,846),(153,880),(152,1018),(149,1040),(150,1080),(157,1130),(165,1165),(175,1178),(185,1181),(300,1182),(510,1182)]),.8),B0,B1),-.6,None,None)
put(y(poly(b2([(325,1000),(335,1080),(345,1112),(362,1126),(510,1126),(510,1000)])),B0,B1),-.8,None,None)
red=[(90,878),(150,879),(258,886),(275,892),(285,903),(305,963),(290,966),(265,972),(250,977),(62,975),(60,965),(68,920),(76,890),(82,881)]; bar=[(60,978),(258,980),(275,973),(510,972),(510,1002),(285,1002),(262,1004),(240,1014),(225,1018),(70,1017),(60,1010)]
L0=float(SY(1664))
lens=[(70,984),(246,986),(228,1003),(74,1003)]; refl=poly(b2([(81,1219),(165,1221),(170,1228),(168,1248),(163,1253),(92,1250),(86,1243)]))
if SPLIT and not INLAY:                          # the white strip under the red lamp belongs to the body, the bar runs below it
    lens2=poly(b2([(40,970),(246,970),(246,986),(228,1003),(74,1003),(40,1003)])); cb=poly(b2(bar))-lens2; cb=CS.compose([q for q in cb.decompose() if q.area()>3])
    insert('lamps',poly(b2(red)),lambda c:y(c,L0,B1),.3,RED,2.2); INS['lamps'][1]=INS['lamps'][1]-M.cube((200,L0+.16+50,200)).translate((-100,-50,0)); insert('bar',cb,lambda c:y(c,L0,B1),.3,SILVER,1.32); put(y(refl,B0,B1),-2.,.2,RED)      # reflectors + brake light printed in, not glued (owner 2026-12-29: only parts that save real time)
else:
    put(y(poly(b2(red),grow=4)+poly(b2(bar),grow=4),L0-.6,B1),-.8,None,None); put(y(poly(b2(red)),L0,B1),-2.6,.3,RED); put(y(poly(b2(bar)),L0,B1),-2.6,.3,SILVER); put(y(poly(b2(lens)),L0,B1),-2.6,.3,WHITE)
    put(y(refl,B0,B1),-2.,.2,RED)
apo=poly(b2([(150,1322),(160,1302),(172,1285),(185,1279),(510,1279),(510,1360),(150,1360)]))
if SPLIT: insert('apron',apo,lambda c:y(c,B0,B1),-.2,BLACK,2.2); apron=INS.pop('apron')[1]
else: put(y(apo,B0,B1),-2.2,-.2,BLACK); apron=parts.pop()[1]      # black rear bumper = own part (58 colour changes fewer on the A1)
pl2=CS.square((262*.974*K-2.4,80*.974*K-2.4),True).offset(1.2,mf.JoinType.Round).translate((0,57.9)); put(y(pl2,B0,B1),-2.2,.3,WHITE)
em=lambda q: q.scale((.62,.62)).translate((0,74.8-.62*float(Z(1016))))
EMB=em(ring(512,1016,67,47,11)+ring(512,1016,17,39,8)+ring(512,997,43,20,8))
if INLAY: ov=em(ell(512,1016,67,47,False)); put(y(ov,B0,B1),-1.2,.15,SILVER); put(y(EMB.offset(-.08,mf.JoinType.Round),B0,B1),.15,.75,SILVER)
elif SPLIT:                                      # one solid silver oval with the sign raised on it (single rings would be 0.5 mm thin)
    ov=em(ell(512,1016,67,47,False)); insert('emblem',ov,lambda c:y(c,B0,B1),.15,SILVER,1.32); INS['emblem'][1]=INS['emblem'][1]+((y(EMB.offset(-.08,mf.JoinType.Round),B0,B1)^L(.75))-L(-.3))
else: put(y(EMB,B0,B1),-1.2,.7,SILVER)
fd=CS.square((12.4*YS-3,11.6-3),True).offset(1.5,mf.JoinType.Round); put(M.extrude(fd-fd.offset(-.75,mf.JoinType.Round),45).rotate((90,0,90)).translate((-75,215.*YS,68.)),-.6,None,None)      # fuel door, right side only
AX,AZ,R=float(SY(323)),25.5,25.5; tu0,tu1=(512-207)*K,(512-36)*K
def cyl(r,u0,u1,y=AX,z=AZ): m=M.cylinder(u1-u0,r,r).rotate((0,90,0)).translate((u0,y,z)); return m+m.mirror((1,0,0))
ar1=[(140,900),(142,725),(150,680),(165,620),(190,570),(225,530),(270,513),(350,507),(410,512),(445,530),(470,570),(487,625),(500,690),(502,900)]; ar2=[(1190,900),(1192,692),(1205,630),(1230,570),(1265,530),(1300,512),(1390,504),(1450,510),(1490,530),(1520,575),(1545,640),(1558,712),(1560,900)]
arch=side(ar1,tu0-1.5,90,rnd=11)+side(ar2,tu0-1.5,90,rnd=11); liner=side(ar1,tu0-4,tu0-1.5,rnd=11)+side(ar2,tu0-4,tu0-1.5,rnd=11)
y0_,y1_=float(SY(495)),float(SY(1197)); belly=M.cube((200,y1_-y0_,60)).translate((-100,y0_,27-60))-M.cube((94,400,60)).translate((-47,-20,23.5)); belly+=M.cube((200,y1_-y0_,60)).translate((-100,y0_,23.5-60))      # the body ends higher between the wheels, black step and floor below
belly+=M.cube((200,60,60)).translate((-100,float(SY(1548)),23.5-60))
for q in parts:
    q[1]=q[1]-arch
    q[1]=q[1]-liner-liner.translate((.2,0,0))-liner.translate((-.2,0,0))
    if q[0]==WHITE: q[1]=q[1]-belly
def shell(ar):                                   # black inside of the wheel arch, 1.1 mm: one part with the wheel, slides into the arch
    c=CS([np.stack([SY([p[0] for p in ar]),SZ([p[1] for p in ar])],1)],mf.FillRule.NonZero).offset(-11,mf.JoinType.Round).offset(11,mf.JoinType.Round)
    m=M.extrude(c.offset(-.18,mf.JoinType.Round)-c.offset(-1.5,mf.JoinType.Round),26).rotate((90,0,90)).translate((tu0-1.5,0,0))+M.extrude(c.offset(-.18,mf.JoinType.Round),2.5).rotate((90,0,90)).translate((tu0-4,0,0)); return m+m.mirror((1,0,0))
play=lambda m,g,ax: M.batch_boolean([m]+[m.translate(tuple(s*g if i==k else 0 for i in range(3))) for k in ax for s in (1,-1)],mf.OpType.Intersect)
apron=(apron-arch-liner) if SPLIT else play(apron-arch-liner,.15,(0,2))
lin=((shell(ar1)+shell(ar2))^L(-1.2))-belly-M.cube((300,400,200)).translate((-150,-50,-200+12))
step=M.hull(M.cube((13,y1_-y0_-3,5)).translate((49.5,y0_+1.5,20.5))+M.cube((14.2,y1_-y0_-6,3)).translate((48,y0_+3,21.5))); step=step+step.mirror((1,0,0)); floor=(step+M.cube((101,y1_-y0_-3,9.6)).translate((-50.5,y0_+1.5,17.3)))-M.cube((94.3,400,60)).translate((-47.15,-20,23.4))
rib=lambda g:M.batch_boolean([M.cube((60+2*g,3+2*g,1.7+g+.6)).translate((-30-g,float(SY(908))+s*30-1.5-g,22.8)) for s in (-1,1)],mf.OpType.Add)      # 1.7 mm into the front and the rear half: the floor holds the joint closed
floor=floor+rib(0)
for q in parts:
    if q[0]==WHITE: q[1]=q[1]-rib(.16)
prof=lambda rr,w,c:[(0,0),(rr-c,0),(rr-.3*c,.3*c),(rr,c),(rr,w-c),(rr-.3*c,w-.3*c),(rr-c,w),(0,w)]
RR=14.8; wd=tu1-tu0; tyre=M.revolve(CS([np.array(prof(R,wd,4.2))]),120)
for q in (.27,.42,.57,.72): tyre-=M.cylinder(.9,R+1,R+1).translate((0,0,q*wd-.45))-M.cylinder(3,R-.9,R-.9).translate((0,0,q*wd-1.5))
rim=M.cylinder(1.4,RR,RR); sp=M.cylinder(3,RR,RR)-M.cylinder(3,RR-1.7,RR-1.7)+M.cylinder(3,4.4,4.4)-M.cylinder(3,1.5,1.5)
for i in range(5): sp+=M.hull(M.cube((2,4.,3)).translate((3,-2.,0))+M.cube((1.5,5.6,3)).translate((RR-2.5,-2.8,0))).rotate((0,0,72*i+18))
tyre-=M.cylinder(4,RR,RR).translate((0,0,wd-3.)); rb=rim.translate((0,0,wd-3.)); rs=sp.translate((0,0,wd-3.)); rs=rs^M.cylinder(3-.5,RR,RR).translate((0,0,wd-3.)); rb=rb-rs
def wheel(m): m=m.rotate((0,90,0)).translate((tu0,0,AZ)); m=m+m.mirror((1,0,0)); return m.translate((0,AX,0))+m.translate((0,A2,0))
wheels=[[BLACK,wheel(tyre+rb)+lin+cyl(R-1.2,tu0-4,tu0+.5)+cyl(R-1.2,tu0-4,tu0+.5,A2)],[SILVER,wheel(rs)]]
skid=[(195,1330),(512,1326),(512,1362),(385,1365),(375,1360),(360,1360),(345,1365),(212,1363),(200,1350)]
parts.append([BLACK,along_y(poly(skid),7*YS,60*YS)-L(0.)-arch-liner-liner.translate((-.5,0,0))-liner.translate((.5,0,0))-cyl(R+.4,tu0-5,90)]); rail=[(268,584),(275,566),(287,556),(303,551),(316,552),(323,560),(323,572),(312,580),(300,586),(272,586)]
rp=[(836,165),(836,156),(870,135),(910,121),(1000,115),(1250,111),(1460,114),(1505,118),(1540,131),(1565,150),(1572,165)]; hole=[(945,151),(960,137),(985,133),(1229,131),(1229,151)],[(1292,151),(1286,131),(1455,134),(1470,142),(1482,151)]
RZ=lambda y:119.0+(152-np.asarray(y,float))/(152-111)*4.6
sidr=lambda pts: along_x(np.stack([SY([p[0] for p in pts]),RZ([p[1] for p in pts])],1),22,36)
horn=[(262,600),(262,580),(268,564),(280,552),(298,547),(314,549),(324,557),(327,568),(318,571),(309,577),(303,588),(303,600)]
rm=(sidr(rp)-sidr(hole[0])-sidr(hole[1]))^along_y(poly(horn),90,300)
for q in parts:
    if q[0]==WHITE: q[1]=q[1]-M.batch_boolean([rm.translate(d) for d in ((0,0,0),(.18,0,0),(-.18,0,0),(0,.18,0),(0,-.18,0),(0,0,-.1))],mf.OpType.Add)      # rails: own black parts, they lie in a groove of the roof and bridge the joint
sp_=[(a*YS,b) for a,b in ((226.,119.4),(233.,119.),(238.8,116.8),(238.8,115.6),(233.6,112.4),(224.,115.))]; spm=along_x(sp_,-1,33)-L(0.); hb=along_y(CS.square((22,1.9),True).offset(.4,mf.JoinType.Round).translate((0,115.9)),237.2*YS,BACK+5); parts.append([WHITE,spm-hb]); parts.append([RED,spm^hb])
# ---- mirrors
def slab(pts,y0,y1,r):                           # convex cap, edges rounded to the front: hull of thin slices
    n=10; one=CS([np.stack([X([p[0] for p in pts]),Z([p[1] for p in pts])],1)],mf.FillRule.NonZero).offset(1.2*r*.5,mf.JoinType.Round).offset(-1.2*r*.5,mf.JoinType.Round)
    m=M.batch_hull([along_y(one.offset(-r*(1-math.sin(a)),mf.JoinType.Round),y0+r*(1-math.cos(a)),y1 if a>1.5 else y0+r*(1-math.cos(a))+.02) for a in np.linspace(0,math.pi/2,n+1)]); return m+m.mirror((1,0,0))
mw=[(50,785),(51,768),(59,743),(75,731),(100,728),(135,729),(148,735),(154,746),(156,790),(152,803),(140,808),(100,806),(56,800),(51,795)]
mb=[(51,794),(100,790),(150,742),(158,748),(162,775),(180,796),(180,834),(150,834),(100,827),(70,822),(56,812)]
MV=(0,25.5,-2.); wm=slab(mw,69,82.5,4.5).translate(MV); bm=slab(mb,71.5,81.5,2.).translate(MV)-wm-L(0.); sg=along_y(poly([(46,770),(82,775),(87,783),(84,787),(46,783)]),60,76).translate(MV)
if SPLIT:                                        # mirrors = own small parts: the side glass has to slide in from the side; their foot goes 1.1 mm deep into the glass
    foot=slab(mb,71.5,81.5,2.).translate(MV)-wm; bm=(foot-L(-1.3)); hole=(foot^L(.2))-L(-1.45); hole=M.batch_boolean([hole.translate(d) for d in ((0,PLAY,0),(0,-PLAY,0),(0,0,PLAY),(0,0,-PLAY),(PLAY,0,0),(-PLAY,0,0))],mf.OpType.Add)
    for q in parts: q[1]=q[1]-hole
    INS['glass_side'][1]=INS['glass_side'][1]-hole; MIR=[[BLACK,bm],[WHITE,wm-sg],[SILVER,wm^sg]]
else: parts+= [[BLACK,bm],[WHITE,wm-sg],[SILVER,wm^sg]]
# print pieces: body without wheels, cut in two at the line behind the front door (front half / rear half); wheels apart
CUT=float(SY(908))
ALL=list(parts)
def save(n,m,c): u=m.to_mesh(); b=np.asarray(u.tri_verts).astype(np.int64); np.savez(D+n+'.npz',v=SC*np.asarray(u.vert_properties)[:,:3].astype(np.float64),f=b,l=np.full(len(b),c))
if SPLIT:
    for n,(c,m) in INS.items(): m=M.compose([q for q in m.decompose() if q.volume()>.4]); INS[n][1]=m; save('i_'+n,m,c); print('insert',n,'pieces',len(m.decompose()),'%.2f cm3'%(SC**3*m.volume()/1000),flush=True)
    for c,m in MIR: save(f'm_{c}',m,c)
    ALL=ALL+[[c,m] for c,m in INS.values()]+MIR
def tongue(g,d): m=M.extrude(CS([np.array([(-1.-g,57-g),(0,58-g),(d,58+d-g),(d,96-d+g),(0,96+g),(-1.-g,97+g)],float)],mf.FillRule.NonZero),56+2*g).rotate((90,0,90)); return m.translate((-28-g,CUT,0))
box=lambda a,b: M.cube((300,b-a,300)).translate((-150,a,-50))
for nm,bx in (('front',box(-60,CUT)),('rear',box(CUT,400))):
    for c in range(5):
        m=M.batch_boolean([q[1] for q in parts if q[0]==c],mf.OpType.Add)^bx
        if c==WHITE: m=m+(tongue(0,9)^box(CUT-.5,400)) if nm=='front' else m-tongue(.18,9.6)
        if m.volume()>.2: u=m.to_mesh(); b=np.asarray(u.tri_verts).astype(np.int64); np.savez(D+f'h_{nm}_{c}.npz',v=SC*np.asarray(u.vert_properties)[:,:3].astype(np.float64),f=b,l=np.full(len(b),c))
W_=[M.batch_boolean([q[1] for q in wheels if q[0]==c],mf.OpType.Add) for c in (BLACK,SILVER)]
for c,m in zip((1,2),W_): u=m.to_mesh(); b=np.asarray(u.tri_verts).astype(np.int64); np.savez(D+f'w_{c}.npz',v=SC*np.asarray(u.vert_properties)[:,:3].astype(np.float64),f=b,l=np.full(len(b),c))
for n_,m in (('floor',floor),('rail',rm),('apron',apron)): u=m.to_mesh(); b=np.asarray(u.tri_verts).astype(np.int64); np.savez(D+f'u_{n_}.npz',v=SC*np.asarray(u.vert_properties)[:,:3].astype(np.float64),f=b,l=np.ones(len(b),int))
W0=wheels[0][1]+wheels[1][1]
for a_ in ('front','rear'):
    q=M.batch_boolean([q[1] for q in parts],mf.OpType.Add); print('overlap wheels-body %.2f floor-body %.2f rail-body %.2f wheels-floor %.2f mm3'%((W0^q).volume(),(floor^q).volume(),(rm^q).volume(),(W0^floor).volume())); break
print('apron pieces',len(apron.decompose()),'%.2f cm3'%(apron.volume()/1000),'overlap apron-body %.2f'%((apron^q).volume()))
parts=ALL+wheels+[[BLACK,floor],[BLACK,rm],[BLACK,apron]]
print('parts',len(parts),'%.0f s'%(time.time()-t0))
names=['white','black','silver','orange','red']; v,fa,la=[],[],[]; n0=0
for c in range(5):
    m=M.batch_boolean([q[1] for q in parts if q[0]==c],mf.OpType.Add); m=M.compose([q for q in m.decompose() if q.volume()>.05]); u=m.to_mesh(); a=SC*np.asarray(u.vert_properties)[:,:3].astype(np.float64); b=np.asarray(u.tri_verts).astype(np.int64); np.savez(D+f'c_{names[c]}.npz',v=a,f=b,l=np.full(len(b),c)); v.append(a); fa.append(b+n0); la.append(np.full(len(b),c)); n0+=len(a)
    bb=m.bounding_box(); print(names[c],'%.1f cm3'%(m.volume()/1000),'faces',len(b),'pieces',len(m.decompose()),'box',[round(q,1) for q in bb])
np.savez(D+'car.npz',v=np.concatenate(v),f=np.concatenate(fa),l=np.concatenate(la)); print('done %.0f s'%(time.time()-t0))
