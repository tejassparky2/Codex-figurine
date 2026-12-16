"""section area (mm2) of the cut through each neck, level and along the -45 print layers (manifold3d slice)."""
import numpy as np, manifold3d as mf
z=np.load('projects/birthday_dad_three_men/ready/d1.npz'); V,F=z['v'],z['f']
for nm,x,y,r in (("left",-26,0,(102,120)),("dad",0,0,(96,114)),("right",28,0,(104,122))):
    for a in (0,-45):
        t=np.radians(a); R=np.array([[1,0,0],[0,np.cos(t),-np.sin(t)],[0,np.sin(t),np.cos(t)]]); P=(V-[x,y,0])@R.T
        M=mf.Manifold(mf.Mesh(vert_properties=P.astype(np.float32),tri_verts=F.astype(np.uint32))); out=[]
        for q in np.arange(*r,2.):
            c=R@np.array([0,0,q]); best=None
            for g in M.slice(float(c[2])).decompose():
                b=g.bounds()
                if b[0]<=c[0]<=b[2] and b[1]<=c[1]<=b[3]: best=max(best or 0,g.area())
            out.append((int(q),round(best) if best else None))
        print(nm,a,out)
