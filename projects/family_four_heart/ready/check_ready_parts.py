"""FINAL print files -> tilt undone -> stand them together: size, glue fit between neighbours, soles in the base pocket, balance.
writes base/asm.npz + asm_l.npy + asm_pal.json for the renders, and ready/final_*.npz for glue_fit.  Run from the repo root."""
import sys, json, zipfile, re, numpy as np, cv2, manifold3d as m3
sys.path[:0]=["scripts","."]; from scipy.spatial import cKDTree
J="projects/family_four_heart/"; R=J+"models/print_ready/"; N=("boy","dad","mom","girl")
def ready(f):
    z=zipfile.ZipFile(f); b=max((z.read(n) for n in z.namelist() if n.startswith("3D/Objects/") and n.endswith(".model")),key=len)
    return np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',b),float),np.array([[re.search(k+rb"=\"(\d+)\"",q).group(1) for k in (b"v1",b"v2",b"v3")] for q in re.findall(rb"<triangle [^>]*>",b)],np.int64)
fit=json.load(open(J+"base/fit.json")); info=json.load(open(J+"base/Family4-base.base.json")); off=np.array(info["figure_offset_mm"])
a=np.load(J+"base/assembled.npz"); sc=10; lo=np.array([-65,-45.]); sz=(1300,900)
def ras(T):
    im=np.zeros((sz[1],sz[0]),np.uint8)
    for q in ((T[:,:,:2]-lo)*sc).round().astype(np.int32): cv2.fillConvexPoly(im,q,1)
    return im>0
pock=np.zeros((sz[1],sz[0]),np.uint8)
for p in fit["feet1p5"]: cv2.fillPoly(pock,[((np.array(p)-lo)*sc).round().astype(np.int32)],1)
pock=cv2.dilate(pock,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(2*.4*sc)+1,)*2))>0
M=0; g=np.zeros(3); V_=[];F_=[];L_=[];k=0
for n in N:
    z=np.load(J+f"ready/w_{n}/{n}.npz"); P,f,l=z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int); V,F=ready(R+f"Family4-{n.capitalize()}-150mm-U1-tilt45-READY.3mf")
    V=V-(V.min(0)-P.min(0)); d=cKDTree(P).query(V)[0]; print(n,"print file vs part: max difference %.4f mm"%d.max(),"faces",len(F),len(f))
    a_,b_,c_=V[F[:,0]],V[F[:,1]],V[F[:,2]]; w=np.einsum("ij,ij->i",a_,np.cross(b_,c_))/6; g+=((a_+b_+c_)/4*w[:,None]).sum(0); M+=w.sum()
    s=V[F][V[F][:,:,2].max(1)<V[:,2].min()+.05]; A=ras(s); print("   soles %.1f mm2, outside the pocket %.2f mm2, floor z %.3f"%(A.sum()/sc**2,(A&~pock).sum()/sc**2,V[:,2].min()))
    cap=np.load(J+f"ready/parts3/{n}.npz"); C=cKDTree(cap["v"][cap["f"][cap["cap"].astype(bool)]].mean(1)).query(P[f].mean(1))[0]<.02; np.savez(J+f"ready/final/{n}.npz",v=P,f=f,cap=C)
    V_.append(P+off); F_.append(f+k); L_.append(l); k+=len(P)
g/=M; pts=np.array([q for c in fit["contact"] for q in c],np.float32); print("centre of mass",g.round(1),"inside the soles' outline by %.1f mm"%cv2.pointPolygonTest(cv2.convexHull(pts),(float(g[0]),float(g[1])),True))
u=np.unique(a["pl"]); print("plaque labels",u)
for v,f,l in ((a["bv"],a["bf"],np.full(len(a["bf"]),11)),(a["pv"],a["pf"],np.where(a["pl"]==0,11,5))): V_.append(v);F_.append(f.astype(np.int64)+k);L_.append(l);k+=len(v)
np.savez(J+"base/asm.npz",v=np.vstack(V_).astype(np.float32),f=np.vstack(F_)); np.save(J+"base/asm_l.npy",np.concatenate(L_).astype(np.int64))
json.dump({"palette":["#E6BAA8","#141416","#F4F4F2","#4C2C21","#F9A800","#BB1D11","#01387B","#B79A77","#7FB2E5","#8C979D","#F1B3C0","#141416"]},open(J+"base/asm_pal.json","w"))
