"""owner r1: "uncolored hair edges and colors leaks".  k1_hair_brows.py IN OUT
 1 girl: hair fold traced on the clay (gg.jpg), everything on the hair side (inner wall, thin lip) -> black
 2 all 8 brows: own camera per brow (turned to the outer side), shape = texture brow + sculpted pad out to the tail, conforming cut
 3 mom / girl / boy lashes: the sculpted comb (raised clay + dark texture) -> black"""
import sys, numpy as np, cv2; from common import *
from scipy import ndimage as ndi
from qa_az import render as RD; from pipeline.conforming_cut import split
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); rgb=z["frgb"]; prot=z["protect"].copy(); brow=np.zeros(len(F),np.int8); Sf=np.load(W+"f2_shapes.npz")
area=lambda i: (np.linalg.norm(np.cross(V[F[i,1]]-V[F[i,0]],V[F[i,2]]-V[F[i,0]]),axis=1)/2).sum().round(1)
sd=lambda m,p: (ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/p
def cam(c,yaw,hw,ppm,el=0):
    E=RD.EmbreeIds(V,F); ids,fr=RD.ortho(E,None,RD.view_dir(yaw,el),c,hw,hw,ppm); ok=ids>=0; i0=np.clip(ids,0,None)
    p0=V[F[i0,0]]; n=np.cross(V[F[i0,1]]-p0,V[F[i0,2]]-p0); n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-12); N_=ids.shape[0]
    u=(np.arange(N_)+.5)/ppm-hw; uu,vv=np.meshgrid(u,-u); o=c+uu[...,None]*fr["s"]+vv[...,None]*fr["u"]; den=(n@fr["d"]); t=((p0-o)*n).sum(-1)/np.where(np.abs(den)<1e-6,1e-6,den); d=np.where(ok,np.clip(t,-60,60),60)      # depth along the view, exact per pixel
    return ids,i0,fr,ok,cv2.medianBlur(d.astype(np.float32),5)
def cutpaint(s,fr,c,ppm,d,dep,box,rule):
    global V,F,L,rgb,prot,brow
    dn=ndi.minimum_filter(d,7)
    def fld(P):
        xy=RD.project(fr,P); v=ndi.map_coordinates(s,[xy[:,1],xy[:,0]],order=1,cval=np.nan); q=(P-c)@fr["d"]; v[q>ndi.map_coordinates(dn,[xy[:,1],xy[:,0]],order=0,cval=-99)+dep]=np.nan; return v
    sv=np.full(len(V),np.nan); m=np.abs(V-c).max(1)<box; sv[m]=fld(V[m]); sv[np.abs(sv)>.5]=np.nan
    V,F,(L,rgb,prot,brow),*_=split(V,F,sv,[L,rgb,prot,brow]); C=V[F].mean(1); i=np.flatnonzero(np.abs(C-c).max(1)<box); rule(i,np.nan_to_num(fld(C[i]),nan=-9.))
k=lambda r,p: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(r*p)+1,)*2)
dbg=[]
# ---- 1 girl hairline
c=np.array(HD["girl"],float); ppm=40; hw=14.; ids,i0,fr,ok,d=cam(c,0,hw,ppm)
left=[(-3.1,10.6),(-4.5,9.5),(-5.6,8.4),(-7,6.9),(-8.3,5.75),(-9.0,5.1),(-9.3,4.3),(-9.4,3.3),(-9.35,2.3),(-9.2,1.2),(-9.0,.4),(-8.7,-.4),(-8.4,-1.4),(-8.0,-2.6),(-7.5,-3.7),(-7.25,-4.6),(-7.2,-5.6),(-7.05,-6.6),(-6.9,-7.0)]
right=[(-3.1,10.4),(-2.9,10.0),(-2.2,9.35),(-1,8.65),(0,8.15),(1,7.75),(2,7.35),(3,6.85),(3.4,6.65),(4,6.3),(4.5,5.8),(5.3,5.05),(6,4.45),(6.6,3.95),(7,3.55),(7.5,2.7),(8,1.7),(8.5,.8),(9,0)]
px=lambda P: np.c_[(np.array(P)[:,0]+hw)*ppm,(hw-np.array(P)[:,1])*ppm].round().astype(np.int32)
m=np.zeros(ids.shape,"u1"); cv2.fillPoly(m,[px(left[::-1]+right[1:]+[(13.5,0),(13.5,13.8),(-13.8,13.8),(-13.8,-7)])],1); s=ndi.gaussian_filter(np.clip(sd(m>0,ppm),-3,3),.06*ppm)
dl=np.ones(ids.shape,"u1")*255; cv2.polylines(dl,[px(left[::-1]+right[1:])],False,0,1); near=cv2.distanceTransform(dl,cv2.DIST_L2,5)/ppm
zz=hw-(np.arange(ids.shape[0])+.5)/ppm; xx=(np.arange(ids.shape[1])+.5)/ppm-hw; XX,ZZ=np.meshgrid(xx,zz); s=np.where((near<2.3)&np.where(XX>0,ZZ>.15,ZZ>-6.9),s,np.nan)
def rule(i,t):
    n=np.cross(V[F[i,1]]-V[F[i,0]],V[F[i,2]]-V[F[i,0]]); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12); C=V[F[i]].mean(1)-c; cheek=(C[:,0]<-2)&(t<.5)&(C[:,2]<3.5)&(n[:,0]<-.15)
    a=i[(t>0)&(L[i]==0)&~cheek]; b=i[(t<=0)&(t>-.7)&(L[i]==1)&~prot[i]]; print("girl hair bare -> hair",area(a),"spill -> skin",area(b)); L[a]=1; L[b]=0; prot[i[(np.abs(t)<.3)&~cheek]]=True
cutpaint(s,fr,c,ppm,d,3.0,16,rule)
# ---- 2 brows : (head, side, camera yaw, centre x,z in head coords, half box w/h, top-hat radius)
BR=[("boy",-1,20,(-3.6,4.5),(5.2,2.1),1.2),("boy",1,-25,(7.6,2.2),(4.6,2.9),1.2),("dad",-1,20,(-6.9,7.2),(6.2,3.0),1.9),("dad",1,-25,(7.8,6.2),(6.2,3.8),1.9),
    ("mom",-1,25,(-6.6,7.2),(4.6,2.9),1.5),("mom",1,-5,(6.2,6.4),(5.6,3.2),1.5),("girl",-1,35,(-7.6,2.2),(2.9,2.6),1.1),("girl",1,-20,(1.3,5.3),(4.2,1.5),1.0)]
# brow outlines traced on the clay, pixels of work/k1_brows.jpg (30 px/mm, tile 450 px)
TRB=[[(110,248),(122,228),(145,208),(175,195),(215,189),(255,190),(300,193),(330,198),(345,210),(348,232),(345,255),(338,262),(310,256),(270,248),(220,242),(170,240),(135,244)],
[(1045,195),(1055,183),(1080,180),(1120,184),(1165,197),(1205,218),(1240,250),(1262,285),(1270,308),(1262,312),(1245,300),(1215,278),(1180,260),(1140,243),(1090,228),(1055,222),(1043,214)],
[(20,757),(28,735),(50,705),(85,665),(130,638),(180,627),(250,623),(320,625),(355,632),(374,650),(376,685),(368,710),(355,716),(320,712),(270,706),(210,706),(150,716),(90,732),(45,748)],
[(997,660),(1002,635),(1018,621),(1050,620),(1110,628),(1170,642),(1230,668),(1280,705),(1315,750),(1340,795),(1345,802),(1330,798),(1290,775),(1240,753),(1180,726),(1120,706),(1060,700),(1015,697),(1000,685)],
[(67,1175),(75,1158),(100,1130),(130,1100),(165,1082),(210,1070),(260,1066),(310,1070),(340,1085),(350,1108),(348,1128),(338,1137),(290,1134),(230,1131),(180,1133),(140,1142),(105,1156),(78,1178)],
[(987,1085),(998,1064),(1020,1058),(1070,1062),(1120,1073),(1170,1094),(1205,1120),(1225,1150),(1248,1190),(1240,1190),(1210,1170),(1170,1152),(1120,1138),(1060,1132),(1010,1127),(993,1115)],
[(133,1640),(137,1612),(150,1585),(175,1562),(210,1542),(250,1530),(275,1528),(287,1538),(292,1555),(285,1562),(255,1572),(215,1588),(180,1605),(155,1618),(142,1642)],
[(1035,1590),(1038,1568),(1055,1556),(1090,1551),(1140,1554),(1180,1565),(1215,1582),(1236,1595),(1228,1600),(1195,1595),(1150,1592),(1100,1593),(1065,1600),(1045,1605)]]
ppm=60
for jb,(nm,sd_,yaw,(x,q),(bw,bh),kr) in enumerate(BR):
    h=np.array(HD[nm],float); C=V[F].mean(1); i=np.flatnonzero((np.hypot(C[:,0]-h[0]-x,C[:,2]-h[2]-q)<.6)&(C[:,1]<h[1]+9)); c=C[i].mean(0); hw=7.5
    ids,i0,fr,ok,d=cam(c,yaw,hw,ppm); P=C[i0]; hx=P[...,0]-h[0]; hz=P[...,2]-h[2]
    bx=ok&(np.abs(hx-x)<bw)&(np.abs(hz-q)<bh)&~prot[i0]|(ok&(np.abs(hx-x)<bw)&(np.abs(hz-q)<bh)&(L[i0]==1))
    lab=cv2.cvtColor((rgb[i0].astype(np.float32)/255),cv2.COLOR_RGB2LAB); lab=np.stack([cv2.medianBlur(lab[...,j],5) for j in range(3)],-1)
    eo=ndi.map_coordinates(Sf[nm+"_O"],[(13-hz)*50-.5,(hx+13)*50-.5],order=1,cval=-9)>-1.15
    hair=np.zeros_like(ok)
    if nm=="mom" and sd_>0: hair=hx>np.interp(-hz,[-10,-6.5,-4.9,-3.6],[7.2,9.05,9.95,10.65])
    rim=L[i0]==6; rim=cv2.dilate(rim.astype("u1"),k(.1,ppm))>0
    tex=bx&~eo&~hair&~rim&(lab[...,0]<(40 if nm!="girl" else 44)); tex=cv2.morphologyEx(cv2.morphologyEx(tex.astype("u1"),cv2.MORPH_CLOSE,k(.15,ppm)),cv2.MORPH_OPEN,k(.2,ppm))>0
    lb,n_=ndi.label(tex); 
    if not n_: print(nm,sd_,"NO TEXTURE BROW"); continue
    tex=lb==1+np.argmax(np.bincount(lb[lb>0])[1:]); H_=-d; H_=np.where(H_<np.median(H_[tex])-6,np.median(H_[tex])-6,H_).astype(np.float32)
    rel=ndi.gaussian_filter(H_-cv2.morphologyEx(H_,cv2.MORPH_OPEN,k(kr,ppm)),1.5); pad=(rel>.1)&bx&~eo&~hair&~rim&((cv2.dilate(tex.astype("u1"),k(.45,ppm))>0)|((cv2.dilate(tex.astype("u1"),k(1.6,ppm))>0)&(((hx-x)*sd_>bw*.45))))
    pm=np.zeros(ids.shape,"u1"); cv2.fillPoly(pm,[((np.array(TRB[jb])-[900*(jb%2),450*(jb//2)])*2).astype(np.int32)],1); m=pm>0
    s=ndi.gaussian_filter(np.clip(sd(m,ppm)+.07,-1.5,1.5),.06*ppm)
    g=np.clip(150+rel*350,0,255).astype("u1"); n3=np.gradient(ndi.gaussian_filter(H_,1.5)); g=np.repeat(np.clip(150-n3[1]*900+n3[0]*700,30,255).astype("u1")[...,None],3,-1); t_=rgb[i0].astype("u1").copy()
    for im in (g,t_):
        for q_,co in ((s>0,(255,0,0)),(tex,(0,90,255))): im[q_^ndi.binary_erosion(q_)]=co
    dbg.append(np.hstack([g,t_]))
    mm=cv2.dilate((s>0).astype("u1"),k(1.0,ppm))>0; s=np.where(mm,s,np.nan)
    def rule(i,t):
        a=i[(t>0)&np.isin(L[i],[0,9,3,2])]; b=i[(t<=0)&(t>-.95)&np.isin(L[i],[1,9,3])&(C2(i)|True)]; b=b[~hairside(b,nm,sd_)]; print(nm,sd_,"brow mm2",area(i[t>0]),"added",area(a),"removed",area(b)); L[a]=1; L[b]=0; prot[i[t>-1.2]]=False; prot[i[hairside(i,nm,sd_)]]=True; brow[i[t>0]]=1+jb
    C2=lambda i: np.ones(len(i),bool)
    def hairside(b,nm,sd_):
        cb=V[F[b]].mean(1)-h
        if nm=="mom" and sd_>0: return cb[:,0]>np.interp(-cb[:,2],[-10,-6.5,-4.9,-3.6],[7.2,9.05,9.95,10.65])-.05
        e=ndi.map_coordinates(Sf[nm+"_O"],[(13-cb[:,2])*50-.5,(cb[:,0]+13)*50-.5],order=1,cval=-9)>-.95
        return e
    cutpaint(s,fr,c,ppm,d,1.3,9,rule)
w=max(q.shape[1] for q in dbg); cv2.imwrite(W+"k1_brows.jpg",np.vstack([np.hstack(dbg[2*j:2*j+2]) for j in range(len(dbg)//2)])[::2,::2,::-1])
# ---- 3 lash combs, front camera
ppm=60
for nm,j,(ex,ez) in (("mom",-1,(-5.9,1.2)),("mom",1,(5.9,.5)),("girl",-1,(-5.4,-1.8)),("girl",1,(2.4,.9)),("boy",-1,(-3.8,-.9)),("boy",1,(6.5,-3.2))):
    h=np.array(HD[nm],float); C=V[F].mean(1); i=np.flatnonzero((np.hypot(C[:,0]-h[0]-ex,C[:,2]-h[2]-ez)<.6)&(C[:,1]<h[1]+9)); c=C[i].mean(0); hw=5.5; ids,i0,fr,ok,d=cam(c,-j*15,hw,ppm,5); P=C[i0]-h
    lab=cv2.cvtColor((rgb[i0].astype(np.float32)/255),cv2.COLOR_RGB2LAB); O=ndi.map_coordinates(Sf[nm+"_O"],[(13-P[...,2])*50-.5,(P[...,0]+13)*50-.5],order=1,cval=-9)
    H_=(-d).astype(np.float32); rel=ndi.gaussian_filter(H_-cv2.morphologyEx(H_,cv2.MORPH_OPEN,k(.5,ppm)),1); out=(P[...,0]-ex)*j>0
    wd=np.clip((P[...,0]-ex)*j/2.2,0,1); ring=ok&(O<=.0)&(O>-.35-1.15*wd)&(P[...,2]-ez>-.6)&out&np.isin(L[i0],[0,1]); cb=ring&((rel>.07)|(L[i0]==1))&((lab[...,0]<52)|(L[i0]==1)|(O>-.9)); cb=cv2.morphologyEx(cb.astype("u1"),cv2.MORPH_CLOSE,k(.12,ppm)); cb=cv2.morphologyEx(cb,cv2.MORPH_OPEN,k(.08,ppm))>0
    seed=cb&(L[i0]==1); cb=ndi.binary_propagation(seed,mask=cb); s=ndi.gaussian_filter(np.clip(sd(cb,ppm),-1,1),.05*ppm); s=np.where((O>-1.7)&(O<.0),s,np.nan)
    def rule(i,t): a=i[(t>0)&(L[i]==0)]; print(nm,j,"lash comb added",area(a)); L[a]=1; prot[a]=True
    cutpaint(s,fr,c,ppm,d,1.0,6,rule)
np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L,frgb=rgb,protect=prot,brow=brow,parent=np.arange(len(F)))
