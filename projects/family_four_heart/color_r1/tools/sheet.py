"""lit sheet of a label npz.  sheet.py IN.npz OUT.jpg [faces]"""
import sys, numpy as np; from common import *; import rv
z=np.load(sys.argv[1]); lk=rv.Look(z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int),H); o=[]
s=lambda t,c,h,y,e=0,px=900: o.append(rv.label(lk.shot(np.array(c,float),h,y,e,px,mode="lit")[0],t))
if len(sys.argv)>3:
    for y in (0,-35,35,-70,70):
        for n,c in HD.items(): s(f"{n} {y}",c,18,y)
    g=rv.grid(o,4)
else:
    for t,y in (("front",0),("right",90),("back",180),("left",270)): s(t,(0,0,75),80,y)
    for n,c in HD.items(): s(n,c,18,0)
    s("bag",(17,-15,62),16,0); s("shoes L",(-25,-10,9),18,0,20); s("shoes R",(25,-10,9),18,0,20); s("back mid",(5,5,80),34,180); 
    g=rv.grid(o,4)
g.convert("RGB").save(sys.argv[2],quality=90)
