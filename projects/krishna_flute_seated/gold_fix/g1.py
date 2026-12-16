import sys,numpy as np
sys.path[:0]=["../saint_serpent_throne/color_v3/work","../saint_serpent_throne/color_v3/work/tools","../../scripts"]
import rv
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
def load(p="ready2/krishna_r2_soled.npz"):
    z=np.load(p); return z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int)
def adj(F):
    e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); o=np.lexsort((e[:,1],e[:,0])); e=e[o]; fi=fi[o]; s=(e[1:]==e[:-1]).all(1); return fi[:-1][s],fi[1:][s],np.c_[e[:-1][s]]
def comps(V,F,L,lab):
    a,b,e=adj(F); m=(L[a]==lab)&(L[b]==lab); n,c=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(F),)*2),directed=False); return c,a,b,np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1)
if __name__=="__main__":
    V,F,L=load(); ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; cen=V[F].mean(1)
    for lab,nm in ((3,"GOLD"),(4,"YELLOW")):
        c,a,b,ln=comps(V,F,L,lab); ids,cnt=np.unique(c[L==lab],return_counts=True); rows=[]
        for k in ids[cnt>3]:
            i=np.flatnonzero(c==k); A=ar[i].sum()
            if A<0.15: continue
            q=((c[a]==k)&(L[b]!=lab)); q2=((c[b]==k)&(L[a]!=lab)); nb=np.bincount(np.r_[L[b[q]],L[a[q2]]],np.r_[ln[q],ln[q2]],minlength=6); rows.append((A,np.average(cen[i],axis=0,weights=ar[i]),np.ptp(cen[i],axis=0),nb/nb.sum()))
        rows.sort(key=lambda r:-r[0]); print(nm,len(rows),"pieces")
        for r in rows[:60]: print(f"{r[0]:8.1f} mm2 at",r[1].round(1),"size",r[2].round(1),"touches sk/bk/wh/go/ye/gr",(r[3]*100).round().astype(int))
    rv.GREY=7; lk=rv.Look(V,F,L,["#E6BAA8","#141416","#F4F4F2","#8A5A00","#FFE24A","#00B51B","#FF00FF","#B9B9B9"])
    S=[((0,-44,30),16,0),((0,-44,46),16,0),((22,-40,25),16,0),((-14,-44,12),14,0),((-30,-40,18),18,0),((-40,-10,25),24,-90),((40,-10,25),24,90),((0,40,25),34,180),((0,30,60),30,180)]
    rv.grid([rv.label(lk.shot(np.array(p,float),h,y,0,620,mode="lit")[0],f"{p} yaw {y}") for p,h,y in S],3).save("gold_fix/before.jpg",quality=90)
