"""g3.py : jewellery = gold, dhoti + its borders = yellow (as the approved art); then smooth cut edges, face + black locked."""
import sys; sys.argv=[sys.argv[0]]; exec(open("gold_fix/g1.py",encoding="utf8").read().split('if __name__')[0])
sys.path[:0]=["../../scripts/qa","../../scripts/auto","../..","../saint_serpent_throne/color_v3/work/edge"]
from scipy.spatial import cKDTree
V,F,L0=load(); L=L0.copy(); cen=V[F].mean(1); ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; seg=np.load("gold_fix/seg.npy"); box=seg>=0
A=np.bincount(np.where(box,seg,0),ar*box); big=np.flatnonzero(A>0.8); dec=np.full(len(F),-1)
for k in big:
    i=np.flatnonzero(seg==k); c=np.average(cen[i],axis=0,weights=ar[i]); e=np.ptp(cen[i],axis=0); g=ar[i][L0[i]==3].sum()/A[k]; a=A[k]
    if 11.5<=a<=26 and e.max()<=3.75: t=3                                                    # big beads
    elif 0.8<=a<=4.3 and e.max()<=2.5 and c[2]>27.5 and -6.4-(c[2]>38)*1.8<c[0]<7.6 and c[1]<-2.4: t=3       # small chain
    elif c[2]<20 and abs(c[0]-2)<1.6 and c[1]<-5.2 and g>0.4: t=3                             # pendant
    elif k in (225864,1169131): t=0                                                            # flat skin between the necklaces
    elif g>0.9 and c[2]>30: t=3                                                                # flute, bracelets, upper beads
    else: t=4
    dec[i]=t
un=box&(dec<0); ok=dec>=0; dec[un]=dec[np.flatnonzero(ok)[cKDTree(cen[ok]).query(cen[un])[1]]]; L[box]=dec[box]
c,a,b,ln=comps(V,F,L0,3)
for p in ((-16.1,-24.5,14.4),(3,32.6,24.3),(-14.3,29.4,24.7),(8.7,-10.1,19.1),(26.2,-16.9,25.2),(-18,25.5,26.1)):
    ids=np.unique(c[L0==3]); best=min((k for k in ids if (c==k).sum()>3), key=lambda k: np.linalg.norm(np.average(cen[c==k],axis=0,weights=ar[c==k])-p)); i=(c==best); print("-> yellow",p,ar[i].sum().round(1)); L[i]=4
# small stray islands of any body colour take the colour round them
for lab in (0,3,4,5):
    c,a,b,ln=comps(V,F,L,lab); n=np.bincount(c[L==lab],ar[L==lab],minlength=c.max()+1)
    for k in np.flatnonzero((n>0)&(n<(1.2 if lab!=5 else 12))):
        i=np.flatnonzero(c==k); m=cen[i].mean(0)
        if m[2]>78 or m[2]<0.3: continue
        q=(c[a]==k)&(L[b]!=lab); q2=(c[b]==k)&(L[a]!=lab); nb=np.bincount(np.r_[L[b[q]],L[a[q2]]],np.r_[ln[q],ln[q2]],minlength=6); t=int(nb.argmax())
        if lab==5 and nb[4]<0.6*nb.sum(): continue
        if n[k]>0.3: print("island",lab,"->",t,n[k].round(2),m.round(1))
        L[i]=t
z=np.load("ready2/krishna_r2_soled.npz"); np.savez("gold_fix/k0.npz",v=V,f=F,l=L,cap=z["cap"],protect=z["protect"])
print("changed mm2",ar[L!=L0].sum().round(1)); 
import clay_snap as CS, edge_cut as EC; import e5
free=(L!=1)&(L!=2)&(cen[:,2]<78)&(cen[:,2]>0.4); pairs={(0,3),(0,4),(0,5),(3,4),(3,5),(4,5)}
Ls,_=CS.snap_region(V,F,L,free,reach=0.6,sigma=0.15,k0=0.4,stay=0.8,mu=0.2,pairs=pairs,min_valley=0.0,min_gain=-1,skeleton=0.7); Ls=e5.keep_where_clay(V,F,L,Ls,free)
par=np.arange(len(F)); V2,F2,L2=V,F,Ls
for s,dr in ((0.35,0.25),(0.25,0.12)):
    fr=free[par]&(L2!=1)&(L2!=2); V2,F2,L2,p=EC.cut_region(V2,F2,L2,fr,sigma=s,drift=dr,band=0.8,crease_deg=181.0,valley_k0=0,pairs=pairs); par=par[p]
np.savez("gold_fix/k1.npz",v=V2,f=F2,l=L2,parent=par,cap=z["cap"][par]); print("faces",len(F),"->",len(F2))
