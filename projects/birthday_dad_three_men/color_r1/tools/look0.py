"""texture + grey clay views of the raw mesh.  look0.py OUT.jpg"""
import sys, numpy as np, json
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work"]
import rv
z=np.load(R+"/projects/birthday_dad_three_men/intake/mesh.npz"); print({k:z[k].shape for k in z.files}, z["v"].min(0), z["v"].max(0))
v=z["v"].astype(float); f=z["f"].astype(np.int64); lk=rv.Look(v,f,np.zeros(len(f),int),["#C8C8C8"]); o=[]
for t,c,h,y,e in (("front",(0,0,75),160,0,0),("right",(0,0,75),160,90,0),("back",(0,0,75),160,180,0),("left",(0,0,75),160,270,0),
  ("head L",(-27,0,122),52,0,0),("head dad",(2,0,117),52,0,0),("head R",(30,0,122),52,0,0),("hands",(5,-5,80),60,0,0)):
    o.append(rv.label(lk.shot(np.array(c,float),h,y,e,900,mode="lit")[0],t))
rv.grid(o,4).convert("RGB").save(sys.argv[1],quality=90)
