"""metal_test.py : wobble test for order 61 with a METAL spring of the owner's 200-piece kit (his photo, 29 Dec 2026): compression spring 9.5 x 19 mm (12 in the box).
One plain head of her real size (the heavier one: 36.5 x 36 x 39 mm, hair ends above the shoulders) + shoulders with a 13 mm neck on a foot.  v2: both spring ends sit 3.5 mm deep in a ring groove (10.6 / 7.6 mm),
15 mm stay free, 12.5 mm of that hidden in the head; 2.5 mm air under the chin, 3.5 mm to the shoulders.  The long-hair version (62 mm hair down the back, needs a counterweight) is old/metal_test_long_hair.py."""
import numpy as np, manifold3d as mf, math, os, trimesh
D='projects/couple_remote_bag/wobble/w/'; os.makedirs(D,exist_ok=True); M=mf.Manifold; CS=mf.CrossSection; mf.set_circular_segments(96)
GO,GI,DEEP,FREE,GAP,POCK,NECK=10.6,7.6,3.5,15.0,2.5,16.5,13.0      # v2, 29 Dec evening: v1 had 10.0 and the spring did not go in; the spring is 9.9-10.0 mm wide (measured on his photos against the 36 mm foot), 21.8 long
cyl=lambda d,h,z=0,d2=None: M.cylinder(h,d/2,(d2 or d)/2).translate((0,0,z))
def groove(z,up):      # ring groove opening at z, with a small lead-in
    if up: return cyl(GO,DEEP,z-.01)-cyl(GI,DEEP+1,z-.5)+(cyl(GO+.8,.4,z-.01,GO)-cyl(GI,.6,z-.1))
    return cyl(GO,DEEP+.01,z-DEEP)-cyl(GI,DEEP+1,z-DEEP-.5)+(cyl(GO,.41,z-.4,GO+.8)-cyl(GI,.6,z-.5))
def head(w,d,H):
    c=H/2+.6; e=M.sphere(1,128).scale((w/2,d/2,c)).translate((0,0,c)); h=M.batch_hull([e,M.cylinder(.1,.6).scale((w/2,d/2,1)).translate((0,0,2*c-.1))]).translate((0,0,-1.2)); h=h^M.cube((99,99,H),True).translate((0,0,H/2))
    p=FREE-GAP; return h-cyl(POCK,p+.01,-.01)-cyl(POCK+1.6,.8,-.01,POCK)-groove(p,True)
pill=lambda w,d,h,z=0: M.extrude(CS.batch_hull([CS.circle(d/2).translate((-(w-d)/2,0)),CS.circle(d/2).translate(((w-d)/2,0))]),h).translate((0,0,z))
hd=head(36.5,36.0,39.0); P=12.0; bd=pill(48,36,2.4)+M.hull(pill(34,20,.1,0)+pill(34,20,.1,P-3.5)+pill(28,14,.1,P-1.1))+cyl(NECK,P)-groove(P,False)
t=trimesh.Trimesh(*(lambda u:(u.vert_properties[:,:3],u.tri_verts))(hd.to_mesh())); V,A,c=t.volume,t.area,t.center_mass; w=(A*1.2+(V-A*1.2)*.10)*1.24e-3; g=9.81e-3; h=c[2]+GAP-FREE/2
print(f'head {V/1000:.1f} cm3 solid, about {w:.1f} g, centre {h:.1f} mm above the middle of the free spring'); E_=206000.; G=E_/2.6
J=w*1e-3*(h*h+.45*(V*.75/math.pi)**(2/3))*1e-6
for n9,D0,L in (('real 9.95 x 21.8',9.95,22.),):
    for d in (.5,.6,.7):
        I=math.pi*d**4/64; n=4.3; k=2*E_*I*G/(math.pi*n*(D0-d)/2*(E_+2*G)); s=k-w*g*h; print(f'  spring {n9}, wire {d}: stiff {k:.1f}, needs {w*g*h:.1f} Nmm/rad -> '+(f'{math.sqrt(s*1e-3/J)/2/math.pi:.1f} wobbles a second' if s>0 else 'falls over'))
H=hd.translate((0,0,P+GAP)); print('overlap',round((H^bd).volume(),3),'smallest air',round(H.min_gap(bd,10),2))
for a in range(2,21,2):
    v=max((hd.translate((0,0,GAP-FREE/2)).rotate(r).translate((0,0,P+FREE/2))^bd).volume() for r in ((a,0,0),(-a,0,0),(0,a,0)))
    if v>.01: print('head can lean about',a-2,'to',a,'degrees, then it rests on the shoulders'); break
def lay(n,m,x,y,flip):
    m=m.rotate((180,0,0)) if flip else m; b=m.bounding_box(); m=m.translate((x-(b[0]+b[3])/2,y-(b[1]+b[4])/2,-b[2])); u=m.to_mesh(); np.savez(D+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=np.asarray(u.tri_verts).astype(np.int64),l=np.zeros(len(u.tri_verts),int)); print(n,'bodies',len(m.decompose()),[round(q,1) for q in m.bounding_box()])
lay('p_head',hd,-22,0,True); lay('p_body',bd,24,0,False)
# size gauge: the same groove 10.3 / 10.6 / 10.9 mm wide, 1 / 2 / 3 dots -> tells the exact size for the real necks
def ring(D): return M.cylinder(3.6,D/2,D/2,96).translate((0,0,1.4))-M.cylinder(9,GI/2,GI/2,96)+(M.cylinder(.41,D/2,D/2+.4,96).translate((0,0,4.6))-M.cylinder(9,GI/2,GI/2,96))
bar=pill(46,16,5)
for i,D_ in enumerate((10.3,10.6,10.9)):
    bar-=ring(D_).translate((-14.6+14.6*i,0,0))
    for j in range(i+1): bar-=M.cylinder(1,.55,.55).translate((-14.6+14.6*i-1.1*i+2.2*j,6.65,4.5))
lay('p_gauge',bar,0,-32,False)
# picture: closed, and cut open with the spring
def coil(z0,z1,turns,R,r):
    s=np.linspace(0,1,int(turns*40)); th=s*turns*2*np.pi; z=z0+(z1-z0)*s; P_=np.c_[R*np.cos(th),R*np.sin(th),z]; v=[];f=[]; k=10
    T=np.gradient(P_,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.c_[np.cos(th),np.sin(th),0*th]; B=np.cross(T,N)
    for i in range(len(s)): v+= [P_[i]+r*(math.cos(q)*N[i]+math.sin(q)*B[i]) for q in np.arange(k)/k*2*math.pi]
    for i in range(len(s)-1):
        for q in range(k): a,b=i*k+q,i*k+(q+1)%k; f+=[(a,b,a+k),(b,b+k,a+k)]
    return np.array(v),np.array(f)
vs,fs,ls=[],[],[]; n0=0
def add(m,l,dx):
    global n0
    v,f=m if isinstance(m,tuple) else (np.asarray(m.to_mesh().vert_properties)[:,:3],np.asarray(m.to_mesh().tri_verts)); vs.append(v+np.array([dx,0,0])); fs.append(f+n0); ls.append(np.full(len(f),l)); n0+=len(v)
cut=M.cube((99,50,150),True).translate((0,-25,40)); add(bd,0,-34); add(H,1,-34); add(bd-cut,0,30); add(H-cut,1,30); add(coil(P-DEEP+.3,P+GAP+FREE-GAP+DEEP-.3,7.5,4.68,.3),2,30)
v,f=np.concatenate(vs).astype(float),np.concatenate(fs).astype(np.int64); np.savez(D+'scene.npz',v=v,f=f,l=np.concatenate(ls))
