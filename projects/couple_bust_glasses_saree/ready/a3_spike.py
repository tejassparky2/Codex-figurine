"""the 3 mm spike on his glue edge (her saree edge, x -1.3..0.4, z > 40.6) goes to HER piece."""
import numpy as np, manifold3d as m3
W="projects/couple_bust_glasses_saree/ready/work/"; g=dict(np.load(W+"g2.npz")); b=dict(np.load(W+"b1.npz"))
ID=m3.Manifold.reserve_ids(2)
def mk(v,f,i): return m3.Manifold(m3.Mesh(run_index=np.array([0,3*len(f)],"u4"),run_original_id=np.array([i],"u4"),vert_properties=np.ascontiguousarray(v.astype("f4")),tri_verts=np.ascontiguousarray(f.astype("u4")),face_id=np.arange(len(f),dtype="u4")))
def lab(M,src):        # src: list of (id, dict)
    o=M.to_mesh(); r=np.asarray(o.run_index)//3; ids=np.asarray(o.run_original_id); f=np.asarray(o.tri_verts).astype("i8"); v=np.asarray(o.vert_properties)[:,:3]; fid=np.asarray(o.face_id).astype("i8"); out={k:np.zeros(len(f),src[0][1][k].dtype) for k in ("l","cap","brush_gold")}; seen=np.zeros(len(f),bool)
    for a,c,i in zip(r[:-1],r[1:],ids):
        for q,z in src:
            if i==q:
                for k in out: out[k][a:c]=z[k][fid[a:c]]
                seen[a:c]=1
    return dict(v=v,f=f,**out),seen
G=mk(g["v"],g["f"],ID); B=mk(b["v"],b["f"],ID+1); print(G.status(),B.status(),G.volume(),B.volume())
box=m3.Manifold.cube([1.9,5.0,6.0]).translate([-1.45,-4.2,40.6]); spike=sorted((G^box).decompose(),key=lambda m:-m.volume()); print([(round(m.volume(),2),np.round(m.bounding_box(),1).tolist()) for m in spike])
sp=spike[0]; G2=G-sp; c=np.array(sp.bounding_box()).reshape(2,3).mean(0); big=sp.translate((-c).tolist()).scale([1.12,1.08,1.08]).translate(c.tolist())
gi=ID; bi=ID+1; z,seen=lab(G2,[(gi,g)]); z["l"][~seen]=3; z["cap"][~seen]=True; z["brush_gold"][:]=False; np.savez(W+"g3.npz",**z); print("groom",len(z["f"]),"new faces",(~seen).sum(), G2.status())
gg=dict(g); gg["l"]=np.full_like(g["l"],4); B2=max((B+big).decompose(),key=lambda m:m.volume()); z,seen=lab(B2,[(bi,b),(gi,gg)]); z["l"][~seen]=4; z["cap"][~seen]=True; p=B2.decompose(); print("bride",len(z["f"]),"new",(~seen).sum(),B2.status(),"pieces",[round(q.volume(),3) for q in p][:6]); np.savez(W+"b3.npz",**z)
