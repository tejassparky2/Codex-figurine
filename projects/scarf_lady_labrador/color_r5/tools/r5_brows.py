"""r5 step 1: BROWS = the whole sculpted pad (owner 2026-12-20 "eyebrows not following clay sculp").
PROVEN tool: couple_gown_sherwani/color_r8/s_brows2.py (trace: plateau above a thin-plate base, outline on the foot crease by watershed;
cut: relief.paint_h so the foot ring follows the walls), then the cgr r1j finish: csmooth.smooth_line on the brow chain.
The r4 designed brow (brow_shape.py) is only the SEED that says which pad; it goes back to skin outside the pad.
r5_brows.py IN OUT [--sig .3]"""
import sys, json, numpy as np; from c5 import *
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
import s_brows2 as SB, r6, csmooth
SB.PPM=60
from scipy import ndimage as ndi; from skimage.segmentation import watershed; import cv2, hmap
OUT_MM=float(sys.argv[sys.argv.index("--out")+1]) if "--out" in sys.argv else .9
def trace(pr,Lim,near_img,prot_img,dbg):
    """whole pad = watershed on the crease map between the old brow paint (inside marker) and a ring OUT_MM beyond it (outside marker):
    the outline lands on the concave crease at the pad's foot (s_brows2's own ring / relief picks failed here: the foot ring is open at
    the tail, and the right pad is only ~0.03 mm above the thin-plate base)."""
    P=SB.PPM; H=pr.H; seed0=(Lim==BLACK)&near_img&~prot_img
    Mk=ndi.binary_dilation(seed0,iterations=int(1.0*P))&np.isfinite(H)&~prot_img; blk=ndi.binary_dilation((Lim==BLACK)&np.isfinite(H),iterations=int(.3*P))
    base=hmap.biharm(H,(Mk|blk)&np.isfinite(H)); rel=H-base; core=ndi.binary_erosion(seed0,iterations=int(.12*P)); pl=float(np.nanpercentile(rel[core],60))
    hair=(Lim==BLACK)&~ndi.binary_dilation(seed0,iterations=int(.3*P))&~prot_img; hair=ndi.binary_dilation(hair,iterations=int(.15*P))
    cr=hmap.crease(H,P,.04); cr=cv2.GaussianBlur(np.clip(np.nan_to_num(cr),0,10).astype(np.float32),(0,0),1.5)
    mk=np.zeros(H.shape,np.int32); mk[~ndi.binary_dilation(seed0,iterations=int(OUT_MM*P))|prot_img|~np.isfinite(H)|hair]=1; mk[core]=2
    B=ndi.binary_fill_holes(watershed(cr,mk)==2); lb,k=ndi.label(B); B=lb==1+int(np.argmax(ndi.sum(B,lb,range(1,k+1))))
    yy,xx=np.mgrid[-17:18,-17:18]; B=ndi.binary_opening(B,(xx*xx+yy*yy)<=(.28*P)**2); lb,k=ndi.label(B); B=lb==1+int(np.argmax(ndi.sum(B,lb,range(1,k+1))))
    B=(ndi.gaussian_filter(B.astype(np.float32),.1*P)>.5)&~prot_img
    a=hmap.vis(H); b=hmap.vis(rel,-.1,max(pl,.3)*1.3); e=hmap.vis(cr,0,4)
    for im in (a,b,e): hmap.contour(im,seed0,(255,120,0)); hmap.contour(im,B,(0,0,255)); hmap.contour(im,hair,(0,200,0))
    cv2.imwrite(dbg,np.concatenate([a,b,e],1)); np.save(dbg[:-4]+"_B.npy",B)
    return B,base,hair,pl,dict(method="crease watershed",plateau_mm=round(pl,3),area_mm2=round(float(B.sum())/P**2,2),old_area_mm2=round(float(seed0.sum())/P**2,2))
SB.trace=trace; SB.T0_FRAC=0; _ph=SB.relief.paint_h
def paint_h(*a,**k): k["t0"]=-9.; k["m_out"]=0.; return _ph(*a,**k)     # outline = the traced crease line itself (pads are 0.03-0.3 mm low: no steep wall)
SB.relief.paint_h=paint_h
SIG=float(sys.argv[sys.argv.index("--sig")+1]) if "--sig" in sys.argv else .3
D=load(sys.argv[1]); V,F,L=D["v"],D["f"],D["l"]; o,M=fr("her"); Q=hf(D); A=area(V,F)
BOX=dict(L=((-4.9,4.9),(4.5,6.7),5.2,6.5),R=((6.8,11.4),(6.1,8.7),3.4,5.0))   # head frame x, z ranges; seed ball r; half view
front=(Q[:,1]<6)
a,b=adj(F); spec={}; unp=np.zeros(len(F),bool)
for s,((x0,x1),(z0,z1),rb,half) in BOX.items():
    m=front&(L==BLACK)&(Q[:,0]>x0)&(Q[:,0]<x1)&(Q[:,2]>z0)&(Q[:,2]<z1)&D["protect"]
    c=(Q[m]*A[m,None]).sum(0)/A[m].sum(); print(s,"seed brow %.2f mm2, centre (head frame)"%A[m].sum(),c.round(2))
    near=np.linalg.norm(Q-c,axis=1)<rb+1.5; from scipy.spatial import cKDTree
    i=np.flatnonzero(near&D["protect"]); d,_=cKDTree(Q[m]).query(Q[i]); e=np.flatnonzero(near&D["protect"]&np.isin(L,[BLACK,WHITE])&~m); de,_=cKDTree(Q[e]).query(Q[i]); unp[i[(d<.8)&(de>.45)&(d<de)]]=True
    spec[s]=("her",tuple(c@M+o),rb,half)
prot0=D["protect"].copy(); D["protect"]=prot0&~unp; print("unprotected (old designed brow)",unp.sum(),"faces")
d=dict(v=V,f=F,l=L,protect=D["protect"],cap=np.zeros(len(F),bool),src=np.arange(len(F)))
rep={}
for s in "LR":
    d,rep[s]=SB.run(d,"her_"+s,spec[s],L5+"brow2_"+s+".jpg")
    if SIG>0:
        V,F,L=d["v"],d["f"],d["l"]; cen=V[F].mean(1); c=np.array(spec[s][1]); fixed=r6.design_fixed(V,F,d["protect"],.4,cen)
        may=r6.ball(V,F,c,spec[s][2]+1.2,cen)&~fixed&np.isin(L,[SKIN,BLACK])
        d,ci=csmooth.smooth_line(d,may,SKIN,BLACK,sigma=SIG,band=.45,min_len=1.0,select=csmooth.near_anchors([c],tol=spec[s][2]+.5,min_len=1.0),fixed=fixed|d["cap"],name="her_"+s,artefact=.05)
        rep[s]["csmooth"]={k:v for k,v in ci.items() if k!="chains"}
par=d["src"]; out={k:(v[par] if k not in("v","f","l","protect") and len(v)==len(prot0) else v) for k,v in D.items()}
out.update(v=d["v"],f=d["f"],l=d["l"],protect=d["protect"])
if "parent" in D: out["parent"]=D["parent"][par]
save(sys.argv[2],out); print("faces",len(F),"->",len(d["f"]),"open/nonmanifold edges",edges(d["f"])); json.dump(rep,open(W5+"brows.json","w"),indent=1,default=float)
