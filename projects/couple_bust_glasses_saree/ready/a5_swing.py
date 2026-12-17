"""her jhumka swung back from the ear lobe so it RESTS ON and fuses with her neck (no extra piece; owner 2026-12-18: the block behind it looks odd)."""
import sys, numpy as np, manifold3d as m3; sys.path.insert(0,"scripts/qa"); from joint_relief import mk, back
W="projects/couple_bust_glasses_saree/ready/work/"; q=np.load(W+"b4.npz"); Z={k:q[k] for k in ("v","f","l","cap","brush_gold")}; i=m3.Manifold.reserve_ids(2); B=mk(Z["v"],Z["f"],i)
cen=np.array([31.761,-22.861,0]); n=np.array([.09,.99,0]); n/=np.linalg.norm(n); u=np.array([n[1],-n[0],0]); TOP=79.6; S0,SU=float(sys.argv[1]),float(sys.argv[2])
bx=m3.Manifold.hull_points(np.array([cen+n*t+u*w+[0,0,z] for t in (-3,2.9) for w in (-5,5) for z in (67,TOP)],"f4")); D=(B^bx).decompose(); E=min(D,key=lambda d:abs(d.bounding_box()[2]-68.4)); w0=np.asarray(E.to_mesh().vert_properties)[:,:3].astype(float); cut=m3.Manifold(); off=.04*np.array([[a,b,c] for a in (-1,1) for b in (-1,1) for c in (-1,1)])
for a in np.arange(68,TOP,.6):      # cut region = tight skin round the earring only, so nothing else is touched
    for b in np.arange(-5,5,1.):
        k=(w0[:,2]>=a-.35)&(w0[:,2]<=a+.95)&((w0-cen)@u>=b-.35)&((w0-cen)@u<=b+1.35)
        if k.sum()>3: cut=cut+m3.Manifold.hull_points((w0[k][:,None]+off).reshape(-1,3).astype("f4"))
cut=cut^m3.Manifold.cube([400,400,TOP],False).translate([-200,-200,0]); D=(B^cut).decompose(); E=max(D,key=lambda d:d.volume()); keep=B-cut; print("pieces in the cut",[round(d.volume(),3) for d in D][:6])
sh=lambda p:(S0+SU*((p-cen)@u))*(1-(1-np.clip((TOP-p[:,2])/9.5,0,1))**1.7)
E=E.warp_batch(lambda p: (p+sh(p)[:,None]*n)); v=np.asarray(E.to_mesh().vert_properties)[:,:3].astype(float); t=(v-cen)@n-sh(v)
fill=m3.Manifold(); uu=(w0-cen)@u; IN=.55
def half(z,g): k=(abs(w0[:,2]-z)<.3)&(g*uu>0); return g*max(.25,(g*uu[k]).max()-IN if k.any() else .25)
tb=lambda z: np.interp(z,[72,74,76,78,79,79.6],[1.05,.85,.75,.7,.3,.4])
for a in np.arange(72.6,79.0,.4):      # joins the disc's back to the neck, set in from the real rim, follows the swing
    q4=np.array([cen+u*half(z,g)+[0,0,z] for z in (a,a+.42) for g in (-1,1)]); f0=q4+(sh(q4)+tb(q4[:,2]))[:,None]*n; fill=fill+m3.Manifold.hull_points(np.r_[f0,f0+n*3.6].astype("f4"))
UC=float(sys.argv[4])
def bar(L): return m3.Manifold.hull_points(np.array([cen+n*t+u*(UC+g*h)+[0,0,z] for z,h,t0,t1 in L for t in (t0,t1) for g in (-1,1)],"f4"))
H=float(sys.argv[3]); fill=fill+bar([(77.6,H,1.75,5.2),(79.3,H,.7,5.2)])+bar([(79.3,H,.7,5.2),(80.6,H,.5,5.2)])+bar([(80.6,H,.5,5.2),(82.6,H*.9,1.5,5.0)])      # behind the link stud -> disc (owner 2026-12-18)
L0=keep^m3.Manifold.hull_points(np.array([cen+n*t+u*g+[0,0,z] for t in (-4,6) for g in (-4,4) for z in (79.8,80.0)],"f4")); print("link cut at z 79.9 before mm2",[round(x.volume()/.2,2) for x in L0.decompose()])
C=keep+E+fill; p=sorted(C.decompose(),key=lambda m:-m.volume()); z,src=back(p[0],i,Z,len(Z["f"])); nw=src<0; z["l"][nw]=0; z["cap"][nw]=False; z["brush_gold"][nw]=False; np.savez(W+"b5.npz",**z)
print("earring mm3",round(E.volume(),1),"buried in the neck / fill",round((E^(keep+fill)).volume(),1),"new faces",nw.sum(),"bodies",[round(x.volume(),2) for x in p[:4]])

L1=p[0]^m3.Manifold.hull_points(np.array([cen+n*t+u*g+[0,0,z_] for t in (-4,6) for g in (-4,4) for z_ in (79.8,80.0)],"f4")); print("link cut after mm2",[round(x.volume()/.2,2) for x in L1.decompose()])
