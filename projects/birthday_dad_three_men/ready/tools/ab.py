import sys,numpy as np
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work"]
import rv
H=["#E6BAA8","#303036","#F4F4F2","#8C979D","#8D4931"]; o=[]
lk=[]
for n in sys.argv[2:4]:
    z=np.load(n); lk.append(rv.Look(z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int),H))
for s in sys.argv[4:]:
    x,y,q,h,yw,el=map(float,s.split(","))
    for k,a in enumerate(lk): o.append(rv.label(a.shot(np.array([x,y,q]),h,yw,el,700,mode="lit")[0],("BEFORE " if k==0 else "AFTER ")+f"yaw {yw:.0f} elev {el:.0f}"))
rv.grid(o,4).convert("RGB").save(sys.argv[1],quality=90)
