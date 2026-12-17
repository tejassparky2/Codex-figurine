# exact material on HER that must go so she slides straight in; best direction = least to shave
import sys, numpy as np; sys.path[:0]=["scripts/qa","scripts","."]
from joint_path import Field
from scipy.cluster.hierarchy import fclusterdata
R="projects/couple_green_saree/color_v8/ready/"; a,b=[np.load(R+p) for p in ("glasses/g_D.npz","final/bride_face3e.npz")]
V,F,W,H=a["v"].astype(float),a["f"].astype(int),b["v"].astype(float),b["f"].astype(int)
S=Field(V,F,[-20,-27,55],[45,27,165],.15); P=W[H].mean(1); cap=b["cap"].astype(bool); near=(P>[-19,-26,56]).all(1)&(P<[44,26,164]).all(1); rest=S(P[near])
rng=np.random.default_rng(1); sub=np.flatnonzero(near); sm=rng.choice(sub,120000,replace=False); st=np.r_[np.arange(.4,4,.4),np.arange(4,9,.8),10,13,17]
def sweep(d,I,st=st):
    m=np.zeros(len(I),"f4")
    for s in st: m=np.maximum(m,S(P[I]+d*s))
    return m
vec=lambda el,az:np.array([np.cos(np.radians(el))*np.sin(np.radians(az)),np.cos(np.radians(el))*np.cos(np.radians(az)),np.sin(np.radians(el))])
r=[]
for el in range(-60,61,12):
    for az in range(0,360,12):
        d=vec(el,az); m=0
        for s in st:
            m=max(m,float(np.sort(S(P[sm]+d*s))[-8]))
            if m>4: break
        r.append((m,el,az))
r.sort(); print([ (round(x[0],2),x[1],x[2]) for x in r[:8]])
d=vec(*r[0][1:]); m=sweep(d,sub); D=np.zeros(len(P),"f4"); D[sub]=m; k=np.flatnonzero(D>.15); A=np.linalg.norm(np.cross(W[H[:,1]]-W[H[:,0]],W[H[:,2]]-W[H[:,0]]),axis=1)/2
print("dir",d.round(2),"shave area",A[k].sum().round(1),"mm2, on glue face",A[k][cap[k]].sum().round(1)); t=k[rng.choice(len(k),min(4000,len(k)),replace=False)]; c=fclusterdata(P[t],1.5,"distance")
for j in np.argsort(-np.bincount(c))[:10]:
    w=t[c==j]
    if len(w)>15: print(" zone",P[w].mean(0).round(1),"box",P[w].min(0).round(1),P[w].max(0).round(1),"depth",D[w].max().round(2),"glue",cap[w].mean().round(2))
L=b["l"].astype(int).copy(); L[cap]=6; L[D>.15]=7; L[D>1]=8; np.savez("projects/couple_green_saree/color_v8/joint/mark.npz",v=W,f=H,l=L); np.save("projects/couple_green_saree/color_v8/joint/D.npy",D)
