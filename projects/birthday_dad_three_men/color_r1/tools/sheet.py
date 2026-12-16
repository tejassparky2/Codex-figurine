"""lit sheet of a label npz: 4 sides + 3 heads + hands + feet.  sheet.py IN.npz OUT.jpg [faces]"""
import sys, numpy as np
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work"]
import rv
H=["#E6BAA8","#141416","#F4F4F2","#8C979D","#8D4931"]
z=np.load(sys.argv[1]); lk=rv.Look(z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int),H); o=[]
HD=[("left",(-25,-8,128)),("dad",(2,-10,122)),("right",(28,-8,130))]
if len(sys.argv)>3:
    for n,c in HD:
        for y in (0,-35,35,-70,70): o.append(rv.label(lk.shot(np.array(c,float),19,y,0,900,mode="lit")[0],f"{n} {y}"))
    g=rv.grid(o,5)
else:
    for t,c,h,y in (("front",(0,0,75),80,0),("right",(0,0,75),80,90),("back",(0,0,75),80,180),("left",(0,0,75),80,270)): o.append(rv.label(lk.shot(np.array(c,float),h,y,0,900,mode="lit")[0],t))
    for n,c in HD: o.append(rv.label(lk.shot(np.array(c,float),21,0,0,900,mode="lit")[0],n))
    o.append(rv.label(lk.shot(np.array((2,-8,78),float),24,0,0,900,mode="lit")[0],"hands"))
    o.append(rv.label(lk.shot(np.array((-28,-8,10),float),24,0,15,900,mode="lit")[0],"shoes L")); o.append(rv.label(lk.shot(np.array((0,0,12),float),50,180,15,900,mode="lit")[0],"shoes back"))
    o.append(rv.label(lk.shot(np.array((0,0,100),float),34,180,0,900,mode="lit")[0],"arm back")); o.append(rv.label(lk.shot(np.array((10,-5,101),float),16,0,0,900,mode="lit")[0],"shoulder hand"))
    g=rv.grid(o,4)
g.convert("RGB").save(sys.argv[2],quality=90)
