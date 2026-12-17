"""q4_cheek.py IN OUT : owner rule 2026-12-18: sculpted sideburn strands on her right cheek that are painted skin -> smoothed (faces the groom)."""
import sys, math; sys.path[:0]=["scripts","scripts/auto","."]; import numpy as np, quick_render as Q; from clay_smooth import smooth_along
z=np.load(sys.argv[1]); o={k:z[k] for k in z.files}; V=z["v"].astype(float); F=z["f"].astype(np.int64); S=Q.Studio(V,F,z["l"],["#808080"]*8); S.shot(180,[2,30,-14,10,74,100],900,900,margin=.04); t,tg=S.last; c=S.c.astype(float)
R=np.diag([-1.,-1,1]); e=math.radians(7); d=np.array([0,math.cos(e),-math.sin(e)]); X=(V-c)@R.T; eye=tg-d*1400
def pick(x,y):
    r=d+np.array([1,0,0])*(x-450)/450*t+np.cross([1,0,0],d)*(450-y)/450*t; r/=np.linalg.norm(r); w=X-eye; s=w@r; h=np.linalg.norm(w-s[:,None]*r,axis=1); i=np.flatnonzero(h<.12); return V[i[s[i].argmin()]]
P=[pick(*p) for p in ((556,352),(540,395),(525,440),(508,485))]; A=[pick(*p) for p in ((470,432),(500,425),(530,412))]; print(np.round(P,2).tolist(),np.round(A,2).tolist())
N=V
for l in (P,A): N=smooth_along(N,F,l,1.3,.9,5.)
L=z["l"]; hair=np.unique(F[L==1]); m=np.linalg.norm(N-V,axis=1); N[hair]=V[hair]; print("max move",m.max().round(3)); o["v"]=N.astype(z["v"].dtype); np.savez(sys.argv[2],**o)
