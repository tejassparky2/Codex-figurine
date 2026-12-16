"""Risk test A (oracle): super-faces with the MAJORITY ACCEPTED label = the best any labelling of these pieces can reach."""
import numpy as np, sys, time, json
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/scripts/qa",R+"/scripts",R+"/scripts/auto",R]
import partmap as PM, partmap_score as S, meshops, colorspace
W=R+"/projects/_partmap/"+sys.argv[1]+"/"
z=np.load(W+"mesh.npz"); V=z["v"].astype(float); F=z["f"].astype(np.int64); rgb=z["frgb"]
t=np.load(W+"truth.npz"); truth=t["truth"].astype(np.int64); ok=t["ok"]
names=sys.argv[2].split(",")
t0=time.time(); fa,fb,ev=meshops.face_adjacency(F,len(V)); nrm,area=meshops.face_normals_areas(V,F)
try:
    c=np.load(W+"clay.npz"); ke=c["ke"]; feat=c["feat"]
except Exception:
    ke,N=PM.clay_curvature(V,F,fa,fb,ev,0.12); print("clay",round(time.time()-t0),"s",flush=True)
    lab=colorspace.srgb_to_lab(rgb).astype(float); lab[:,0]*=0.5
    C=V[F].mean(1); el=np.linalg.norm(V[ev[:,0]]-V[ev[:,1]],axis=1); w=el/(np.linalg.norm(C[fa]-C[fb],axis=1)+1e-9)
    feat=PM.smooth_field(lab,area,fa,fb,w,0.06); print("smooth tex",round(time.time()-t0),"s",flush=True)
    np.savez(W+"clay.npz",ke=ke.astype(np.float32),feat=feat.astype(np.float32),N=N.astype(np.float32))
print("ke pcts 1,5,50,95,99",np.percentile(ke,[1,5,50,95,99]).round(2))
res=[]
for size,bk,bt in ((0.5,6,0.2),(1,6,0.2),(2,6,0.2),(4,6,0.2),(1,0,0),(2,0,0),(2,6,0),(2,0,0.2),(2,20,0.6)):
    t1=time.time(); pc=PM.make_pieces(V,F,fa,fb,ev,ke,feat,size,bk,bt); npc=int(pc.max())+1
    M=np.zeros((npc,len(names))); np.add.at(M,(pc,truth),area*ok); orc=M.argmax(1)[pc]
    pure=M.max(1)/np.maximum(M.sum(1),1e-12); pa=M.sum(1)
    r=S.score(V,F,orc,V,F,truth,names,keep_t=ok); r.pop("_arrays")
    # distance of accepted edges to the nearest piece border
    be=pc[fa]!=pc[fb]; te=(truth[fa]!=truth[fb])&ok[fa]&ok[fb]; mid=(V[ev[:,0]]+V[ev[:,1]])/2; el=np.linalg.norm(V[ev[:,0]]-V[ev[:,1]],axis=1)
    from scipy.spatial import cKDTree
    d=cKDTree(mid[be]).query(mid[te],workers=-1)[0]
    row=dict(size=size,beta_k=bk,beta_t=bt,pieces=npc,sec=round(time.time()-t1,1),differs_pct=r["differs_pct"],differs_mm2=r["differs_mm2"],
             mixed_pieces_area_pct=round(100*pa[pure<0.8].sum()/pa.sum(),2),edge_to_border_p50=round(S.wpct(d,el[te],50),3),edge_to_border_p95=round(S.wpct(d,el[te],95),3),
             oracle_edge=r["edge_accepted_to_pred"],small=r["small_parts"],lost=[(x["colour"],x["mm2"]) for x in r["small_parts_lost"][:8]],recall={k:v["recall"] for k,v in r["colours"].items()})
    res.append(row); print(json.dumps(row),flush=True)
json.dump(res,open(W+"scores/oracle_pieces.json","w"),indent=1)
