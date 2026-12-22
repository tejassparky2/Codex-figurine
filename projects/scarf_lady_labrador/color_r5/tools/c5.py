"""round 5 shared names. Reuses color_r1/tools (common, heads) and the cgs r8 brow modules (r6, hmap, relief, csmooth) without copying."""
import sys, numpy as np
R="C:/Users/tejas/Documents/figurines"; J=R+"/projects/scarf_lady_labrador"; W5=J+"/color_r5/work/"; L5=J+"/color_r5/look/"
sys.path[:0]=[J+"/color_r1/tools",R+"/projects/couple_gown_sherwani/color_r8"]
from common import *          # N, H, PAL + saint tool paths
from heads import fr
sys.path.insert(0,R+"/projects/couple_gown_sherwani/color_r8")
SKIN,BLACK,WHITE,BLUE,YELLOW,GREY,CREAM,PINK=range(8)
def load(p):
    z=np.load(p); D={k:z[k] for k in z.files}; D["v"]=D["v"].astype(float); D["f"]=D["f"].astype(np.int64); D["l"]=D["l"].astype(np.int16); D["protect"]=D["protect"].astype(bool); return D
def save(p,D):
    D=dict(D); D["f"]=D["f"].astype(np.int32); D["l"]=D["l"].astype(np.int16); np.savez(p,**D)
def area(V,F): return np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
def hf(D,who="her"):
    o,M=fr(who); return (D["v"][D["f"]].mean(1)-o)@M.T
def adj(F):
    E=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); fi=np.tile(np.arange(len(F)),3); o=np.lexsort(E.T[::-1]); E=E[o]; fi=fi[o]; s=(E[1:]==E[:-1]).all(1); return fi[:-1][s],fi[1:][s]
def edges(F):
    E=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); u,c=np.unique(E[:,0]*(F.max()+1)+E[:,1],return_counts=True); return int((c==1).sum()),int((c>2).sum())
def carry(D,par):   # per-face arrays follow a parent index after a cut
    n=len(par); out={}
    for k,v in D.items():
        out[k]=v
    return out
