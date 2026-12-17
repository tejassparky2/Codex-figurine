"""nose stud (owner 2026-12-17 "Add that nose piercing"): raised white dome on her left nostril, place read from the art.  n_stud.py IN OUT (head frame)"""
import sys, numpy as np; from common import *; from hf import o,M
from qa_az import render as RD; from pipeline.conforming_cut import split
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); rgb=z["frgb"]; prot=z["protect"].copy()
# art pixel (516,406) -> world front x,z by the ear stud and the wristband -> ray along +y
E=RD.EmbreeIds(V,F); p0=np.array([7.1,-60,-11.35]); d=np.array([0,1.,0]);      # the art ray (world x -14.8, z 98.6) falls in the crease; moved 1 mm onto the nostril wing
i,t=E.cast(p0[None],d[None]); c=p0+d*t[0]; print("stud at head frame",c.round(2),"world",(c@M+o).round(1))
nv=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); C=V[F].mean(1); k=np.linalg.norm(C-c,axis=1)<1.; n=nv[k].sum(0); n/=np.linalg.norm(n); print("normal",n.round(2))
R_=.75; H_=.75
rad=lambda P:np.linalg.norm((P-c)-((P-c)@n)[:,None]*n,axis=1)
for r in (R_,R_,.7,.6,.48,.34,.2):
    s=np.full(len(V),np.nan); m=(np.linalg.norm(V-c,axis=1)<2.2)&(((V-c)@n)>-1.2); s[m]=r-rad(V[m]); V,F,(L,rgb,prot),*_=split(V,F,s,[L,rgb,prot])
m=np.flatnonzero((np.linalg.norm(V-c,axis=1)<1.6)&(((V-c)@n)>-1.2)); r=rad(V[m]); q=m[r<R_-1e-4]; r=rad(V[q]); h=(V[q]-c)@n; V[q]+=n*(H_*(1-(r/R_)**2)**.85)[:,None]
C=V[F].mean(1); g=(np.linalg.norm(C-c,axis=1)<1.7)&(((C-c)@n)>-1.2)&(rad(C)<R_-.01); L[g]=2; prot[np.linalg.norm(C-c,axis=1)<1.6]=True; A=np.linalg.norm(np.cross(V[F[g,1]]-V[F[g,0]],V[F[g,2]]-V[F[g,0]]),axis=1).sum()/2; print("stud mm2",A.round(2),"faces",g.sum())
np.savez(sys.argv[2],v=V,f=F.astype(np.int32),l=L,frgb=rgb,protect=prot,parent=np.arange(len(F))); np.save(W+"stud.npy",c)
