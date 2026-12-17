"""body leaks found on the leak sheets 2026-12-17 -> b1.npz (labels of gold_fix/k1: 0 skin 1 black 2 white 3 gold 4 yellow 5 green)"""
import sys; sys.path.insert(0,"leak"); from comp import *
V,F,L=load("gold_fix/k1.npz"); L0=L.copy(); a,b=adj(V,F); A=area(V,F); C=V[F].mean(1); x,y,h=C.T
def piece(lab,p,new,r=3):
    c=comps(len(F),a,b,L0==lab); ids=np.unique(c[(L0==lab)]); ar=np.bincount(c,A*(L0==lab)); ids=ids[(ar[ids]>.04)&(ar[ids]<60)]; best=min(ids,key=lambda q:np.linalg.norm((C[c==q].min(0)+C[c==q].max(0))/2-p)); i=c==best; print(lab,"->",new,ar[best].round(2),((C[i].min(0)+C[i].max(0))/2).round(1)); L[i]=new
piece(5,(-20.9,6.9,49.6),3); piece(5,(20.9,7.1,42.3),3); piece(5,(-17.5,3.1,58.6),3); piece(5,(-19.7,4.8,35.1),4)      # armbands inside, beads, knee
piece(1,(-2,-1.8,68.5),0); piece(0,(13.6,23.7,60.4),5); piece(0,(10.2,22.6,64.3),5); piece(0,(10.8,-2.2,28.7),4); piece(3,(49,-11.6,0),5); piece(3,(-12.6,7.4,69.4),1); piece(4,(-6,-2.2,32.3),5)
# belt = part of the dhoti (yellow) all round; the stole strip on his left stays green
back=(L==5)&(h<33.9)&(h>22)&(y>2)&(x<12.9)&(x>-25); left=(L==5)&(h>32.5)&(h<35.75)&(y>0)&(y>4)&(y<14.3)&(x>9)
for nm,m in (("back",back),("left",left)):
    c=comps(len(F),a,b,m); ar=np.bincount(c,A*m); 
    for q in np.argsort(-ar)[:6]:
        if ar[q]>.3: i=c==q; print(nm,ar[q].round(1),C[i].min(0).round(1),C[i].max(0).round(1))
    L[m]=4
print("changed mm2",A[L!=L0].sum().round(1)); z=np.load("gold_fix/k1.npz"); np.savez("leak/b1.npz",v=V,f=F.astype(np.int32),l=L.astype(np.int16),cap=np.arange(len(F),dtype=np.int32),protect=np.isin(L,(1,2))|(h>78))
