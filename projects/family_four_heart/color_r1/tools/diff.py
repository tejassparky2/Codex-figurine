"""show what changed (magenta = became black, green = became skin).  diff.py A B OUT"""
import sys, numpy as np; from common import *; import rv
a=np.load(sys.argv[1]); b=np.load(sys.argv[2]); L=b["l"].astype(int).copy(); la=a["l"].astype(int); la=la[b["parent"]] if len(la)!=len(L) and "parent" in b.files else la
if len(la)==len(L): ch=la!=L; L=np.where(ch&(L==1),11,np.where(ch&(L==0),12,L))
lk=rv.Look(b["v"].astype(float),b["f"].astype(np.int64),L,H+["#FF00FF","#00E000"]); o=[]
for n,c in HD.items():
    for y,e in ((0,0),(-40,10),(40,10),(0,35)): o.append(rv.label(lk.shot(np.array(c,float)+[0,0,3],16,y,e,800,mode="lit")[0],f"{n} {y} {e}"))
rv.grid(o,4).convert("RGB").save(sys.argv[3],quality=88)
