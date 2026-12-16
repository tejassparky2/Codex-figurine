"""t1_compare.py: Tripo Studio part map (export of task a6817c96 segmentation) vs our r3o colours, same model, same frame.
Each part gets the ONE colour that covers most of it; wrong = area whose r3o colour differs. Out: work/parts.npz, work/parts.json, work/sheet.jpg"""
import sys, json, numpy as np
from scipy.spatial import cKDTree
R="C:/Users/tejas/Documents/figurines"; S=R+"/projects/saint_serpent_throne/color_v3/work"; sys.path[:0]=[R+"/scripts",S+"/tools",S]
from glbread import load_parts
import rv
M=sys.argv[1]; P=load_parts(f"models/tripo_seg/bust_tripo_seg_{M}.glb"); V=[];F=[];p=[];o=0
for i,q in enumerate(P):
    v,f=q[1],q[2]; V.append(np.c_[v[:,0],-v[:,2],v[:,1]]*130.0); F.append(f+o); p.append(np.full(len(f),i)); o+=len(v)
V=np.vstack(V).astype(float);F=np.vstack(F).astype(np.int64);p=np.concatenate(p)
C=V[F].mean(1); A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
G=[];L=[];W=[]
for k,w in enumerate(("groom","bride")):
    z=np.load(f"color_r3o/parts/{w}.npz"); l=z["l"].astype(int).copy(); l[z["brush_gold"].astype(bool)]=6; c=z["v"].astype(float)[z["f"]].mean(1); cap=z["cap"].astype(bool); G.append(c[~cap]);L.append(l[~cap]);W.append(np.full((~cap).sum(),k))
G=np.vstack(G);L=np.concatenate(L);W=np.concatenate(W); d,i=cKDTree(G).query(C,workers=-1); t=L[i]; who=W[i]; ok=d<0.6
N=["skin","black","white","brown","purple","orange","gold","red"]; out=[]; col=np.zeros(len(F),int); H=["#E6BAA8","#141416","#F4F4F2","#8D4931","#854C83","#D67842","#EFC13A","#BB1D11"]
print("verts",V.min(0).round(1),V.max(0).round(1),"faces",len(F),"nn p99",np.percentile(d,99).round(3))
for k in range(len(P)):
    m=(p==k); a=np.bincount(t[m&ok],A[m&ok],8); b=int(a.argmax()); col[m]=b
    r=dict(part=P[k][0],area=round(float(A[m].sum()),1),colour=N[b],pure=round(float(a[b]/a.sum()),3),centre=C[m].mean(0).round(0).tolist(),mix={N[j]:round(float(a[j]),1) for j in np.argsort(-a) if a[j]>0.5}); out.append(r); print(r)
wr=(col!=t)&ok; print("wrong area",A[wr].sum().round(),"of",A[ok].sum().round(),"=",(100*A[wr].sum()/A[ok].sum()).round(1),"%")
for j in range(8): print(" ",N[j],"area",A[ok&(t==j)].sum().round(1),"right",(100*A[ok&(t==j)&(col==j)].sum()/max(A[ok&(t==j)].sum(),1e-9)).round(1),"%")
np.savez(f"color_tseg/work/{M}.npz",v=V,f=F,part=p,ours=t,best=col,ok=ok); json.dump(out,open(f"color_tseg/work/{M}.json","w"),indent=1)
import colorsys
pal=["#%02x%02x%02x"%tuple(int(255*x) for x in colorsys.hsv_to_rgb((k*0.381966)%1,0.55+0.4*(k%2),0.95-0.3*(k%3)/2)) for k in range(len(P))]
v=[("his face",(-16,-12,97),30,0,0),("her face",(20,-18,82),28,-15,0),("her face side",(20,-18,82),28,35,0),("bangles",(-3,-25,23),14,0,0)]
I=[]
for nm,l,h in(("TRIPO PARTS",p,pal),("ONE COLOUR PER PART",col,H),("OURS (r3o)",t,H)):
    lk=rv.Look(V,F,l,h)
    for a,c,hh,y,e in v: I.append(rv.label(lk.shot(np.array(c,float),hh,y,e,800,mode="lit")[0],f"{nm}: {a}"))
rv.grid(I,4).convert("RGB").save(f"color_tseg/work/sheet_{M}.jpg",quality=90)
