"""One honeycomb wall shelf for a figurine (owner 2026-12-27: "Make 4 honeycomb in which i can keep figurine for wall", then "Not four only 1 which i keep in space between", then "Or 3" with three circles).
Printed lying on its back, no supports: black tube, gold front rim = one colour change by height.  Flat bottom 118 mm wide, 204 mm high inside: 13 / 15 / 18 cm figurine on its base.
Hang: one screw through the keyhole of the tab (top, behind the figurine); the back flange takes tape so it cannot turn.   -> hc/shelf_black.npz, hc/shelf_gold.npz"""
import numpy as np, trimesh, manifold3d as mf
D='projects/studio_wall/hc/'; W2=121.; A=W2*np.cos(np.pi/6); T,DEP,RIM,GO=1.68,100.,6.,4.4          # half width, half height, wall (4 lines), depth, width and height of the gold rim
def ring(prof):                                                      # closed profile (in = mm inward from the outside face, z) swept round the 6 corners -> watertight
    P=np.array(prof,float); n=len(P); c=[(np.cos(a),np.sin(a)) for a in np.arange(6)*np.pi/3]; V=np.array([[(A-i)/np.cos(np.pi/6)*x,(A-i)/np.cos(np.pi/6)*y,z] for x,y in c for i,z in P]); F=[]
    for k in range(6):
        for j in range(n): a,b=k*n+j,k*n+(j+1)%n; q,r=((k+1)%6)*n+j,((k+1)%6)*n+(j+1)%n; F+=[(a,q,r),(a,r,b)]
    m=trimesh.Trimesh(V,np.array(F),process=False)
    if m.volume<0: m.invert()
    return m
z1=DEP-GO; body=ring([(0,0),(9,0),(9,2.),(T,2.),(T,z1-(RIM-T)),(RIM,z1),(0,z1)]); gold=ring([(0,z1),(RIM,z1),(RIM,DEP-.8),(RIM-.8,DEP),(.8,DEP),(0,DEP-.8)])       # flange 9 mm at the back, 45 deg flare to the rim (also stops the figurine)
hy=A-14.; disc=lambda x,y,r:[(x+r*np.cos(a),y+r*np.sin(a)) for a in np.linspace(0,2*np.pi,48,endpoint=False)]; CS=lambda p:mf.CrossSection([np.array(p,float)],mf.FillRule.NonZero)
tab=CS([(-20,A-30),(20,A-30),(34,A-1),(-34,A-1)]).offset(-3,mf.JoinType.Round,2,32).offset(3,mf.JoinType.Round,2,32); key=CS(disc(0,hy-9,5.3))+CS([(-2.6,hy-9),(2.6,hy-9),(2.6,hy),(-2.6,hy)])+CS(disc(0,hy,2.6))      # screw head 10 mm at most, neck 5 mm
M=lambda m:mf.Manifold(mf.Mesh(np.asarray(m.vertices,np.float32),np.asarray(m.faces,np.uint32))); u=(M(body)+(tab-key).extrude(3.4)).to_mesh(); black=trimesh.Trimesh(u.vert_properties[:,:3],u.tri_verts,process=True)
for n,m in(('black',black),('gold',gold)):
    print(n,'closed',m.is_watertight,'bodies',m.body_count,'cm3 %.0f'%(m.volume/1000),m.bounds.round(1).tolist()); np.savez(D+f'shelf_{n}.npz',v=m.vertices.astype(np.float64),f=m.faces.astype(np.int64))
print('outside %.0f x %.0f x %.0f | inside height %.0f, front opening %.0f high | flat bottom %.0f wide inside | screw %.0f mm under the top'%(2*W2,2*A,DEP,2*A-2*T,2*A-2*RIM,(A-T)/np.cos(np.pi/6),A-hy))
