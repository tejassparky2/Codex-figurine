import sys, numpy as np, manifold3d as m3, time
sys.path.insert(0,"scripts/f1"); from pin_holes import slide_search
R="projects/couple_green_saree/color_v8/ready/"; Z=[np.load(R+p) for p in ("glasses/g_D.npz","final/bride_face3e.npz")]
for z in Z: print(z.files,len(z["f"]),z["v"].min(0).round(1),z["v"].max(0).round(1),"cap mm2",)
mk=lambda z:m3.Manifold(m3.Mesh(vert_properties=np.ascontiguousarray(z["v"].astype("f4")),tri_verts=np.ascontiguousarray(z["f"].astype("u4"))))
G,B=map(mk,Z); print(G.status(),B.status(),"rest",(G^B).volume())
t=time.time(); b,o,top=slide_search(G,B); print("2 mm best",b,o,top,round(time.time()-t))
res=[]
for el in range(-75,90,15):
    for az in range(0,360,15):
        e,a=np.radians([el,az]); d=np.array([np.cos(e)*np.sin(a),np.cos(e)*np.cos(a),np.sin(e)]); v=[]
        for s in (2,5,10,20,35):
            v.append(abs((G^B.translate((d*s).tolist())).volume()))
            if v[-1]>400: v+=[999]*(5-len(v)); break
        res.append((max(v),el,az,np.round(v,1).tolist()))
res.sort(key=lambda x:x[0]); print(*res[:12],sep="\n"); print(round(time.time()-t))
