"""Silica gel tube that lives INSIDE the hole of a filament spool, so it takes no room in the dry box (owner 2026-12-27: "give me 3d print like this to storge and keep silica gel or any better you can make" + a reel with a round
jar, slotted lid, loose orange beads).  46 mm wide, 56.6 mm long, screw lid (2-start thread, 45 deg flanks, closes in one turn), slits 1.2 mm: paper packets or loose beads.  No supports: jar on its floor, lid on its face.
-> jar.npz, lid.npz (as printed), both.npz (screwed together), plate_N.npz"""
import sys, numpy as np, trimesh, manifold3d as mf
D='projects/silica_tube/v2/'; R,W,HB=24.6,1.6,44.; RN,TD,PIT,LEAD,CL=21.4,1.2,3.5,7.,.4; HN=10.; TOP=1.8; SK=HN+.8; G=1.2          # radius, wall, shoulder height | thread root radius, depth, pitch, lead, radial play | neck, lid plate, lid skirt | slit
TS=240
def star(rf,z0,z1,dz=.2):                                            # solid whose radius is rf(theta,z)
    th=np.arange(TS)*2*np.pi/TS; zs=np.linspace(z0,z1,int(round((z1-z0)/dz))+1); r=np.stack([rf(th,z) for z in zs]); n=len(zs)
    V=np.concatenate([np.stack([r*np.cos(th),r*np.sin(th),np.repeat(zs[:,None],TS,1)],-1).reshape(-1,3),[[0,0,z0],[0,0,z1]]]); F=[]; a=np.arange(TS); b=(a+1)%TS
    for i in range(n-1): p,q=i*TS,(i+1)*TS; F+=[np.stack([p+a,p+b,q+b],1),np.stack([p+a,q+b,q+a],1)]
    F+=[np.stack([np.full(TS,n*TS),b,a],1),np.stack([np.full(TS,n*TS+1),(n-1)*TS+a,(n-1)*TS+b],1)]
    return mf.Manifold(mf.Mesh(V.astype(np.float32),np.concatenate(F).astype(np.uint32)))
def tooth(th,z): p=((z-LEAD*th/(2*np.pi))/PIT)%1*PIT; d=np.abs(p-PIT/2); return np.clip((.3+TD)-d,0,TD)      # flat crest 0.6, 45 deg flanks, flat root
cyl=lambda r,z0,z1,r2=None:mf.Manifold.cylinder(z1-z0,r,r if r2 is None else r2,160).translate((0,0,z0))
def bar(p,q,w,z0,z1):                                                # rounded slot from p to q
    p,q=np.array(p,float),np.array(q,float); c=mf.CrossSection.circle(w/2,20); return mf.CrossSection.batch_hull([c.translate(tuple(p)),c.translate(tuple(q))]).extrude(z1-z0).translate((0,0,z0))
def arc(r,a0,a1,w,z0,z1): t=np.radians(np.linspace(a0,a1,max(3,int(abs(a1-a0)/6)+1))); P=np.stack([r*np.cos(t),r*np.sin(t)],1); return sum((bar(P[i],P[i+1],w,z0,z1) for i in range(1,len(P)-1)),bar(P[0],P[1],w,z0,z1))
def face(rings,z0,z1,spokes=3):                                      # ring slots with spokes
    o=mf.Manifold()
    for k,r in enumerate(rings):
        g=np.degrees(3.2/r); s=360/spokes
        for i in range(spokes): o+=arc(r,i*s+g/2+(k%2)*s/2,(i+1)*s-g/2+(k%2)*s/2,G,z0,z1)
    return o
# ---- jar
def ext(th,z): f=min(1,max(0,(HB+HN-z)/1.6),1) if z>HB+HN-1.6 else min(1,max(0,(z-HB-.6)/1.)); return RN+tooth(th,z)*f-(max(0,z-(HB+HN-.8)))
jar=cyl(R,.6,HB)+cyl(R-.6,0,.6,R)+star(ext,HB-.4,HB+HN); RI=R-W; RB=RN-1.4
jar-=cyl(RI,1.6,HB-(RI-RB)-1.)+cyl(RI,HB-(RI-RB)-1.,HB-1.,RB)+cyl(RB,HB-1.01,HB+HN+1)
def slits(z0,z1,n,lean,off):                                         # leaning slits through the wall, lean in mm along the wall
    o=mf.Manifold(); m=9
    for i in range(n):
        a=2*np.pi*(i+off)/n; P=[]
        for k in range(m+1):
            t=k/m; b=a+lean*(t-.5)/R; z=z0+(z1-z0)*t; s=mf.Manifold.cube((6,G,.02),True).translate((R-1,0,z)).rotate((0,0,np.degrees(b))); P.append(s)
        for k in range(m): o+=mf.Manifold.batch_hull([P[k],P[k+1]])
    return o
Z=[(4.6,14.6),(17.2,27.2),(29.8,38.6)]
for k,(a,b) in enumerate(Z): jar-=slits(a,b,12,(b-a)*.8*(-1)**k,.5*(k%2))
jar-=face([4.,7.6,11.2,14.8,18.4],-1,3)
# ---- lid, in its closed place
z0=HB+.2; zt=z0+SK; z1=zt+TOP
def hole(th,z): return RN+CL+tooth(th,z)+max(0,1.-(z-z0))*1.
lid=cyl(R,z0,z1-.6)+cyl(R,z1-.6,z1,R-.6); lid-=star(hole,z0-.001,zt)
for i in range(40): t=2*np.pi*(i+.5)/40; lid-=mf.Manifold.cylinder(SK+TOP+2,1.1,1.1,16).translate(((R+.72)*np.cos(t),(R+.72)*np.sin(t),z0-1))      # grip 0.38 deep
S=1.3; zz=(z1-5,z1+1)                                              # Y3D cut through as slits: the letters are vents too
def poly(P): return sum((bar(P[i],P[i+1],S,*zz) for i in range(1,len(P)-1)),bar(P[0],P[1],S,*zz))
def curve(cx,cy,rx,ry,a0,a1,n=14): t=np.radians(np.linspace(a0,a1,n)); return [(cx+rx*np.cos(x),cy+ry*np.sin(x)) for x in t]
h=5.2; Y=poly([(-10.6,h),(-7.6,.4)])+poly([(-4.6,h),(-7.6,.4)])+poly([(-7.6,.4),(-7.6,-h)]); three=poly(curve(-.2,h/2+.05,2.4,h/2-.05,150,-80))+poly(curve(-.2,-h/2-.05,2.4,h/2-.05,80,-150)); dd=poly([(5.2,h-1.9),(5.2,-h+1.9)])+poly([(5.2+1.3,h)]+curve(6.6,0,4.,h,82,-82,20)+[(5.2+1.3,-h)])
lid-=(Y+three+dd); lid-=face([18.2],*zz,spokes=6)+arc(14.6,38,142,G,*zz)+arc(14.6,218,322,G,*zz)+arc(11.,52,128,G,*zz)+arc(11.,232,308,G,*zz)
# ---- version 2 (owner 2026-12-29, four photos: the 46 mm tube lies loose in the spool, "The inner is more hallow"): the hole is only a RING of about 53 mm, behind it the hub is wider.
# So the lid gets a 66 mm flange that lies in the cone of the ring from outside, and four spring fins that close when pushed in and open BEHIND the ring: they pull the flange tight.  Fits rings of 51.5 - 56 mm, any ring depth.
FL,FT=33.,2.2; SPAN,TF=44.,.9; NF=4
def rf(w): return 26.2 if w<3.5 else 26.2+3.*(w-3.5)/11.5 if w<15 else 29.2-3.4*(w-15)/3.4                    # tip radius of a fin at the distance w from the outer face
def fin(a0):
    ws=np.r_[0,np.linspace(3.5,15,24),np.linspace(15.4,18.4,8)]; n=30; V=[]
    for w in ws:
        u0=0. if w<=11.9 else .40; u=np.linspace(u0,1,n); r=(R-.5)+(rf(w)-TF/2-(R-.5))*u; t=np.radians(a0+SPAN*u); o,i=r+TF/2,r-TF/2; P=np.r_[np.c_[o*np.cos(t),o*np.sin(t)],np.c_[i*np.cos(t),i*np.sin(t)][::-1]]; V.append(np.c_[P,np.full(len(P),z1-w)])
    m=2*n; k=len(V); F=[]
    for q in range(k-1):
        A,B=q*m,(q+1)*m
        for j in range(m): j2=(j+1)%m; F+=[(A+j,B+j,B+j2),(A+j,B+j2,A+j2)]
    for j in range(n-1): a,b,c,d=j,j+1,m-2-j,m-1-j; F+=[(a,b,c),(a,c,d)]; e=(k-1)*m; F+=[(e+a,e+c,e+b),(e+a,e+d,e+c)]
    s=mf.Manifold(mf.Mesh(np.concatenate(V).astype(np.float32),np.array(F).astype(np.uint32))); 
    if s.volume()<0: s=mf.Manifold(mf.Mesh(np.concatenate(V).astype(np.float32),np.array(F)[:,::-1].astype(np.uint32)))
    assert s.volume()>0,(s.status(),s.volume()); return s
def sector(r0,r1,a0,a1,z0_,z1_): t=np.radians(np.linspace(a0,a1,40)); return mf.CrossSection([np.r_[np.c_[r1*np.cos(t),r1*np.sin(t)],np.c_[r0*np.cos(t),r0*np.sin(t)][::-1]]]).extrude(z1_-z0_).translate((0,0,z0_))
flange=cyl(FL-.5,z1-FT,z1)+cyl(FL,z1-FT,z1-.5); A0=[k*360/NF for k in range(NF)]
for a in A0: flange-=sector(R-.01,27.6,a-1.,a+SPAN+3.5,z1-FT-1,z1+1)                                       # a window for every fin: it starts on the plate and can move
for a in (67.,247.): flange-=mf.CrossSection.square((20,16),True).offset(-3,mf.JoinType.Round,2,32).offset(3,mf.JoinType.Round,2,32).extrude(FT+2).translate((FL+1.5,0,z1-FT-1)).rotate((0,0,a))      # two places for a finger behind the flange
lid=lid+flange+sum((fin(a) for a in A0),mf.Manifold())
def T(m): u=m.to_mesh(); return trimesh.Trimesh(u.vert_properties[:,:3],u.tri_verts,process=True)
def save(n,m,l=0): np.savez(D+n+'.npz',v=m.vertices.astype(np.float64),f=m.faces.astype(np.int64),l=np.full(len(m.faces),l) if np.isscalar(l) else l)
J,L=T(jar),T(lid); x=(jar^lid).volume(); print('jar and lid closed: overlap %.3f mm3'%x)
up=(jar^lid.translate((0,0,1.0))).volume(); print('lid pulled 1 mm straight up: overlap %.1f mm3 (thread holds)'%up); print('unscrewing 90 deg:',round((jar^lid.rotate((0,0,90)).translate((0,0,LEAD/4))).volume(),3))
LP=L.copy(); LP.apply_transform(trimesh.transformations.rotation_matrix(np.pi,[1,0,0])); LP.apply_translation([0,0,-LP.bounds[0][2]])
for n,m in(('jar',J),('lid',LP)): print(n,'closed',m.is_watertight,'bodies',m.body_count,'cm3 %.1f'%(m.volume/1000),m.bounds.round(1).tolist()); save(n,m)
inn=np.pi*(RI**2*(HB-(RI-RB)-2.6)+RB**2*(HN+3))/1000; print('room inside %.0f cm3 = %.0f g loose beads'%(inn,inn*.72),'length',round(z1,1))
b=trimesh.util.concatenate([J,L]); save('both',b,np.r_[np.zeros(len(J.faces),int),np.ones(len(L.faces),int)])
N=int(sys.argv[1]) if len(sys.argv)>1 else 3; P=[]
for i in range(N):
    for k,m in enumerate((J,LP)): q=m.copy(); q.apply_translation([(i-(N-1)/2)*72,(-32 if k==0 else 32),0]); P.append(q)
p=trimesh.util.concatenate(P); save(f'plate_{N}',p); print('plate',p.bounds.round(1).tolist())
