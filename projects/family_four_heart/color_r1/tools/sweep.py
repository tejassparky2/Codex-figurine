"""close sweep of the heads' hair edges: sweep.py IN OUTPREFIX half"""
import sys, numpy as np; from common import *; import rv
H[1]="#3A3A44"; z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); lk=rv.Look(V,F,z["l"].astype(int),H); g=rv.Look(V,F,np.zeros(len(F),int),["#C8C8C8"])
for n,c in HD.items():
    o=[]
    for y,e in ((0,0),(0,35),(-45,10),(45,10),(-90,0),(90,0),(135,0),(-135,0)):
        cc=np.array(c,float)+[0,0,3]; o+=[rv.label(lk.shot(cc,15,y,e,900,mode="lit")[0],f"{n} {y} {e}"),g.shot(cc,15,y,e,900,mode="lit")[0]]
    rv.grid(o,4).convert("RGB").save(sys.argv[2]+f"_{n}.jpg",quality=88)
