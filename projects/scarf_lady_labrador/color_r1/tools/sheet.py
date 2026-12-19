"""lit sheet of the whole couple + details: sheet.py IN.npz OUT.jpg"""
import sys, numpy as np; from common import *; import rv
z=np.load(sys.argv[1]); lk=rv.Look(z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int),H); o=[]
s=lambda t,c,h,y,e=0,px=800: o.append(rv.label(lk.shot(np.array(c,float),h,y,e,px,mode="lit")[0],t))
for t,y in (("front",0),("right",90),("back",180),("left",270)): s(t,(0,0,65),68,y)
for y in (20,-30,70,-80): s(f"her {y}",(-5,-8,80),20,y)
for y in (14,-35,60,180): s(f"his {y}",(20,0,102),24,y)
s("hem",(18,-6,42),16,0); s("hem r",(20,0,42),18,-90); s("hem back",(15,0,42),20,180); s("waist",(-8,-10,48),14,30)
s("watch",(28,-5,50),9,-50); s("joined",(26,-9,45),9,0); s("collar",(15,-6,72),13,0); s("under",(4,0,45),30,0,-50)
rv.grid(o,4).convert("RGB").save(sys.argv[2],quality=90)
