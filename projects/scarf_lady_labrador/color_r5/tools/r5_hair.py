"""r5 step 4: HAIRLINE, temples, ear lock on the clay (owner: "leaks, uncoloured edges").  clay_snap.py refuses the skin|black pair on this head
("the clay has no clear line": on a valley 29 -> 55 %), and the r2/r4 hairline was a DRAWN line.  So the same trace that fixed brows and lashes, per view:
  crease map of the sculpt (hmap.crease) -> watershed between the settled hair (deeper than BAND inside the paint, + the middle line of every lock
  wider than 0.5 mm) and the settled skin -> the edge lands on the foot crease of the hair mass where the clay has one and stays put where it has none;
  thin black spikes and skin flecks inside the band go to whichever side floods them -> smoothed outline -> conforming cut (hmap.Proj.apply).
Only skin / black faces that FACE the view and are not protected (eyes, brows, lashes) change.  Views cover the top (from above: she looks down), both
temples, the ear side and the front.   r5_hair.py IN OUT"""
import sys, json, numpy as np, cv2; from c5 import *
from scipy import ndimage as ndi; from skimage.segmentation import watershed; from skimage.morphology import skeletonize
import r6, hmap
P=40; BAND=float(sys.argv[sys.argv.index("--band")+1]) if "--band" in sys.argv else .55
D=load(sys.argv[1]); o,M=fr("her")
VIEWS=[("top",(2,-2,14),(0,-.75,.66),9.5),("front",(2,-1,9),(0,-1,.1),12.),("sideR",(-9,2,5),(-.75,-.6,.2),9.5),("earR",(-11,6,1),(-.95,-.25,.1),8.),("sideL",(11,3,9),(.72,-.62,.3),9.),("top2",(2,0,15),(0,-.4,.92),10.)]
d=dict(v=D["v"],f=D["f"],l=D["l"],protect=D["protect"],src=np.arange(len(D["f"]))); rep={}
for name,ch,nh,half in VIEWS:
    V,F,L=d["v"],d["f"],d["l"]; c=np.array(ch,float)@M+o; n=np.array(nh,float)@M; n/=np.linalg.norm(n); cen=V[F].mean(1); A=area(V,F)
    sel=np.linalg.norm(cen-c,axis=1)<half*2.2; pr=hmap.Proj(V,F,c,n,M[2] if abs(n@M[2])<.9 else -M[1],half,P,sel); ok=pr.ids>=0; fid=np.maximum(pr.ids,0)
    Nf=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); Nf/=np.maximum(np.linalg.norm(Nf,axis=1),1e-12)[:,None]
    Lim=np.where(ok,L[fid],-1); prot=ok&d["protect"][fid]; facing=ok&((Nf[fid]@n)>.6); H=pr.H
    hair=(Lim==BLACK)&~prot; skin=(Lim==SKIN)&~prot; k=int(BAND*P)
    U=ndi.binary_dilation(hair,iterations=k)&ndi.binary_dilation(skin,iterations=k)&facing&(hair|skin)
    U&=ndi.binary_erosion(np.isfinite(H),iterations=3)
    cr=hmap.crease(H,P,.04); cr=cv2.GaussianBlur(np.clip(np.nan_to_num(cr),0,10).astype(np.float32),(0,0),1.2)
    dt=ndi.distance_transform_edt(hair); sk=skeletonize(hair)&(dt>.25*P)                       # middle line of locks wider than 0.5 mm
    mk=np.zeros(H.shape,np.int32); mk[~U]=3; mk[hair&~U]=2; mk[skin&~U]=1; mk[sk&U]=2
    ws=watershed(cr,mk); new=np.where(U,ws==2,hair); new=ndi.gaussian_filter(new.astype(np.float32),.09*P)>.5; new=np.where(U,new,hair)
    chg=U&(new!=hair); sdf=hmap.sdf_of(new,P,1.0)
    vis=np.zeros(len(F),bool); vis[np.unique(pr.ids[ndi.binary_dilation(U,iterations=3)&ok])]=True
    allow=vis&~d["protect"]&np.isin(L,[SKIN,BLACK])&((Nf@n)>.3)
    V2,F2,(L2,p2,s2),inside,valid=pr.apply(V,F,sdf,[L,d["protect"],d["src"]],allow,tol=.15)
    # only faces whose centre projects into the undecided band change
    c2=V2[F2].mean(1); px,py,zz=pr.pix(c2[valid]); Dm=ndi.minimum_filter(np.where(np.isnan(pr.D),1e9,pr.D),3); inU=(zz<=ndi.map_coordinates(Dm,[np.clip(py,0,pr.W-1),np.clip(px,0,pr.W-1)],order=0)+.25)&(ndi.map_coordinates(ndi.binary_dilation(U,iterations=1).astype(np.float32),[np.clip(py,0,pr.W-1),np.clip(px,0,pr.W-1)],order=0)>.5)
    vi=np.flatnonzero(valid)[inU]; L2=L2.copy(); a2=area(V2,F2); to_h=vi[inside[vi]&(L2[vi]==SKIN)]; to_s=vi[~inside[vi]&(L2[vi]==BLACK)]; 
    from scipy.spatial import cKDTree                                  # guard: nothing changes further than the band from the colour it joins (stray cut slivers)
    for nm_,lab in (("h",BLACK),("s",SKIN)):
        w=to_h if nm_=="h" else to_s; ref=cen[sel&(L==lab)]
        if len(w) and len(ref): dd,_=cKDTree(ref).query(c2[w]); w=w[dd<BAND+.2]
        if nm_=="h": to_h=w
        else: to_s=w
    L2[to_h]=BLACK; L2[to_s]=SKIN
    rep[name]=dict(band_mm2=round(U.sum()/P**2,1),img_changed_mm2=round(chg.sum()/P**2,2),skin_to_hair_mm2=round(float(a2[to_h].sum()),2),hair_to_skin_mm2=round(float(a2[to_s].sum()),2),faces=len(F2)); print(name,rep[name],flush=True)
    a=hmap.vis(H); e=hmap.vis(cr,0,4)
    for im in (a,e): hmap.contour(im,hair,(255,120,0)); hmap.contour(im,new,(0,0,255)); hmap.contour(im,prot,(0,200,0))
    cv2.imwrite(L5+"hair_"+name+".jpg",np.concatenate([a,e],1)); d=dict(v=V2,f=F2,l=L2,protect=p2,src=s2)
par=d["src"]; out={k:(v[par] if k not in("v","f","l","protect") and len(v)==len(D["f"]) else v) for k,v in D.items()}; out.update(v=d["v"],f=d["f"],l=d["l"],protect=d["protect"])
save(sys.argv[2],out); print("faces",len(D["f"]),"->",len(d["f"]),"open/nonmanifold",edges(d["f"])); json.dump(rep,open(W5+"hair.json","w"),indent=1)
