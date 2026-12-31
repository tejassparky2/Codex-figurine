"""clubs.py : the five golf clubs of the bag built from the customer's photo, 1:1 (owner 31 Dec: "Not looking right in length or with looks jagged match to photo 1:1"): outline, face, grooves and shaft traced pixel by pixel,
0.2313 mm a pixel.  Smooth solids (distance field), so no jagged cuts.  Only the grooves are wider than in the photo (0.65 instead of 0.3 mm: thinner lines do not print).  -> parts/b/clubs.npz (bag frame with the foot: z 0 = green)"""
import numpy as np,manifold3d as mf; from matplotlib.path import Path; from scipy.interpolate import splprep,splev; from scipy.spatial import cKDTree; from skimage import measure; J='projects/golf_manager_200/parts/'; M=mf.Manifold; K=.2313; X=lambda q:.5+(np.asarray(q,float)-976)*K; Z=lambda q:(819-np.asarray(q,float))*K
H,R=2.15,1.3; RS=1.80      # half thickness and rounding of a head, radius of a shaft
C=[ # outline, grooves, shaft (px at the head, py at the head, px at the rim), y at the head, (x,y) at the rim, py of the ring
 ([(877.5,348.7),(878.5,342.4),(881.3,336.5),(885.8,331.9),(892.2,329.5),(898.5,329.5),(904.9,331.6),(913.1,335.5),(921.3,340.5),(928.5,346.5),(933.1,351.9),(935.3,358),(935.6,366),None,(920.3,376.3),(916.7,371.9),(910.4,369.6),(899.5,366.9),(890.4,364.2),(883.1,360.1),(879,355.1)],[((893.5,338.4),(922.5,351.8)),((887.5,343.7),(926,357.9)),((886.8,349.),(924,362.6)),((888.5,354.2),(913.5,362.6))],(928.7,372),4.7,(928.6,4.7),393),
 ([(873.2,405.6),(873.9,399.3),(876.6,393.4),(881.6,389.3),(888,387.5),(894.4,388.5),(903.5,392.7),(911.6,397),(918.9,402),(923.5,406.5),(926.6,411.1),(928,418),None,(912.4,427.2),(907.1,424.3),(898,421.1),(886.2,417.6),(878,415.2),(874.8,411.1)],[((885,394.8),(914.5,409)),((880.6,399.8),(919,414.3)),((879.6,404.9),(916.5,418.6)),((881,409.9),(905.5,418.6))],(921,425),.25,(919.5,.25),None),
 ([(858,435.6),(858.7,429.3),(861.5,422.9),(866,418.4),(872.4,416.1),(878.7,416.5),(887.8,420.2),(898.7,424.7),(906.9,429.3),(913.3,434.7),(916.5,440.2),(918,447),None,(903.6,456.),(901.5,451.9),(898.7,450.2),(886,449.5),(874.2,447.9),(866,445.6),(860.5,441.1)],[((870,424.),(900.5,434.3)),((865.6,429.4),(905,439.)),((865,434.8),(902.5,443.4)),((867.5,440.2),(893.5,445.6))],(911,453),-4.2,(914,-4.2),None),
 ([(951.5,432.5),(951.5,425.3),(953.5,418.9),(958,414.5),(963.5,413),(969.8,413.3),(977.1,416.6),(985.3,419.8),(992.5,425.3),(997.5,429.8),(999.,435),(999,445),None,(984.2,450.5),(978,447.1),(968.9,445.7),(960.7,443.5),(954.8,438.9)],[((963.5,420.6),(985.5,430.9)),((959.5,425.7),(989.5,437.)),((958.4,430.9),(987.5,441.2)),((960,436.1),(977.5,441.9))],(991.8,448),-2.2,(991.5,-2.2),None),
 ([(1021.2,440),(1022.5,431.6),(1024.8,424.4),(1028.9,418.9),(1035.3,413.9),(1044.4,408.5),(1053.5,404.4),(1060.7,402.5),(1067.1,402.5),(1073.5,404.8),(1078.9,409.8),(1082.1,416.2),(1083,423.5),(1081.6,429.8),(1077.1,434.4),(1069.8,437.1),(1056.2,438.7),(1040.7,440.7),(1036.4,442.5),(1034.9,447.5),None],[((1040.5,420.6),(1067,410.9)),((1040.,425.4),(1072.6,416.9)),((1040.5,430.3),(1074.,423.)),((1043,435.1),(1064.5,430.6))],(1028,442),-.4,(1025.5,-.4),None)]
def seg(px,pz,a,b): a,b=np.array(a),np.array(b); d=b-a; t=np.clip(((px-a[0])*d[0]+(pz-a[1])*d[1])/(d@d),0,1); return np.hypot(px-a[0]-t*d[0],pz-a[1]-t*d[1])
st=lambda t:(lambda u:u*u*(3-2*u))(np.clip(t,0,1)); O=[]; g=.1
for k,(ou,gr,(hx,hy),y0,(rx,ry),ring) in enumerate(C):
    # one outline for head, neck and shaft down to the floor of the bag: 14 px wide = 3.24 mm, so the neck runs into the shaft without a step
    q7=RS/K; A=np.array([X(hx),y0,Z(hy)]); fx=976+(rx-976)*.86; e0=(hx,hy+9.); e1=(rx,477.5); e2=(fx,531.); ln=lambda a,b,n:[(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t) for t in np.linspace(0,1,n)]; cl=ln(e0,e1,max(3,int((477.5-e0[1])/5)))+ln(e1,e2,10)[1:]; tail=[(x+q7,z) for x,z in cl]+[(x-q7,z) for x,z in cl[::-1]]; j=ou.index(None); ou=ou[:j]+tail+ou[j+1:]
    P=np.c_[X([p[0] for p in ou]),Z([p[1] for p in ou])]; P=np.vstack([P,P[:1]]); tck,_=splprep(P.T,s=.1,per=True); o=np.array(splev(np.linspace(0,1,1600),tck)).T
    xs=np.arange(o[:,0].min()-.5,o[:,0].max()+.6,g); ys=np.arange(y0-2.6,y0+2.7,g); zs=np.arange(66.,o[:,1].max()+.6,g); XX,ZZ=np.meshgrid(xs,zs,indexing='ij'); q=np.c_[XX.ravel(),ZZ.ravel()]; D=cKDTree(o).query(q)[0]; D=np.where(Path(o).contains_points(q),D,-D).reshape(XX.shape)
    far=np.hypot(XX-A[0],ZZ-A[2]); T_=np.where(ZZ<A[2],0,st((far-.8)/5.)); heel=np.where(ZZ<A[2],0,st((far-3.2)/1.4)); S=st((D-1.05)/.45)*heel; G=np.zeros_like(D)
    for a,b in gr: d=seg(XX,ZZ,(X(a[0]),Z(a[1])),(X(b[0]),Z(b[1]))); G=np.maximum(G,.32*np.sqrt(np.clip(1-(d/.325)**2,0,1)))
    y=ys[None,:,None]-y0; Dq=D[:,None,:]; RR=(RS+(R-RS)*T_)[:,None,:]; HL=(RS+(H-RS)*T_)[:,None,:]; f=RR-np.sqrt(np.maximum(RR-Dq,0)**2+np.maximum(abs(y)-(HL-RR),0)**2); f=np.where(Dq<-1.5,Dq,f); f=np.minimum(f,y+HL-(.28*S+G)[:,None,:])
    if ring: f=f-.28*np.exp(-((zs-Z(ring))/.2)**2)[None,None,:]
    f=np.broadcast_to(f,(len(xs),len(ys),len(zs))).copy(); f[:,0]=f[:,-1]=f[0]=f[-1]=-1; f[:,:,-1]=-1; f[:,:,0]=-1
    v,fa,_,_=measure.marching_cubes(f.astype('f4'),0.,spacing=(g,)*3); m=M(mf.Mesh((v+[xs[0],ys[0],zs[0]]).astype(np.float32),fa[:,::-1].astype(np.uint32))); m=m if m.volume()>0 else M(mf.Mesh((v+[xs[0],ys[0],zs[0]]).astype(np.float32),fa.astype(np.uint32))); m=max(m.decompose(),key=lambda c:c.volume()); print('club',k+1,m.status(),'%.2f cm3'%(m.volume()/1000),np.round(m.bounding_box(),1)); O.append(m)
for i in range(5):
    for j in range(i): 
        o=(O[i]^O[j]).volume()
        if o>0: print('  clubs',j+1,i+1,'touch %.1f mm3'%o,np.round((O[i]^O[j]).bounding_box(),1))
# strength, hidden from the front: each SHAFT (never the head) goes straight back inside its own outline (the three on the left to y 7.3, just before the flag poles, so they stand as one block; the two others 3.4 mm deeper)
for i,m in enumerate(O):
    sil=m.rotate((90,0,0)).project().simplify(.02).offset(-.15,mf.JoinType.Round); a=C[i][3]; b=7.3 if i<3 else a+3.4; w=sil^mf.CrossSection.square((200,(99.6,89.,82.5,83.5,85.5)[i]*2),True); web=M.extrude(w,b-a).translate((0,0,a)).rotate((-90,0,0)); O[i]=m+web; print('  club',i+1,'back to y %.1f, %.0f mm3'%(b,web.volume()))
V,F,L=[],[],[]; n=0
for i,m in enumerate(O): u=m.to_mesh(); V.append(np.asarray(u.vert_properties)[:,:3]); F.append(np.asarray(u.tri_verts).astype(np.int64)+n); L.append(np.full(len(F[-1]),i)); n+=len(V[-1])
np.savez(J+'b/clubs.npz',v=np.vstack(V),f=np.vstack(F),l=np.concatenate(L))
