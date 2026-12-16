"""per face: clay / texture / paint at the eyes.  eyezoom.py IN.npz OUT.jpg [half]"""
import sys, numpy as np
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work"]
import rv
H=["#E6BAA8","#141416","#F4F4F2","#8C979D","#8D4931"]
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); h=float(sys.argv[3]) if len(sys.argv)>3 else 10
g=rv.Look(V,F,np.zeros(len(F),int),["#C8C8C8"]); lk=rv.Look(V,F,z["l"].astype(int),H); o=[]
for n,c in (("left",(-24.8,-17,128.7)),("dad",(1.8,-20,123.2)),("right",(28.7,-18,127.5))):
    c=np.array(c,float)
    o.append(rv.label(g.shot(c,h,0,0,1100,mode="lit")[0],n+" clay")); o.append(rv.label(rv.tex_shot(lk,z["frgb"].astype(float),c,h,0,0,1100)[0],n+" texture")); o.append(rv.label(lk.shot(c,h,0,0,1100,mode="lit")[0],n+" paint"))
rv.grid(o,3).convert("RGB").save(sys.argv[2],quality=90)
