"""her jhumka stays hanging straight exactly as the art (front untouched); all strength behind it (owner 2026-12-18: hidden from front, front like the art):
1 same outline extruded backwards (thin links get thick)  2 skin plate behind disc + drops, set in from the outline  3 narrow spine plate -> neck  4 bar behind the stud-disc link."""
import sys, numpy as np, manifold3d as m3; sys.path.insert(0,"scripts/qa"); from joint_relief import mk, back; from scipy.spatial import ConvexHull
W="projects/couple_bust_glasses_saree/ready/work/"; q=np.load(W+"b4.npz"); Z={k:q[k] for k in ("v","f","l","cap","brush_gold")}; i=m3.Manifold.reserve_ids(2); B=mk(Z["v"],Z["f"],i)
cen=np.array([31.761,-22.861,0]); n=np.array([.09,.99,0]); n/=np.linalg.norm(n); u=np.array([n[1],-n[0],0]); TOP=79.6; TH,HK=float(sys.argv[1]),float(sys.argv[2])
P=lambda x,z,t: cen+u*x+[0,0,z]+n*t
def hull(L): return m3.Manifold.hull_points(np.array(L,"f4"))
bx=hull([P(w,z,t) for t in (-3,2.9) for w in (-5,5) for z in (67,TOP)]); E=min((B^bx).decompose(),key=lambda d:abs(d.bounding_box()[2]-68.4))
w0=np.asarray(E.to_mesh().vert_properties)[:,:3].astype(float); uu=(w0-cen)@u; zz=w0[:,2]; print("disc u",uu[(zz>73)&(zz<78)].min().round(2),uu[(zz>73)&(zz<78)].max().round(2),"drops",[(round(uu[(zz<b)&(uu>a)&(uu<a+1.6)].mean(),2)) for a,b in ((-4.3,72),(-2.6,71),(-.9,70),(.9,71),(2.6,72)) if ((zz<b)&(uu>a)&(uu<a+1.6)).any()])
add=m3.Manifold()
for k in np.arange(.2,TH+.01,.2): add=add+E.translate((n*k).tolist())
# plate: convex outline through the drop centres and the disc rim, set in
IN=.95; o=[]
for z in np.arange(73,79.2,.4):
    k=abs(zz-z)<.25
    for g in (-1,1): r=(g*uu[k]).max()-IN; o.append((g*max(.3,r),z))
for a,b in ((-4.4,-2.7),(-2.7,-.9),(-.9,.9),(.9,2.7),(2.7,4.4)):
    k=(zz<72.6)&(uu>a)&(uu<b); zt=zz[k].min(); c=uu[k&(zz<zt+1.6)].mean(); s=np.sign(c)*(.35 if abs(c)>2.7 else 0); o.append((c-s,zt+1.15)); print("drop",round(c,2),"tip",round(zt,2))
o=np.array(o); h=o[ConvexHull(o).vertices]; plate=hull([P(x,z,t) for x,z in h for t in (1.15,TH+1.75)])
tip=zz.min(); UC=-.3
def bar(*L): return hull([P(c+g*h,z,t) for z,c,h,t0,t1 in L for g in (-1,1) for t in (t0,t1)])      # z, centre, half width, front, back
spine=bar((tip+1.9,-.2,.45,1.6,3),(tip+1.0,-.5,.45,5.6,6.2),(tip+3.6,-.3,HK*.8,1.6,6.2))+bar((tip+3.5,-.3,HK*.8,1.6,6.2),(tip+5,UC,HK,1.6,6.2),(77.6,UC,HK,1.5,6.2))+bar((77.5,UC,HK,1.5,6.2),(79.0,-.35,.42,1.2,6))+bar((78.9,-.35,.42,1.2,6),(82.2,-.35,.5,1.9,5.2))
link=bar((77.9,-.35,.5,1.1,3.2),(79.6,-.35,.36,.65,3.4),(80.8,-.35,.45,.9,3.4))
C=B+add+plate+spine+link; p=sorted(C.decompose(),key=lambda m:-m.volume()); z,src=back(p[0],i,Z,len(Z["f"])); nw=src<0; z["l"][nw]=0; z["cap"][nw]=False; z["brush_gold"][nw]=False; np.savez(W+"b5.npz",**z)
print("bodies",[round(x.volume(),3) for x in p[:4]],"added mm3",round(p[0].volume()-B.volume(),1))
def cut(M,a): s=M^a; return round(s.volume()/.2,2)
print("link cut mm2 before/after",cut(B,hull([P(x,z,t) for x in (-1.6,1) for z in (79.1,79.3) for t in (-2,2.2)])),cut(p[0],hull([P(x,z,t) for x in (-1.6,1) for z in (79.1,79.3) for t in (-2,6)])),"| spine joint to the neck mm2",round((spine^hull([P(x,z,t) for x in (-4,4) for z in (60,79) for t in (3.6,3.8)])).volume()/.2,1),"| drop necks before/after",[ (cut(E,hull([P(x,zc+s_,t) for x in (c-.9,c+.9) for s_ in (0,.2) for t in (-3,6)])),cut(p[0],hull([P(x,zc+s_,t) for x in (c-.9,c+.9) for s_ in (0,.2) for t in (-3,3.2)]))) for c,zc in ((0,71.4),(-1.8,72.1),(1.8,72.1))])
