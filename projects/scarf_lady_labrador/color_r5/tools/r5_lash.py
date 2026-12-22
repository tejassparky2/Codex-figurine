"""r5 step 2: LASHES = the whole sculpted bead ridge, one smooth band (owner: uncoloured edges; our own note: lashes ragged).
k14 had skin dots between the beads and a 15.7 mm long bare strip on the ridge's upper wall (bare_edge).  Same trace as the brows
(crease watershed between the old lash paint and a ring beyond it, relief.paint_h cut), seed closed over the bead gaps first.
The white + iris never change; black beside the white is never taken away (no skin sliver between lash and eye).
Precedent for 'one smooth lash': beach_couple_wave d_lash.py (black only where the clay stands proud).   r5_lash.py IN OUT"""
import sys, json, numpy as np, cv2; from c5 import *
from scipy import ndimage as ndi; from skimage.segmentation import watershed
import r6, hmap, relief, csmooth
P=70; OUT_MM=.38
D=load(sys.argv[1]); o,M=fr("her"); q=np.load(J+"/color_r1/work/s_masks.npz"); xs,zs,P2=q["xs"],q["zs"],float(q["PPM"])
def inmask(k,Q,grow=0.):
    m=q[k]; m=ndi.binary_dilation(m,iterations=int(grow*P2)) if grow else m
    ix=np.round((Q[:,0]-xs[0])*P2).astype(int); iz=np.round((zs[0]-Q[:,2])*P2).astype(int); ok=(ix>=0)&(ix<len(xs))&(iz>=0)&(iz<len(zs)); return ok&m[np.clip(iz,0,len(zs)-1),np.clip(ix,0,len(xs)-1)]
d=dict(v=D["v"],f=D["f"],l=D["l"],protect=D["protect"],cap=np.zeros(len(D["f"]),bool),src=np.arange(len(D["f"]))); rep={}
for s,(cx,cz,half) in dict(L=(-.6,2.9,4.6),R=(9.5,5.2,3.6)).items():
    V,F,L=d["v"],d["f"],d["l"]; Q=(V[F].mean(1)-o)@M.T; A=area(V,F); N=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    box=(np.abs(Q[:,0]-cx)<half)&(np.abs(Q[:,2]-cz)<half)&(Q[:,1]<8)
    eye=box&np.isin(L,[WHITE])|(box&(L==BLACK)&inmask("iris"+s,Q)&~inmask("lash"+s,Q,.05))        # white + iris: fixed
    lash=box&(L==BLACK)&inmask("lash"+s,Q,.25)&~eye
    c=(V[F].mean(1)[lash]*A[lash,None]).sum(0)/A[lash].sum(); sk=box&(L==SKIN)&(np.linalg.norm(V[F].mean(1)-c,axis=1)<3.2); n=N[sk].sum(0); n/=np.linalg.norm(n)
    sel=np.linalg.norm(V[F].mean(1)-c,axis=1)<half*2.2; pr=hmap.Proj(V,F,c,n,M[2],half,P,sel); ok=pr.ids>=0; fid=np.maximum(pr.ids,0)
    seed=ok&lash[fid]; eyei=ok&eye[fid]; H=pr.H; other=ok&(L[fid]==BLACK)&~seed&~eyei          # brow / hair
    cr=hmap.crease(H,P,.04); cr=cv2.GaussianBlur(np.clip(np.nan_to_num(cr),0,10).astype(np.float32),(0,0),1.5)
    k=int(.22*P); yy,xx=np.mgrid[-k:k+1,-k:k+1]; disc=(xx*xx+yy*yy)<=k*k
    S=ndi.binary_fill_holes(ndi.binary_closing(seed,disc))&~eyei; core=ndi.binary_erosion(S,iterations=max(1,int(.07*P)))
    mk=np.zeros(H.shape,np.int32); mk[~ndi.binary_dilation(S,iterations=int(OUT_MM*P))|eyei|~np.isfinite(H)|ndi.binary_dilation(other,iterations=int(.3*P))]=1; mk[core]=2
    B=ndi.binary_fill_holes((watershed(cr,mk)==2)|S)&~eyei; B=(ndi.gaussian_filter(B.astype(np.float32),.07*P)>.5)&~eyei
    lb,kk=ndi.label(B); B=lb==1+int(np.argmax(ndi.sum(B,lb,range(1,kk+1))))
    a=hmap.vis(H); e=hmap.vis(cr,0,4)
    for im in (a,e): hmap.contour(im,seed,(255,120,0)); hmap.contour(im,B,(0,0,255)); hmap.contour(im,eyei,(0,200,0))
    cv2.imwrite(L5+"lash_"+s+".jpg",np.concatenate([a,e],1))
    lab_out=np.where(ndi.binary_dilation(eyei,iterations=int(.3*P)),-1,SKIN)                 # beside the white: black stays
    may=sel&~eye&((L==SKIN)|lash); a0=A[lash].sum()
    d,added=relief.paint_h(d,pr,B,np.zeros_like(H),BLACK,lab_out,may,P,t0=-9.,m_out=0.,m_in=.25,ring_mm=.5,deep=.8,out_faces=lash)
    V,F,L=d["v"],d["f"],d["l"]; Q=(V[F].mean(1)-o)@M.T; A=area(V,F); box=(np.abs(Q[:,0]-cx)<half)&(np.abs(Q[:,2]-cz)<half)&(Q[:,1]<8)
    # faces the cut could not judge (a vertex hidden behind a bead): skin whose centre projects inside the band, or wedged between black faces
    px,py,zz=pr.pix(V[F].mean(1)); inb=box&(L==SKIN)&(px>1)&(py>1)&(px<pr.W-2)&(py<pr.W-2); ii=np.flatnonzero(inb)
    Dm=ndi.minimum_filter(np.where(np.isnan(pr.D),1e9,pr.D),5); Bi=ndi.binary_erosion(B,iterations=2)
    hit=ii[(ndi.map_coordinates(Bi.astype(np.float32),[py[ii],px[ii]],order=0)>.5)&(zz[ii]<=ndi.map_coordinates(Dm,[py[ii],px[ii]],order=0)+1.0)]; L=L.copy(); L[hit]=BLACK; n1=len(hit); n2=0
    fa,fb=adj(F); near=ndi.binary_dilation(B,iterations=int(.15*P)); nr=np.zeros(len(F),bool); nr[ii]=ndi.map_coordinates(near.astype(np.float32),[py[ii],px[ii]],order=0)>.5
    for _ in range(4):
        nb=np.zeros(len(F),np.int8); np.add.at(nb,fa,L[fb]==BLACK); np.add.at(nb,fb,L[fa]==BLACK); w=nr&(L==SKIN)&(nb>=2); n2+=int(w.sum()); L[w]=BLACK
    # skin left on the bead sides that no front view sees (seen from her side): skin pieces < 0.4 mm2 inside the eye box bounded mostly by lash black
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    A=area(V,F); k=box[fa]&box[fb]&(L[fa]==SKIN)&(L[fb]==SKIN); nc,cc=connected_components(coo_matrix((np.ones(k.sum()),(fa[k],fb[k])),shape=(len(F),)*2),directed=False); ar=np.bincount(cc,A*(box&(L==SKIN)),nc)
    EL=np.linalg.norm(V[F[:,[0,1,2]]]-V[F[:,[1,2,0]]],axis=2).mean(1); bl=np.zeros(nc); tot=np.zeros(nc)
    for x,y in((fa,fb),(fb,fa)):
        e=(L[x]==SKIN)&box[x]&(L[y]!=SKIN); np.add.at(tot,cc[x[e]],EL[x[e]]); e&=(L[y]==BLACK); np.add.at(bl,cc[x[e]],EL[x[e]])
    isl=box&(L==SKIN)&(ar[cc]<.4)&(ar[cc]>0)&(bl[cc]>.6*np.maximum(tot[cc],1e-9)); n3=int(isl.sum()); a3=float(A[isl].sum()); L[isl]=BLACK
    d["l"]=L; print("  skin islands on the beads -> black",n3,"faces %.2f mm2"%a3)
    rep[s]=dict(hidden_faces=n1,wedged_faces=n2,img_mm2_old=round(seed.sum()/P**2,2),img_mm2_new=round(B.sum()/P**2,2),faces_added=int(added)); print(s,rep[s])
par=d["src"]; out={k:(v[par] if k not in("v","f","l","protect") and len(v)==len(D["f"]) else v) for k,v in D.items()}; out.update(v=d["v"],f=d["f"],l=d["l"],protect=d["protect"])
save(sys.argv[2],out); print("faces",len(D["f"]),"->",len(d["f"]),"open/nonmanifold",edges(d["f"])); json.dump(rep,open(W5+"lash.json","w"),indent=1)
