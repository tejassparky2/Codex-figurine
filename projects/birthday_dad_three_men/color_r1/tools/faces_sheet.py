import sys, numpy as np
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work"]
import rv
z=np.load(sys.argv[1]); lk=rv.Look(z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int),["#E6BAA8","#141416","#F4F4F2","#8C979D","#8D4931"])
rv.grid([lk.shot(np.array(c,float),17,y,0,1100,mode="lit")[0] for y in (0,-35,35) for c in ((-25,-8,129),(1.8,-10,123),(28.5,-8,130))],3).convert("RGB").save(sys.argv[2],quality=92)
