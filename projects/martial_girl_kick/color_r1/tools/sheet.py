"""lit sheet: sheet.py IN.npz OUT.jpg"""
import sys, numpy as np; from common import *; import rv
z=np.load(sys.argv[1]); lk=rv.Look(z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int),H); o=[]
s=lambda t,c,h,y,e=0,px=800: o.append(rv.label(lk.shot(np.array(c,float),h,y,e,px,mode="lit")[0],t))
for t,y in (("front",0),("right",90),("back",180),("left",270)): s(t,(0,0,75),82,y)
c=(-36,-12,105)
for y in (0,-35,35,-90): s(f"head {y}",c,40,y)
s("belt",(28,-8,60),24,0); s("belt side",(28,0,60),30,60); s("hand up",(6,4,120),20,0); s("hand up back",(6,4,120),20,200)
s("foot up",(70,0,118),20,0); s("foot up back",(70,0,118),22,180); s("hand floor",(-38,-10,12),22,0,15); s("foot floor",(50,0,14),24,0,10)
rv.grid(o,4).convert("RGB").save(sys.argv[2],quality=90)
